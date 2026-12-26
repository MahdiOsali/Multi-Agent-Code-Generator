import pytest

from orchestrator import MASOrchestrator


class FakeLLM:

    def generate(self, prompt):

        raise AssertionError(
            "Unexpected LLM call"
        )


def make_system(tmp_path):

    system = MASOrchestrator(
        project_root=tmp_path,
        llm=FakeLLM()
    )

    system.planner.execute = lambda instruction: {
        "tasks": [
            "Create detect.py"
        ]
    }

    system.reviewer.execute = lambda code: {
        "approved": True,
        "issues": [],
        "feedback": "Approved"
    }

    system.debugger.execute = lambda code, error: {
        "error_detected": True,
        "root_cause": "Invalid source",
        "suggested_fix": "Repair the source",
        "feedback": "Return corrected code"
    }

    system.reporter.execute = lambda: {
        "summary": "Fake report",
        "issues": []
    }

    return system


def source(code):

    return {
        "filename": "detect.py",
        "language": "python",
        "code": code
    }


# ==================================================
# TEST 1: SYNTAX ERROR RECOVERY
# ==================================================

def test_syntax_error_enters_debug_loop(tmp_path):

    system = make_system(tmp_path)

    calls = []
    errors = []

    bad = (
        "def detect(image_path):\n"
        "    return 'unterminated\n"
    )

    good = (
        "def detect(image_path):\n"
        "    return []\n"
    )

    def generate(instruction):

        calls.append(instruction)

        if len(calls) == 1:

            return source(bad)

        assert not (
            tmp_path / "detect.py"
        ).exists()

        return source(good)

    def debug(code, error):

        errors.append(
            (code, error)
        )

        return {
            "root_cause": "Unterminated string",
            "suggested_fix": "Fix string",
            "feedback": "Retry"
        }

    system.coder.execute = generate
    system.debugger.execute = debug

    report = system.run(
        "Create detect.py"
    )

    assert len(calls) == 2

    assert errors[0][0] == bad

    assert "SyntaxError" in errors[0][1]

    assert "SyntaxError" in calls[1]

    assert bad in calls[1]

    assert (
        tmp_path / "detect.py"
    ).read_text() == good

    assert report["status"] == (
        "awaiting_reference_tests"
    )


# ==================================================
# TEST 2: MAXIMUM SYNTAX RETRIES
# ==================================================

def test_exhausted_syntax_retries_never_write_file(tmp_path):

    system = make_system(tmp_path)

    system.coder.execute = lambda instruction: source(
        "def detect(:\n"
    )

    report = system.run(
        "Create detect.py"
    )

    assert report["status"] == "failed"

    assert report["review_status"] == "not_run"

    assert (
        report["iterations"]
        == system.state.max_iterations
    )

    assert not (
        tmp_path / "detect.py"
    ).exists()


# ==================================================
# TEST 3: INVALID CODER RESPONSE
# ==================================================

def test_invalid_coder_response_retried(tmp_path):

    system = make_system(tmp_path)

    calls = []

    def generate(instruction):

        calls.append(instruction)

        if len(calls) == 1:

            raise ValueError(
                "Coder returned invalid JSON"
            )

        return source(
            "def detect(image_path):\n"
            "    return []\n"
        )

    system.coder.execute = generate

    report = system.run(
        "Create detect.py"
    )

    assert len(calls) == 2

    assert "invalid JSON" in calls[1]

    assert report["status"] == (
        "awaiting_reference_tests"
    )


# ==================================================
# TEST 4: RETEST AFTER REFERENCE FAILURE
# ==================================================

def test_reference_failure_requires_new_smoke_test(tmp_path):

    system = make_system(tmp_path)

    system.coder.execute = lambda instruction: source(
        "def detect(image_path):\n"
        "    return []\n"
    )

    reference = tmp_path / "test_reference.py"

    reference.write_text(
        "def test_reference(): pass\n"
    )

    images = tmp_path / "images"

    images.mkdir()

    (images / "street.jpg").write_bytes(
        b"fake image for unit test"
    )

    calls = []

    def run_tests(filename):

        calls.append(filename)

        failed = (
            filename == "test_reference.py"
            and calls.count(filename) == 1
        )

        return {
            "success": not failed,
            "return_code": int(failed),
            "tests_passed": int(not failed),
            "tests_failed": int(failed),
            "tests_errors": 0,
            "output": "fake pytest result",
            "error": None
        }

    system.test_runner.run_tests = run_tests

    system.tester.execute = lambda code, result: {
        "passed": result["success"],
        "feedback": "Fake analysis",
        "errors": []
    }

    report = system.run(
        "Create detect.py",
        test_filename="test_reference.py"
    )

    assert calls == [
        "test_mas_smoke.py",
        "test_reference.py"
    ] * 2

    assert report["status"] == "completed"


# ==================================================
# TEST 5: REJECT SUCCESS WITHOUT ACTUAL TESTS
# ==================================================

def test_no_tests_cannot_be_success(tmp_path):

    system = make_system(tmp_path)

    system.coder.execute = lambda instruction: source(
        "def detect(image_path):\n"
        "    return []\n"
    )

    (tmp_path / "test_reference.py").write_text(
        "# no tests\n"
    )

    system.test_runner.run_tests = lambda filename: {
        "success": True,
        "return_code": 0,
        "tests_passed": 0,
        "tests_failed": 0,
        "tests_errors": 0,
        "output": "",
        "error": None
    }

    system.tester.execute = lambda code, result: {
        "passed": True,
        "feedback": "Incorrect fake analysis",
        "errors": []
    }

    report = system.run(
        "Create detect.py",
        test_filename="test_reference.py"
    )

    assert report["status"] == "failed"

    assert report["test_status"] == "failed"


# ==================================================
# TEST 6: REFERENCE TEST INTEGRITY
# ==================================================

def test_reference_change_aborts_verification(tmp_path):

    system = make_system(tmp_path)

    system.coder.execute = lambda instruction: source(
        "def detect(image_path):\n"
        "    return []\n"
    )

    reference = tmp_path / "test_reference.py"

    reference.write_text(
        "def test_reference(): pass\n"
    )

    def run_tests(filename):

        reference.write_text(
            "# changed\n"
        )

        return {
            "success": True,
            "return_code": 0,
            "tests_passed": 1,
            "tests_failed": 0,
            "tests_errors": 0,
            "output": "",
            "error": None
        }

    system.test_runner.run_tests = run_tests

    with pytest.raises(
        RuntimeError,
        match="Reference test was changed"
    ):

        system.run(
            "Create detect.py",
            test_filename="test_reference.py"
        )

    assert system.state.status == "failed"