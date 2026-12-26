
import json

from core.state import SharedState
from core.llm_provider import OllamaLLMProvider

from agents.reviewer import ReviewerAgent


def main():

    print("=" * 50)
    print("REAL OLLAMA REVIEWER TEST")
    print("=" * 50)

    state = SharedState()
    llm = OllamaLLMProvider()

    if not llm.check_connection():
        print("Ollama connection failed!")
        return

    print("\nOllama connected successfully!")

    state.user_instruction = (
        "Create a Python function that multiplies two numbers."
    )

    code = """
def multiply(a, b):
    return a * b
"""

    print("\n[1] Testing Reviewer Agent...")

    reviewer = ReviewerAgent(state, llm)

    try:

        result = reviewer.execute(code)

        print("\nReviewer output:")

        print(json.dumps(
            result,
            indent=4,
            ensure_ascii=False
        ))

        print("\n[2] Checking review result...")

        assert isinstance(result["approved"], bool)
        assert isinstance(result["issues"], list)
        assert isinstance(result["feedback"], str)

        print("\nReviewer output is valid!")

        if result["approved"]:
            print("\nCode approved successfully!")
        else:
            print("\nCode requires modifications.")

    except Exception as error:

        print("\nReviewer failed:")
        print(error)
        return

    print("\n" + "=" * 50)
    print("REVIEWER TEST COMPLETED")
    print("=" * 50)


if __name__ == "__main__":
    main()
