import json
from pathlib import Path


class ReviewerAgent:

    def __init__(self, state, llm):

        self.state = state
        self.llm = llm
        self.max_retries = 3

        self.prompt_path = (
            Path(__file__).resolve().parent.parent
            / "prompts"
            / "reviewer.txt"
        )

    def validate_result(self, result):

        if not isinstance(result, dict):
            raise ValueError("Invalid review result")

        approved = result.get("approved")
        issues = result.get("issues")
        feedback = result.get("feedback")

        if not isinstance(approved, bool):
            raise ValueError("Invalid approval status")

        if not isinstance(issues, list):
            raise ValueError("Invalid issues format")

        if not all(
            isinstance(item, str) and item.strip()
            for item in issues
        ):
            raise ValueError("Invalid review issue")

        if not isinstance(feedback, str) or not feedback.strip():
            raise ValueError("Invalid review feedback")

        if approved and issues:
            raise ValueError(
                "Approved review cannot contain unresolved issues"
            )

        if not approved and not issues:
            raise ValueError(
                "Rejected review must explain its issues"
            )

        return {
            "approved": approved,
            "issues": issues,
            "feedback": feedback
        }

    def execute(self, code):

        if not isinstance(code, str) or not code.strip():
            raise ValueError("Invalid generated code")

        system_prompt = self.prompt_path.read_text(
            encoding="utf-8"
        )

        base_prompt = f"""
{system_prompt}

USER INSTRUCTION:
{self.state.user_instruction}

GENERATED CODE:
{code}

MANDATORY OUTPUT REQUIREMENTS:
- approved must be a JSON boolean.
- issues must be a list of strings.
- feedback must be a non-empty string.
- Approved code must have no unresolved issues.
- Rejected code must have at least one issue.
- Return only a valid JSON object.
"""

        prompt = base_prompt
        last_error = None

        for attempt in range(1, self.max_retries + 1):

            response = self.llm.generate(prompt)

            try:

                result = json.loads(response)

                result = self.validate_result(result)

                self.state.update(
                    "review_result",
                    result
                )

                self.state.add_history(
                    "Reviewer completed code review"
                )

                return result

            except ValueError as error:

                last_error = str(error)

                print(
                    f"[REVIEWER] Invalid response "
                    f"({attempt}/{self.max_retries})"
                )

                print(f"[REVIEWER] {last_error}")

                self.state.add_history(
                    f"Invalid reviewer response: {last_error}"
                )

                if attempt < self.max_retries:

                    prompt = f"""
{base_prompt}

PREVIOUS RESPONSE ERROR:
{last_error}

Correct the response format.
Return a complete and valid review JSON object.
"""

        # Fail closed: never approve unverified code.
        result = {
            "approved": False,
            "issues": [
                "Code review could not be verified.",
                f"Reviewer response error: {last_error}"
            ],
            "feedback": (
                "The reviewer failed to produce a valid "
                "review after multiple attempts. "
                "The code must be reviewed again."
            )
        }

        self.state.update(
            "review_result",
            result
        )

        self.state.add_history(
            "Reviewer failed to produce a valid review"
        )

        return result