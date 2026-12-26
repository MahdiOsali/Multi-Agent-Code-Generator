
import json

from core.state import SharedState
from core.llm_provider import OllamaLLMProvider

from agents.planner import PlannerAgent
from agents.coder import CoderAgent


def main():

    print("=" * 50)
    print("REAL OLLAMA AGENT TEST")
    print("=" * 50)

    state = SharedState()
    llm = OllamaLLMProvider()

    # Check Ollama connection
    if not llm.check_connection():
        print("Ollama connection failed!")
        return

    print("\nOllama connected successfully!")

    # Test Planner
    print("\n[1] Testing Planner Agent...")

    planner = PlannerAgent(state, llm)

    instruction = (
        "Create a Python file named multiply.py "
        "containing a function that multiplies two numbers."
    )

    try:

        plan = planner.execute(instruction)

        print("\nPlanner output:")
        print(json.dumps(plan, indent=4))

    except Exception as error:

        print("\nPlanner failed:")
        print(error)
        return

    # Test Coder
    print("\n[2] Testing Coder Agent...")

    coder = CoderAgent(state, llm)

    try:

        generated = coder.execute(instruction)

        print("\nGenerated filename:")
        print(generated["filename"])

        print("\nGenerated code:")
        print(generated["code"])

        compile(
            generated["code"],
            generated["filename"],
            "exec"
        )

        print("\nCoder output is valid Python!")

    except Exception as error:

        print("\nCoder failed:")
        print(error)
        return

    print("\n" + "=" * 50)
    print("REAL AGENT TEST COMPLETED")
    print("=" * 50)


if __name__ == "__main__":
    main()
