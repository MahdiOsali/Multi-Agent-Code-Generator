from core.llm_provider import OllamaLLMProvider


def main():

    llm = OllamaLLMProvider()

    print("Checking Ollama connection...")

    if not llm.check_connection():

        print("Ollama connection failed!")
        return

    print("Ollama connected successfully!")

    print("\nTesting language model...")

    response = llm.generate(
        "Write a Python function named multiply "
        "that multiplies two numbers. "
        "Return only Python code."
    )

    print("\n===== MODEL RESPONSE =====")
    print(response)


if __name__ == "__main__":
    main()