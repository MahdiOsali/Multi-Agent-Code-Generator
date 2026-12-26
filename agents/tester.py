
import json
from pathlib import Path


class TesterAgent:

    __test__ = False

    def __init__(self, state, llm):

        self.state = state
        self.llm = llm

        self.prompt_path = (
            Path(__file__).resolve().parent.parent
            / "prompts"
            / "tester.txt"
        )

    def execute(self, code, execution_result):

        if not isinstance(code, str) or not code.strip():
            raise ValueError("Invalid generated code")

        if not isinstance(execution_result, dict):
            raise ValueError("Invalid execution result")

        required_fields = [
            "success",
            "tests_passed",
            "tests_failed",
            "tests_errors",
            "output",
            "error"
        ]

        if not all(
            field in execution_result
            for field in required_fields
        ):
            raise ValueError("Incomplete execution result")

        passed = execution_result["tests_passed"]
        failed = execution_result["tests_failed"]
        errors_count = execution_result["tests_errors"]

        counts = [passed, failed, errors_count]

        if not all(
            isinstance(value, int)
            and not isinstance(value, bool)
            and value >= 0
            for value in counts
        ):
            raise ValueError("Invalid test counts")

        if not isinstance(execution_result["success"], bool):
            raise ValueError("Invalid execution status")

        if not isinstance(execution_result["output"], str):
            raise ValueError("Invalid execution output")

        if execution_result["error"] is not None and not isinstance(
            execution_result["error"], str
        ):
            raise ValueError("Invalid execution error")

        if execution_result["success"] and (
            failed > 0 or errors_count > 0
            or execution_result["error"] is not None
        ):
            raise ValueError("Inconsistent execution result")

        system_prompt = self.prompt_path.read_text(
            encoding="utf-8"
        )

        prompt = f"""
{system_prompt}

USER INSTRUCTION:
{self.state.user_instruction}

GENERATED CODE:
{code}

ACTUAL PYTEST RESULTS:
{json.dumps(execution_result, ensure_ascii=False, indent=2)}
"""

        response = self.llm.generate(prompt)

        try:
            analysis = json.loads(response)

        except json.JSONDecodeError as error:
            raise ValueError(
                f"Tester returned invalid JSON: {error}"
            )

        if not isinstance(analysis, dict):
            raise ValueError("Invalid tester analysis")

        feedback = analysis.get("feedback")
        errors = analysis.get("errors")

        if not isinstance(feedback, str):
            raise ValueError("Invalid tester feedback")

        if not isinstance(errors, list) or not all(
            isinstance(item, str) for item in errors
        ):
            raise ValueError("Invalid tester errors")

        # Actual results come directly from Pytest.
        tests_run = passed + failed + errors_count

        actual_passed = (
            execution_result["success"]
            and failed == 0
            and errors_count == 0
            and execution_result["error"] is None
        )

        result = {
            "passed": actual_passed,
            "tests_run": tests_run,
            "tests_passed": passed,
            "tests_failed": failed,
            "tests_errors": errors_count,
            "errors": errors,
            "feedback": feedback
        }

        self.state.update("test_results", result)

        self.state.add_history(
            "Tester completed actual test analysis"
        )

        return result
