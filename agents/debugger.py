import json
from pathlib import Path


class DebuggerAgent:

    def __init__(self, state, llm):

        self.state = state
        self.llm = llm

        self.prompt_path = (
            Path(__file__).resolve().parent.parent
            / "prompts"
            / "debugger.txt"
        )

    def execute(self, code, error):

        if not isinstance(code, str) or not code.strip():
            raise ValueError("Invalid generated code")

        if not isinstance(error, str) or not error.strip():
            raise ValueError("Error information is required")

        system_prompt = self.prompt_path.read_text(
            encoding="utf-8"
        )

        prompt = f"""
{system_prompt}

USER INSTRUCTION:
{self.state.user_instruction}

GENERATED CODE:
{code}

EXECUTION ERROR:
{error}
"""

        response = self.llm.generate(prompt)

        try:
            result = json.loads(response)

        except json.JSONDecodeError as error:
            raise ValueError(
                f"Debugger returned invalid JSON: {error}"
            )

        if not isinstance(result, dict):
            raise ValueError("Invalid debugger result")

        detected = result.get("error_detected")
        root_cause = result.get("root_cause")
        suggested_fix = result.get("suggested_fix")
        feedback = result.get("feedback")

        if not isinstance(detected, bool):
            raise ValueError("Invalid error status")

        if not all(
            isinstance(value, str)
            for value in [root_cause, suggested_fix, feedback]
        ):
            raise ValueError("Invalid debugging information")

        self.state.update("debug_feedback", suggested_fix)

        self.state.add_history(
            "Debugger completed error analysis"
        )

        return result