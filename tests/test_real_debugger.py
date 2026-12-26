
import json

from core.state import SharedState
from core.llm_provider import OllamaLLMProvider

from agents.debugger import DebuggerAgent


def main():

    print("=" * 50)
    print("REAL OLLAMA DEBUGGER TEST")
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
    return np.multiply(a, b)
"""

    error = "NameError: name 'np' is not defined"

    print("\n[1] Testing Debugger Agent...")

    debugger = DebuggerAgent(state, llm)

    try:

        result = debugger.execute(code, error)

        print("\nDebugger output:")

        print(json.dumps(
            result,
            indent=4,
            ensure_ascii=False
        ))

        assert isinstance(result["error_detected"], bool)
        assert isinstance(result["root_cause"], str)
        assert isinstance(result["suggested_fix"], str)

        print("\nDebugger output is valid!")

        print("\nSuggested fix:")
        print(result["suggested_fix"])

    except Exception as error:

        print("\nDebugger failed:")
        print(error)
        return

    print("\n" + "=" * 50)
    print("DEBUGGER TEST COMPLETED")
    print("=" * 50)


if __name__ == "__main__":
    main()
