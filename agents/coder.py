import json
from pathlib import Path


class CoderAgent:

    def __init__(self, state, llm):

        self.state = state
        self.llm = llm

        self.prompt_path = (
            Path(__file__).resolve().parent.parent
            / "prompts"
            / "coder.txt"
        )

    def execute(self, instruction):

        system_prompt = self.prompt_path.read_text(
            encoding="utf-8"
        )

        prompt = f"""
{system_prompt}

USER INSTRUCTION:
{instruction}

EXECUTION PLAN:
{json.dumps(self.state.execution_plan, ensure_ascii=False)}
"""

        response = self.llm.generate(prompt)

        try:
            result = json.loads(response)

        except json.JSONDecodeError as error:
            raise ValueError(
                f"Coder returned invalid JSON: {error}"
            )

        if not isinstance(result, dict):
            raise ValueError("Invalid Coder output")

        filename = result.get("filename")
        language = result.get("language")
        code = result.get("code")

        if not isinstance(filename, str) or not filename.strip():
            raise ValueError("Invalid filename")

        if Path(filename).name != filename:
            raise ValueError("Unsafe filename")

        if not filename.lower().endswith(".py"):
            raise ValueError("Only Python files are supported")

        if language != "python":
            raise ValueError("Only Python is supported")

        if not isinstance(code, str) or not code.strip():
            raise ValueError("Generated code is empty")

        self.state.update("generated_code", code)
        self.state.update("generated_filename", filename)

        self.state.add_history("Coder generated source code")

        return result
    
    
    def generate_tests(self, source_code, source_filename):

        if not isinstance(source_filename, str) or not source_filename.endswith(".py"):
            raise ValueError("Invalid source filename")

        prompt_path = (
            Path(__file__).resolve().parent.parent
            / "prompts"
            / "test_generator.txt"
        )

        system_prompt = prompt_path.read_text(
            encoding="utf-8"
        )

        prompt = f"""
{system_prompt}

USER INSTRUCTION:
{self.state.user_instruction}

SOURCE FILENAME:
{source_filename}

SOURCE CODE:
{source_code}
"""

        response = self.llm.generate(prompt)

        try:
            result = json.loads(response)

        except json.JSONDecodeError as error:
            raise ValueError(
                f"Test generator returned invalid JSON: {error}"
            )

        if not isinstance(result, dict):
            raise ValueError("Invalid test generation result")

        filename = result.get("filename")
        language = result.get("language")
        code = result.get("code")

        if not isinstance(filename, str) or not filename.strip():
            raise ValueError("Invalid test filename")

        if Path(filename).name != filename:
            raise ValueError("Unsafe test filename")

        if not filename.startswith("test_") or not filename.endswith(".py"):
            raise ValueError("Invalid test filename format")

        if language != "python":
            raise ValueError("Only Python tests are supported")

        if not isinstance(code, str) or not code.strip():
            raise ValueError("Generated test code is empty")

        compile(code, filename, "exec")

        self.state.update(
            "generated_test_filename",
            filename
        )

        self.state.update(
            "generated_test_code",
            code
        )

        self.state.add_history(
            "Coder generated test code"
        )

        return result
