
import json

from core.state import SharedState
from core.llm_provider import OllamaLLMProvider

from agents.reporter import ReporterAgent


def main():

    print("=" * 50)
    print("REAL OLLAMA REPORTER TEST")
    print("=" * 50)

    state = SharedState()
    llm = OllamaLLMProvider()

    if not llm.check_connection():
        print("Ollama connection failed!")
        return

    print("\nOllama connected successfully!")

    # Prepare sample project information

    state.user_instruction = (
        "Create a Python multiplication function."
    )

    state.project_name = "MAS"
    state.generated_filename = "multiply.py"
    state.status = "completed"
    state.iteration = 1

    state.review_result = {
        "approved": True,
        "issues": [],
        "feedback": "Code approved."
    }

    state.test_results = {
        "success": True,
        "tests_passed": 3,
        "tests_failed": 0,
        "tests_errors": 0
    }

    state.debug_feedback = ""

    print("\n[1] Testing Reporter Agent...")

    reporter = ReporterAgent(state, llm)

    try:

        result = reporter.execute()

        print("\nReporter output:")

        print(json.dumps(
            result,
            indent=4,
            ensure_ascii=False
        ))

        required_fields = [
            "project_name",
            "generated_file",
            "status",
            "summary",
            "review_status",
            "test_status",
            "iterations",
            "issues"
        ]

        for field in required_fields:
            assert field in result

        assert isinstance(result["issues"], list)
        assert isinstance(result["summary"], str)

        print("\nReporter output is valid!")

        print("\nFinal project status:")
        print(result["status"])

    except Exception as error:

        print("\nReporter failed:")
        print(error)
        return

    print("\n" + "=" * 50)
    print("REPORTER TEST COMPLETED")
    print("=" * 50)


if __name__ == "__main__":
    main()
