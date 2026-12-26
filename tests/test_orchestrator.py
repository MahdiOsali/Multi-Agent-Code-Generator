import pytest
from pathlib import Path
from orchestrator import MASOrchestrator


class FakeLLM:
    def generate(self, prompt):
        raise AssertionError(
            "LLM should not be called directly in these tests."
        )


def make_orchestrator(tmp_path):

    orchestrator = MASOrchestrator(
        project_root=tmp_path,
        llm=FakeLLM()
    )

    orchestrator.planner.execute = lambda instruction: {
        "tasks": ["Create detect.py using YOLO."]
    }

    orchestrator.coder.execute = lambda instruction: {
        "filename": "detect.py",
        "language": "python",
        "code": (
            "def detect(image_path):\n"
            "    return []\n"
        )
    }

    orchestrator.reviewer.execute = lambda code: {
        "approved": True,
        "issues": [],
        "feedback": "Looks good."
    }

    orchestrator.reporter.execute = lambda: {
        "project_name": "MAS Object Detection",
        "generated_file": "detect.py",
        "status": "completed",
        "summary": "Test report.",
        "review_status": "approved",
        "test_status": "not_run",
        "iterations": orchestrator.state.iteration,
        "issues": []
    }

    return orchestrator


def test_orchestrator_creates_detect_file_without_reference_tests(tmp_path):

    orchestrator = make_orchestrator(tmp_path)

    report = orchestrator.run(
        "Create detect.py using YOLO to detect objects."
    )

    generated_file = tmp_path / "detect.py"

    assert generated_file.is_file()

    assert "def detect(image_path)" in generated_file.read_text(
        encoding="utf-8"
    )

    assert report["generated_file"] == "detect.py"
    assert report["status"] == "awaiting_reference_tests"
    assert report["test_status"] == "not_run"

    assert orchestrator.state.status == "awaiting_reference_tests"


def test_orchestrator_completes_when_reference_tests_pass(tmp_path):

    orchestrator = make_orchestrator(tmp_path)

    reference_test = tmp_path / "test_reference.py"

    reference_content = (
        "def test_reference():\n"
        "    assert True\n"
    )

    reference_test.write_text(
        reference_content,
        encoding="utf-8"
    )

    orchestrator.test_runner.run_tests = lambda filename: {
        "success": True,
        "return_code": 0,
        "tests_passed": 1,
        "tests_failed": 0,
        "tests_errors": 0,
        "output": "1 passed",
        "error": None
    }

    orchestrator.tester.execute = lambda code, result: {
        "passed": True,
        "tests_run": 1,
        "tests_passed": 1,
        "tests_failed": 0,
        "tests_errors": 0,
        "errors": [],
        "feedback": "All tests passed."
    }

    report = orchestrator.run(
        "Create detect.py using YOLO.",
        test_filename="test_reference.py"
    )

    assert report["status"] == "completed"
    assert report["test_status"] == "passed"

    assert orchestrator.state.status == "completed"

    # Reference test must remain unchanged.
    assert reference_test.read_text(
        encoding="utf-8"
    ) == reference_content


def test_orchestrator_retries_after_review_rejection(tmp_path):

    orchestrator = make_orchestrator(tmp_path)

    review_results = iter([
        {
            "approved": False,
            "issues": ["Missing input validation."],
            "feedback": "Add input validation."
        },
        {
            "approved": True,
            "issues": [],
            "feedback": "Approved."
        }
    ])

    orchestrator.reviewer.execute = lambda code: next(review_results)

    orchestrator.debugger.execute = lambda code, error: {
        "error_detected": True,
        "root_cause": "Missing validation.",
        "suggested_fix": "Add input validation.",
        "feedback": "Revise the function."
    }

    coder_calls = []

    def fake_coder(instruction):

        coder_calls.append(instruction)

        return {
            "filename": "detect.py",
            "language": "python",
            "code": (
                "def detect(image_path):\n"
                "    if not image_path:\n"
                "        raise ValueError('image_path is required')\n"
                "    return []\n"
            )
        }

    orchestrator.coder.execute = fake_coder

    report = orchestrator.run(
        "Create detect.py using YOLO."
    )

    assert len(coder_calls) == 2

    assert "PREVIOUS" not in coder_calls[0]

    assert "Missing validation" in coder_calls[1]

    assert report["status"] == "awaiting_reference_tests"


@pytest.mark.parametrize(
    "invalid_filename",
    [
        "../test_reference.py",
        str(Path("..") / "outside.py"),
        "",
    ]
)
def test_orchestrator_rejects_invalid_reference_test_path(
    tmp_path,
    invalid_filename
):

    orchestrator = make_orchestrator(tmp_path)

    with pytest.raises((ValueError, FileNotFoundError)):

        orchestrator.run(
            "Create detect.py using YOLO.",
            test_filename=invalid_filename
        )


def test_orchestrator_rejects_unexpected_generated_filename(tmp_path):

    orchestrator = make_orchestrator(tmp_path)

    orchestrator.coder.execute = lambda instruction: {
        "filename": "malicious.py",
        "language": "python",
        "code": "print('unexpected')\n"
    }

    with pytest.raises(ValueError, match="exactly detect.py"):

        orchestrator.run(
            "Create detect.py using YOLO."
        )

    assert not (tmp_path / "malicious.py").exists()