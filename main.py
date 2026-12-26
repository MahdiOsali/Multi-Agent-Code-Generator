import argparse

from core.llm_provider import OllamaLLMProvider
from orchestrator import MASOrchestrator


PROJECT_CONTEXT = """
You are working on the MAS Object Detection Project.

Requirements:
- Generate detect.py.
- Implement detect(image_path).
- Use YOLO for object detection.
- Use CPU for inference.
- Return a list of dictionaries containing:
  label, confidence, box.
- Confidence must be a float between 0 and 1.
- Box must contain [x1, y1, x2, y2] in pixels.
- Run tests before declaring completion.
- Never modify instructor reference tests.
"""


def parse_arguments():

    parser = argparse.ArgumentParser(
        description="MAS Multi-Agent Coding System"
    )

    parser.add_argument(
        "--reference-test",
        type=str,
        default=None,
        help="Reference test path relative to sandbox"
    )

    return parser.parse_args()


def show_banner():

    print("=" * 60)
    print("WELCOME TO MAS")
    print("MULTI-AGENT CODING SYSTEM")
    print("OBJECT DETECTION PROJECT")
    print("=" * 60)

    print("\nType your request to start.")
    print("Type 'exit' to close the program.")


def main():

    args = parse_arguments()

    show_banner()

    llm = OllamaLLMProvider()

    print("\nChecking Ollama connection...")

    if not llm.check_connection():

        print("ERROR: Ollama is unavailable.")

        return

    print("Ollama connected successfully!")
    print(f"Model: {llm.model}")

    print("Execution environment: Docker")

    if args.reference_test:

        print(
            f"Reference test: {args.reference_test}"
        )

    else:

        print(
            "Instructor reference test not supplied."
        )

    print("\nMAS is ready!")

    while True:

        try:

            user_input = input(
                "\nYou: "
            ).strip()

        except (KeyboardInterrupt, EOFError):

            print("\nMAS: Goodbye!")

            break

        if not user_input:

            continue

        if user_input.lower() in (
            "exit",
            "quit",
            "خروج"
        ):

            print("MAS: Goodbye!")

            break

        instruction = f"""
{PROJECT_CONTEXT}

USER REQUEST:
{user_input}
"""

        try:

            print(
                "\nMAS: Processing your request...\n"
            )

            orchestrator = MASOrchestrator(
                llm=llm
            )

            report = orchestrator.run(
                instruction,
                test_filename=args.reference_test
            )

            if isinstance(report, dict):

                print("\n" + "=" * 60)
                print("MAS RESPONSE")
                print("=" * 60)

                print(
                    "Status:",
                    report.get("status", "unknown")
                )

                print(
                    "Summary:",
                    report.get("summary", "")
                )

        except KeyboardInterrupt:

            print("\nMAS: Request interrupted.")

        except Exception as error:

            print(
                f"\nMAS: Execution failed: {error}"
            )

            print(
                "You can submit another request."
            )


if __name__ == "__main__":

    main()