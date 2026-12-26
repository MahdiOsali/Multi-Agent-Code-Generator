
import json
from pathlib import Path


class ReporterAgent:

    def __init__(self, state, llm):

        self.state = state
        self.llm = llm

        self.prompt_path = (
            Path(__file__).resolve().parent.parent
            / "prompts"
            / "reporter.txt"
        )

    def execute(self):

        review = self.state.review_result
        tests = self.state.test_results

        # Determine review status using actual review result.
        if isinstance(review, dict) and isinstance(
            review.get("approved"), bool
        ):
            review_status = (
                "approved" if review["approved"] else "rejected"
            )
        else:
            review_status = "not_run"

        # Determine test status using actual execution results.
        if isinstance(tests, dict):

            tests_run = tests.get("tests_run", 0)
            tests_passed = tests.get("tests_passed", 0)
            tests_failed = tests.get("tests_failed", 0)
            tests_errors = tests.get("tests_errors", 0)

            valid_counts = all(
                isinstance(value, int)
                and not isinstance(value, bool)
                and value >= 0
                for value in [
                    tests_run,
                    tests_passed,
                    tests_failed,
                    tests_errors
                ]
            )

            if valid_counts and tests_run > 0:

                test_status = (
                    "passed"
                    if (
                        tests.get("passed") is True
                        and tests_passed + tests_failed + tests_errors
                        == tests_run
                        and tests_failed == 0
                        and tests_errors == 0
                    )
                    else "failed"
                )

            else:
                test_status = "not_run"

        else:
            test_status = "not_run"

        # Python determines the final project status.
        final_status = (
            "completed"
            if (
                review_status == "approved"
                and test_status == "passed"
            )
            else "failed"
        )

        # Collect actual issues.
        issues = []

        if isinstance(review, dict):
            review_issues = review.get("issues", [])

            if isinstance(review_issues, list):
                issues.extend(
                    str(item) for item in review_issues
                )

        if isinstance(tests, dict):
            test_errors = tests.get("errors", [])

            if isinstance(test_errors, list):
                issues.extend(
                    str(item) for item in test_errors
                )

            execution_error = tests.get("error")

            if execution_error:
                issues.append(str(execution_error))

        state_data = {
            "user_instruction": self.state.user_instruction,
            "project_name": self.state.project_name,
            "generated_filename": self.state.generated_filename,
            "final_status": final_status,
            "review_status": review_status,
            "test_status": test_status,
            "iteration": self.state.iteration,
            "issues": issues
        }

        system_prompt = self.prompt_path.read_text(
            encoding="utf-8"
        )

        prompt = f"""
{system_prompt}

EXECUTION DATA:
{json.dumps(state_data, ensure_ascii=False, indent=2)}
"""

        response = self.llm.generate(prompt)

        try:
            summary_data = json.loads(response)

        except json.JSONDecodeError as error:
            raise ValueError(
                f"Reporter returned invalid JSON: {error}"
            )

        if not isinstance(summary_data, dict):
            raise ValueError("Invalid reporter summary")

        summary = summary_data.get("summary")

        if not isinstance(summary, str) or not summary.strip():
            raise ValueError("Invalid report summary")

        # Construct the final report using trusted Python data.
        result = {
            "project_name": self.state.project_name,
            "generated_file": self.state.generated_filename,
            "status": final_status,
            "summary": summary,
            "review_status": review_status,
            "test_status": test_status,
            "iterations": self.state.iteration,
            "issues": issues
        }

        self.state.add_history(
            "Reporter generated final report"
        )

        return result
