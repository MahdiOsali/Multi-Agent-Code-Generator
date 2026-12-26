from datetime import datetime
from core.config import MAX_ITERATIONS

class SharedState:

    def __init__(self):

        # User instruction
        self.user_instruction = ""

        # Project information
        self.project_name = ""
        self.project_path = ""
        self.generated_filename = ""
        self.programming_language = "python"
        self.test_filename = ""

        # Generated code
        self.generated_code = ""
        self.generated_test_filename = ""
        self.generated_test_code = ""

        # Planning
        self.execution_plan = []

        # Review results
        self.review_result = {}

        # Test results
        self.test_results = {}

        # Debugging
        self.debug_feedback = ""

        # Execution information
        self.execution_output = ""
        self.execution_error = ""
        self.execution_result = {}

        # System status
        self.status = "idle"
        self.iteration = 0
        self.max_iterations = MAX_ITERATIONS
        self.final_report = {}

        # Agent history
        self.history = []

        # Creation time
        self.created_at = datetime.now()

    def update(self, key, value):

        if not hasattr(self, key):
            raise AttributeError(
                f"Invalid state attribute: {key}"
            )

        setattr(self, key, value)

        self.add_history(
            f"Updated {key}"
        )

    def add_history(self, message):

        timestamp = datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        self.history.append({
            "timestamp": timestamp,
            "message": message
        })

    def get(self, key):

        if not hasattr(self, key):
            raise AttributeError(
                f"Invalid state attribute: {key}"
            )

        return getattr(self, key)

    def reset_iteration(self):

        self.iteration = 0
        self.add_history(
            "Iteration counter reset"
        )

    def get_summary(self):

        return {
            "project_name": self.project_name,
            "status": self.status,
            "iteration": self.iteration,
            "generated_filename": self.generated_filename,
            "programming_language": self.programming_language,
            "history_count": len(self.history)
        }