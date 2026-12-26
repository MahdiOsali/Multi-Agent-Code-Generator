import json
import hashlib
from pathlib import Path, PureWindowsPath

from core.config import MAX_ITERATIONS
from core.state import SharedState
from core.llm_provider import OllamaLLMProvider

from agents.planner import PlannerAgent
from agents.coder import CoderAgent
from agents.reviewer import ReviewerAgent
from agents.tester import TesterAgent
from agents.debugger import DebuggerAgent
from agents.reporter import ReporterAgent

from tools.file_manager import FileManager
from tools.test_runner import TestRunner


class MASOrchestrator:

    SOURCE_FILENAME = "detect.py"
    SMOKE_TEST_FILENAME = "test_mas_smoke.py"

    def __init__(self, project_root=None, llm=None):

        self.root = Path(__file__).resolve().parent

        self.project_root = (
            Path(project_root).resolve()
            if project_root is not None
            else (self.root / "sandbox").resolve()
        )

        self.project_root.mkdir(
            parents=True,
            exist_ok=True
        )

        self.state = SharedState()

        self.llm = (
            llm if llm is not None
            else OllamaLLMProvider()
        )

        # Agents
        self.planner = PlannerAgent(self.state, self.llm)
        self.coder = CoderAgent(self.state, self.llm)
        self.reviewer = ReviewerAgent(self.state, self.llm)
        self.tester = TesterAgent(self.state, self.llm)
        self.debugger = DebuggerAgent(self.state, self.llm)
        self.reporter = ReporterAgent(self.state, self.llm)

        # Tools
        self.file_manager = FileManager(
            self.project_root
        )

        self.test_runner = TestRunner(
            self.project_root,
            timeout=180,
            use_docker=True
        )

        self.state.max_iterations = MAX_ITERATIONS

        self.reference_test_filename = None

    # ==================================================
    # REFERENCE TEST VALIDATION
    # ==================================================

    def _validate_reference_test(self, filename):

        if not isinstance(filename, str) or not filename.strip():
            raise ValueError("Invalid reference test filename.")

        relative_path = Path(filename.replace("\\", "/"))

        if (relative_path.is_absolute() or PureWindowsPath(filename).drive
                or ".." in relative_path.parts):
            raise ValueError(
                "Reference test must be inside sandbox."
            )

        resolved = (
            self.project_root / relative_path
        ).resolve()

        if not resolved.is_relative_to(self.project_root):
            raise ValueError(
                "Reference test path escapes sandbox."
            )

        if resolved == (self.project_root / self.SOURCE_FILENAME).resolve():
            raise ValueError(
                "Source file cannot be used as a test file."
            )

        if resolved == (self.project_root / self.SMOKE_TEST_FILENAME).resolve():
            raise ValueError("Internal smoke test cannot be the reference test.")

        if not resolved.is_file():
            raise FileNotFoundError(filename)

        return relative_path.as_posix()

    # ==================================================
    # SOURCE FILE MANAGEMENT
    # ==================================================

    def _save_source(self, generated):

        if not isinstance(generated, dict):
            raise ValueError("Invalid Coder output.")

        filename = generated.get("filename")
        language = generated.get("language")
        code = generated.get("code")

        if filename != self.SOURCE_FILENAME:
            raise ValueError(
                f"Coder must generate exactly {self.SOURCE_FILENAME}."
            )

        if language != "python":
            raise ValueError("Only Python is supported.")

        if not isinstance(code, str) or not code.strip():
            raise ValueError("Generated code is empty.")

        # Syntax validation
        compile(code, filename, "exec")

        exists = self.file_manager.file_exists(filename)

        saved_path = self.file_manager.write_code(
            filename,
            code,
            overwrite=exists
        )

        self.state.update("generated_filename", filename)
        self.state.update("generated_code", code)

        return saved_path

    # ==================================================
    # INTERNAL SMOKE TEST
    # ==================================================

    def _find_smoke_image(self):

        candidates = [
            self.project_root / "images" / "street.jpg",
            self.project_root / "images" / "test1.jpeg",
            self.project_root / "images" / "test1.jpg"
        ]

        for image_path in candidates:
            if image_path.is_file():
                return image_path

        return None

    def _create_smoke_test(self, image_path):

        filename = self.SMOKE_TEST_FILENAME

        # Never overwrite instructor reference tests.
        if filename == self.reference_test_filename:
            raise ValueError(
                "Internal test conflicts with reference test."
            )

        image_literal = repr(
            image_path.relative_to(self.project_root).as_posix()
        )

        test_code = f'''
from pathlib import Path
from detect import detect

IMAGE_PATH = str(
    Path(__file__).resolve().parent / {image_literal}
)


def test_detect_returns_valid_results():

    results = detect(IMAGE_PATH)

    assert isinstance(results, list)
    assert results, "Expected detections in the sample street image"

    for item in results:

        assert isinstance(item, dict)

        assert all(
            key in item
            for key in ("label", "confidence", "box")
        )

        assert isinstance(item["label"], str)
        assert item["label"].strip()

        confidence = item["confidence"]

        assert isinstance(confidence, float)
        assert not isinstance(confidence, bool)
        assert 0 <= confidence <= 1

        box = item["box"]

        assert isinstance(box, list)
        assert len(box) == 4

        assert all(
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            for value in box
        )

        x1, y1, x2, y2 = box

        assert x1 <= x2
        assert y1 <= y2
'''

        self.file_manager.write_code(
            filename,
            test_code,
            overwrite=True
        )

        return filename

    def _run_smoke_test(self):

        image_path = self._find_smoke_image()

        if image_path is None:
            print("No local sample image found.")
            return None

        print(
            f"Running local detection test: {image_path.name}"
        )

        filename = self._create_smoke_test(
            image_path
        )

        execution = self.test_runner.run_tests(
            filename
        )

        self.state.update(
            "execution_result",
            execution
        )

        analysis = self._analyze_test_result(execution)

        return {
            "passed": analysis["passed"],
            "execution": execution,
            "analysis": analysis
        }

    @staticmethod
    def _actual_tests_passed(result):
        return (
            result.get("success") is True
            and result.get("return_code") == 0
            and type(result.get("tests_passed")) is int
            and result["tests_passed"] > 0
            and result.get("tests_failed") == 0
            and result.get("tests_errors") == 0
            and result.get("error") is None
        )

    def _analyze_test_result(self, execution):
        # Never let an LLM override actual pytest results.
        try:
            analysis = self.tester.execute(
                self.state.generated_code, execution
            )
            if not isinstance(analysis, dict):
                raise ValueError("Invalid Tester response")
        except (ValueError, RuntimeError) as error:
            print(f"Tester analysis unavailable: {error}")
            analysis = {
                "feedback": "LLM analysis unavailable; actual pytest results retained.",
                "errors": [str(error)]
            }
        passed = execution.get("tests_passed", 0)
        failed = execution.get("tests_failed", 0)
        errors = execution.get("tests_errors", 0)
        analysis.update({
            "passed": self._actual_tests_passed(execution),
            "tests_run": passed + failed + errors,
            "tests_passed": passed,
            "tests_failed": failed,
            "tests_errors": errors,
            "error": execution.get("error")
        })
        self.state.update("test_results", analysis)
        return analysis

    def _reference_digest(self, filename):
        path = self.project_root / filename
        return hashlib.sha256(path.read_bytes()).hexdigest()

    def _check_reference_integrity(self, filename, digest):
        if filename is not None:
            try:
                unchanged = self._reference_digest(filename) == digest
            except OSError:
                unchanged = False
            if not unchanged:
                raise RuntimeError("Reference test was changed or removed; verification aborted.")

    # ==================================================
    # REVIEWER
    # ==================================================

    def _run_review(self):

        try:

            result = self.reviewer.execute(
                self.state.generated_code
            )

        except ValueError as error:

            if (
                "Approved review cannot contain unresolved issues"
                in str(error)
            ):

                return {
                    "approved": False,
                    "issues": [
                        "Contradictory Reviewer response."
                    ],
                    "feedback": (
                        "Reviewer approval was contradictory. "
                        "Resolve all issues before approval."
                    )
                }

            raise

        if not isinstance(result, dict):
            raise ValueError("Invalid Reviewer result.")

        approved = result.get("approved")
        issues = result.get("issues")

        if not isinstance(approved, bool):
            raise ValueError("Invalid approval status.")

        if not isinstance(issues, list):
            raise ValueError("Invalid review issues.")

        if not all(isinstance(item, str) for item in issues):
            raise ValueError("Invalid review issue.")

        if approved and issues:

            result["approved"] = False

            result["feedback"] = (
                str(result.get("feedback", ""))
                + "\nUnresolved issues prevent approval."
            )

        return result

    # ==================================================
    # FEEDBACK FORMATTING
    # ==================================================

    @staticmethod
    def _format_review_failure(result):

        return (
            "Reviewer rejected generated code:\n"
            + json.dumps(
                result,
                ensure_ascii=False,
                indent=2
            )
        )

    @staticmethod
    def _format_test_failure(result):

        if not isinstance(result, dict):
            return str(result)

        return "\n".join(
            part for part in [
                "Automated tests failed.",
                result.get("output", ""),
                result.get("error") or ""
            ] if part
        )

    @staticmethod
    def _format_debug_feedback(result):

        if not isinstance(result, dict):
            raise ValueError("Invalid Debugger result.")

        feedback = []

        for key in [
            "root_cause",
            "suggested_fix",
            "feedback"
        ]:

            value = result.get(key)

            if isinstance(value, str) and value.strip():
                feedback.append(value.strip())

        if not feedback:
            raise ValueError(
                "Debugger returned empty feedback."
            )

        return "\n".join(feedback)

    # ==================================================
    # DEBUGGER
    # ==================================================

    def _debug(self, error, code=None):

        print("Debugger: analyzing failure...")
        source = self.state.generated_code if code is None else code
        # Keep the actual error, even if the LLM analysis fails.
        feedback = str(error)
        result = None
        if source.strip():
            try:
                result = self.debugger.execute(source, str(error))
                feedback += "\n\nDEBUGGER ANALYSIS:\n" + self._format_debug_feedback(result)
            except (ValueError, RuntimeError) as exc:
                print(f"Debugger analysis unavailable: {exc}")
                feedback += "\nDebugger unavailable; address the original error above."
        self.state.update("debug_feedback", feedback)
        self.state.add_history("Failure feedback retained for next attempt")
        print("Debugger completed analysis." if result else "Original error retained.")
        return result

    # ==================================================
    # MAIN EXECUTION
    # ==================================================

    def run(self, instruction, test_filename=None):

        if not isinstance(instruction, str) or not instruction.strip():
            raise ValueError(
                "User instruction cannot be empty."
            )

        # Validate reference test before starting.
        self.reference_test_filename = None
        if test_filename is not None:

            self.reference_test_filename = (
                self._validate_reference_test(
                    test_filename
                )
            )

        active_test = self.reference_test_filename
        reference_digest = self._reference_digest(active_test) if active_test else None
        previous_source = ""
        last_failure = ""

        # Reset state
        self.state.user_instruction = instruction.strip()
        self.state.project_name = "MAS Object Detection"
        self.state.project_path = str(self.project_root)

        self.state.status = "running"
        self.state.iteration = 0

        self.state.review_result = {}
        self.state.test_results = {}
        self.state.execution_result = {}
        self.state.debug_feedback = ""
        self.state.final_report = {}
        self.state.generated_code = ""
        self.state.generated_filename = ""

        approved = False
        smoke_passed = False
        reference_passed = False
        smoke_available = False

        print("=" * 60)
        print("MAS MULTI-AGENT CODING SYSTEM")
        print("=" * 60)

        try:

            # 1. Ollama connection
            check_connection = getattr(
                self.llm,
                "check_connection",
                None
            )

            if (
                callable(check_connection)
                and not check_connection()
            ):
                raise RuntimeError(
                    "Ollama connection failed."
                )

            # 2. Planner
            print("\n[1/5] PLANNER")

            plan = self.planner.execute(
                self.state.user_instruction
            )

            print(json.dumps(
                plan,
                ensure_ascii=False,
                indent=2
            ))

            # 3. Coding and validation loop
            for attempt in range(
                1,
                self.state.max_iterations + 1
            ):

                self.state.iteration = attempt
                # The review and tests belong to this exact revision only.
                approved = smoke_passed = reference_passed = smoke_available = False
                self.state.review_result = {}
                self.state.test_results = {}
                self.state.execution_result = {}
                self.state.generated_filename = ""
                self.state.generated_code = ""
                last_failure = ""

                print(f"\n[2/5] ITERATION {attempt}/{self.state.max_iterations}")
                coding_instruction = (
                    self.state.user_instruction
                    + "\n\nGenerate only detect.py. Do not generate or modify test files. "
                    "The orchestrator runs the tests separately. Keep the module concise "
                    "and avoid unnecessary manual test blocks or hard-coded image paths."
                )
                if self.state.debug_feedback:
                    coding_instruction += (
                        "\n\nPREVIOUS DEBUGGING FEEDBACK:\n" + self.state.debug_feedback
                    )
                if previous_source:
                    coding_instruction += (
                        "\n\nPREVIOUS SOURCE (may contain errors):\n"
                        + previous_source
                        + "\nReturn the complete corrected file, retaining working logic."
                    )

                print("Coder: generating source code...")
                try:
                    generated = self.coder.execute(coding_instruction)
                except (ValueError, RuntimeError) as error:
                    last_failure = f"Coder response failed: {error}"
                    print(last_failure)
                    self.state.update("debug_feedback", last_failure)
                    continue

                # _save_source checks the exact filename and validates syntax
                # before writing. Unsafe filenames remain hard failures.
                try:
                    saved_path = self._save_source(generated)
                except SyntaxError as error:
                    previous_source = generated["code"]
                    last_failure = (
                        f"SyntaxError in {self.SOURCE_FILENAME}, line {error.lineno}: "
                        f"{error.msg}\n{error.text or ''}"
                    )
                    print(last_failure)
                    self.state.generated_filename = ""
                    self.state.generated_code = ""
                    self._debug(last_failure, code=previous_source)
                    continue

                previous_source = self.state.generated_code
                print(f"Generated: {saved_path}")
                self._check_reference_integrity(active_test, reference_digest)

                print("Reviewer: reviewing source code...")
                try:
                    review = self._run_review()
                except (ValueError, RuntimeError) as error:
                    review = {
                        "approved": False,
                        "issues": [f"Review unavailable: {error}"],
                        "feedback": "A valid review is required before execution."
                    }
                self.state.update("review_result", review)
                if not review["approved"]:
                    last_failure = self._format_review_failure(review)
                    print("Review rejected.")
                    self._debug(last_failure)
                    continue

                approved = True
                print("Review approved.")

                # Always rerun smoke tests for the current source revision.
                smoke_result = self._run_smoke_test()
                self._check_reference_integrity(active_test, reference_digest)
                if smoke_result is not None:
                    smoke_available = True
                    smoke_passed = smoke_result["passed"]
                    if not smoke_passed:
                        last_failure = self._format_test_failure(smoke_result["execution"])
                        print("Local smoke test failed.")
                        self._debug(last_failure)
                        continue
                    print("Local smoke test passed.")

                if active_test:
                    print("\n[3/5] INSTRUCTOR REFERENCE TEST")
                    reference_result = self.test_runner.run_tests(active_test)
                    self._check_reference_integrity(active_test, reference_digest)
                    self.state.update("execution_result", reference_result)
                    tester_result = self._analyze_test_result(reference_result)
                    reference_passed = tester_result["passed"]
                    if reference_passed:
                        print("Reference tests passed.")
                        break
                    last_failure = self._format_test_failure(reference_result)
                    print("Reference tests failed.")
                    self._debug(last_failure)
                    continue

                print("Reference tests unavailable. Final verification is pending.")
                break

            # 4. Reporter
            print("\n[4/5] REPORTER")

            self._check_reference_integrity(active_test, reference_digest)
            try:
                report = self.reporter.execute()
                if not isinstance(report, dict):
                    raise ValueError("Invalid Reporter result")
            except (ValueError, RuntimeError) as error:
                print(f"Reporter summary unavailable: {error}")
                report = {"issues": [], "summary": "Automatic summary unavailable."}

            success = approved and (not smoke_available or smoke_passed)
            if success and active_test and reference_passed:
                status = "completed"
            elif success and not active_test:
                status = "awaiting_reference_tests"
            else:
                status = "failed"

            if active_test:
                test_status = "passed" if reference_passed else (
                    "failed" if self.state.execution_result and approved and
                    (not smoke_available or smoke_passed) else "not_run"
                )
            else:
                test_status = "failed" if smoke_available and not smoke_passed else "not_run"

            smoke_status = ("passed" if smoke_passed else "failed") if smoke_available else "not_run"
            review_status = ("approved" if approved else "rejected") if self.state.review_result else "not_run"
            issues = list(self.state.review_result.get("issues", []))
            if self.state.test_results.get("passed") is False:
                issues.extend(str(item) for item in self.state.test_results.get("errors", []))
            if last_failure:
                issues.append(last_failure[:3000])

            # The status summary is deterministic so an LLM cannot claim success.
            summary = (
                f"Source: {self.state.generated_filename or 'not saved in final attempt'}. "
                f"Review: {review_status}. Local smoke test: {smoke_status}. "
                f"Reference tests: {test_status if active_test else 'not supplied'}."
            )
            if status == "awaiting_reference_tests":
                summary += " Instructor reference tests are pending."
            elif status == "failed":
                summary += " Final verification failed."
            report.update({
                "project_name": self.state.project_name,
                "generated_file": self.state.generated_filename,
                "status": status,
                "summary": summary,
                "review_status": review_status,
                "test_status": test_status,
                "smoke_test_status": smoke_status,
                "iterations": self.state.iteration,
                "issues": issues
            })

            self.state.final_report = report
            self.state.status = report["status"]

            self.state.add_history(
                "Orchestrator completed with status: "
                + self.state.status
            )

            # 5. Final output
            print("\n[5/5] FINAL REPORT")

            print(json.dumps(
                report,
                ensure_ascii=False,
                indent=2
            ))

            return report

        except Exception as error:

            self.state.status = "failed"

            self.state.add_history(
                f"Orchestrator failed: "
                f"{type(error).__name__}: {error}"
            )

            print("\nMAS EXECUTION FAILED")
            print(str(error))

            raise
