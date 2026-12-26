import json
from pathlib import Path


class PlannerAgent:

    def __init__(self, state, llm):

        self.state = state
        self.llm = llm

        self.prompt_path = (
            Path(__file__).resolve().parent.parent
            / "prompts"
            / "planner.txt"
        )

    def execute(self, instruction):

        system_prompt = self.prompt_path.read_text(
            encoding="utf-8"
        )

        prompt = f"""
{system_prompt}

USER INSTRUCTION:
{instruction}
"""

        response = self.llm.generate(prompt)

        try:

            plan = json.loads(response)

        except json.JSONDecodeError as error:

            raise ValueError(
                f"Planner returned invalid JSON: {error}"
            )

        if not isinstance(plan, dict):
            raise ValueError("Invalid planner output")

        tasks = plan.get("tasks")

        if not isinstance(tasks, list) or not tasks:
            raise ValueError("Planner returned no tasks")

        if not all(
            isinstance(task, str) and task.strip()
            for task in tasks
        ):
            raise ValueError("Invalid task in execution plan")

        self.state.update(
            "execution_plan",
            tasks
        )

        self.state.add_history(
            "Planner completed execution plan"
        )

        return plan