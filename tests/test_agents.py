from agents.planner import PlannerAgent
from core import state
from core.state import SharedState


class FakeLLM:

    def generate(self, prompt):

        return """
        {
            "tasks": [
                "Analyze requirements",
                "Write Python code",
                "Prepare tests"
            ]
        }
        """


def test_planner():

    state = SharedState()

    planner = PlannerAgent(
        state,
        FakeLLM()
    )

    result = planner.execute(
        "Create a Python program"
    )

    assert isinstance(result, dict)
    assert len(result["tasks"]) == 3

    assert state.execution_plan == result["tasks"]
    

from agents.coder import CoderAgent
import json

class FakeCoderLLM:

    def generate(self, prompt):

        return json.dumps({
            "filename": "multiply.py",
            "language": "python",
            "code": (
                "def multiply(a, b):\n"
                "    return a * b"
            )
        })


def test_coder():

    state = SharedState()

    state.execution_plan = [
        "Create multiply function"
    ]

    coder = CoderAgent(
        state,
        FakeCoderLLM()
    )

    result = coder.execute(
        "Create a multiplication function"
    )

    assert result["filename"] == "multiply.py"
    assert result["language"] == "python"
    assert "def multiply" in result["code"]

    assert state.generated_filename == "multiply.py"
    assert state.generated_code == result["code"]
    

from agents.reviewer import ReviewerAgent


from agents.reviewer import ReviewerAgent


class FakeReviewerLLM:

    def generate(self, prompt):

        return json.dumps({
            "approved": True,
            "issues": [],
            "feedback": "Code is correct."
        })


def test_reviewer():

    state = SharedState()

    reviewer = ReviewerAgent(
        state,
        FakeReviewerLLM()
    )

    code = """
def multiply(a, b):
    return a * b
"""

    result = reviewer.execute(code)

    assert result["approved"] is True
    assert result["issues"] == []
    assert state.review_result == result
    
from agents.tester import TesterAgent


class FakeTesterLLM:

    def generate(self, prompt):

        return json.dumps({
            "errors": [],
            "feedback": "All tests passed."
        })


def test_tester():

    state = SharedState()

    tester = TesterAgent(
        state,
        FakeTesterLLM()
    )

    code = "def multiply(a, b): return a * b"

    execution_result = {
        "success": True,
        "return_code": 0,
        "tests_passed": 3,
        "tests_failed": 0,
        "tests_errors": 0,
        "output": "3 passed",
        "error": None
    }

    result = tester.execute(code, execution_result)

    assert result["passed"] is True
    assert result["tests_run"] == 3
    assert result["tests_passed"] == 3
    assert result["tests_failed"] == 0
    assert result["tests_errors"] == 0
    assert state.test_results == result
    
    
from agents.debugger import DebuggerAgent


class FakeDebuggerLLM:

    def generate(self, prompt):

        return json.dumps({
            "error_detected": True,
            "root_cause": "Missing import",
            "suggested_fix": "Add the required import",
            "feedback": "Import error identified."
        })


def test_debugger():

    state = SharedState()

    debugger = DebuggerAgent(
        state,
        FakeDebuggerLLM()
    )

    code = "result = np.array([1, 2, 3])"

    result = debugger.execute(
        code,
        "NameError: name 'np' is not defined"
    )

    assert result["error_detected"] is True

    assert result["root_cause"] == "Missing import"

    assert state.debug_feedback == "Add the required import"
    
    
from agents.reporter import ReporterAgent


class FakeReporterLLM:

    def generate(self, prompt):

        return json.dumps({
            "summary": "Project execution report."
        })


def test_reporter():

    state = SharedState()

    state.project_name = "MAS"
    state.generated_filename = "multiply.py"
    state.iteration = 1

    state.review_result = {
        "approved": True,
        "issues": [],
        "feedback": "Code approved."
    }

    state.test_results = {
        "passed": True,
        "tests_run": 3,
        "tests_passed": 3,
        "tests_failed": 0,
        "tests_errors": 0,
        "errors": []
    }

    reporter = ReporterAgent(
        state,
        FakeReporterLLM()
    )

    result = reporter.execute()

    assert result["project_name"] == "MAS"
    assert result["status"] == "completed"
    assert result["review_status"] == "approved"
    assert result["test_status"] == "passed"
    assert result["iterations"] == 1

    assert "Reporter generated final report" in [
        item["message"] for item in state.history
    ]
    
def test_reporter_rejects_unverified_success():

    state = SharedState()

    state.project_name = "MAS"
    state.generated_filename = "multiply.py"

    state.review_result = {
        "approved": True,
        "issues": [],
        "feedback": "Approved"
    }

    state.test_results = {
        "passed": True,
        "tests_run": 0,
        "tests_passed": 0,
        "tests_failed": 0,
        "tests_errors": 0,
        "errors": []
    }

    reporter = ReporterAgent(
        state,
        FakeReporterLLM()
    )

    result = reporter.execute()

    assert result["status"] == "failed"
    assert result["test_status"] == "not_run"
    

def test_coder_generate_tests():

    state = SharedState()

    state.user_instruction = (
        "Create a Python multiplication function."
    )

    class FakeTestLLM:

        def generate(self, prompt):

            return json.dumps({
                "filename": "test_multiply.py",
                "language": "python",
                "code": (
                    "from multiply import multiply\n\n"
                    "def test_multiply():\n"
                    "    assert multiply(2, 3) == 6\n"
                )
            })

    coder = CoderAgent(
        state,
        FakeTestLLM()
    )

    source_code = """
def multiply(a, b):
    return a * b
"""

    result = coder.generate_tests(
    source_code,
    "multiply.py"
)

    assert result["filename"] == "test_multiply.py"

    assert "def test_multiply" in result["code"]

    assert state.generated_test_filename == "test_multiply.py"

    assert state.generated_test_code == result["code"]
