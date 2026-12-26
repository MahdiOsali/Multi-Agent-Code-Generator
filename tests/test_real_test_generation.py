
import json

from core.state import SharedState
from core.llm_provider import OllamaLLMProvider
from agents.coder import CoderAgent


def main():

    print("=" * 50)
    print("REAL OLLAMA TEST GENERATION")
    print("=" * 50)

    state = SharedState()

    state.user_instruction = (
        "Create a Python multiplication function."
    )

    llm = OllamaLLMProvider()

    if not llm.check_connection():
        print("Ollama connection failed!")
        return

    print("\nOllama connected successfully!")

    coder = CoderAgent(state, llm)

    source_code = """
def multiply(a, b):
    return a * b
"""

    print("\n[1] Generating tests with Qwen...")

    try:

        result = coder.generate_tests(
        source_code,
        "multiply.py"
        )

        print("\nGenerated test filename:")
        print(result["filename"])

        print("\nGenerated test code:")
        print(result["code"])

        compile(
            result["code"],
            result["filename"],
            "exec"
        )

        print("\nTest code syntax is valid!")

        print("\n[2] Checking SharedState...")

        assert state.generated_test_filename == result["filename"]
        assert state.generated_test_code == result["code"]

        print("SharedState updated successfully!")

    except Exception as error:

        print("\nTest generation failed:")
        print(error)
        return

    print("\n" + "=" * 50)
    print("REAL TEST GENERATION COMPLETED")
    print("=" * 50)


if __name__ == "__main__":
    main()
