
import json
import tempfile
from pathlib import Path

from core.state import SharedState
from core.llm_provider import OllamaLLMProvider

from agents.tester import TesterAgent
from tools.test_runner import TestRunner


def main():

    print("=" * 50)
    print("REAL OLLAMA TESTER TEST")
    print("=" * 50)

    llm = OllamaLLMProvider()

    if not llm.check_connection():
        print("Ollama connection failed!")
        return

    print("\nOllama connected successfully!")

    with tempfile.TemporaryDirectory() as temp_dir:

        project_path = Path(temp_dir)

        code = """
def multiply(a, b):
    return a * b
"""

        test_code = """
from multiply import multiply

def test_positive_numbers():
    assert multiply(2, 3) == 6

def test_negative_numbers():
    assert multiply(-2, 3) == -6

def test_zero():
    assert multiply(5, 0) == 0
"""

        (project_path / "multiply.py").write_text(
            code,
            encoding="utf-8"
        )

        (project_path / "test_multiply.py").write_text(
            test_code,
            encoding="utf-8"
        )

        print("\n[1] Running actual Pytest tests...")

        runner = TestRunner(project_path)

        execution_result = runner.run_tests(
            "test_multiply.py"
        )

        print(json.dumps(
            execution_result,
            indent=4,
            ensure_ascii=False
        ))

        if not execution_result["success"]:
            print("\nActual tests failed!")
            return

        print("\n[2] Testing Tester Agent with Ollama...")

        state = SharedState()

        state.user_instruction = (
            "Create a Python multiplication function."
        )

        tester = TesterAgent(state, llm)

        try:

            result = tester.execute(
                code,
                execution_result
            )

            print("\nTester output:")

            print(json.dumps(
                result,
                indent=4,
                ensure_ascii=False
            ))

            assert result["passed"] is True
            assert result["tests_run"] == 3
            assert result["tests_passed"] == 3
            assert result["tests_failed"] == 0

            print("\nTester output is valid!")
            print("All actual tests passed.")

        except Exception as error:

            print("\nTester failed:")
            print(error)
            return

    print("\n" + "=" * 50)
    print("TESTER TEST COMPLETED")
    print("=" * 50)


if __name__ == "__main__":
    main()
