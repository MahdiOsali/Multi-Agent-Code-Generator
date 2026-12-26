
import subprocess
import sys
from pathlib import Path


class CodeExecutor:

    def __init__(self, project_root, timeout=30):

        self.project_root = Path(project_root).resolve()
        self.timeout = timeout

        self.project_root.mkdir(
            parents=True,
            exist_ok=True
        )

    def execute(self, filename):

        if not isinstance(filename, str) or not filename.strip():
            raise ValueError("Invalid filename")

        file_path = (self.project_root / filename).resolve()

        if not file_path.is_relative_to(self.project_root):
            raise ValueError("Access outside project directory is forbidden")

        if not file_path.is_file():
            raise FileNotFoundError(filename)

        if file_path.suffix.lower() != ".py":
            raise ValueError("Only Python files can be executed")

        try:

            result = subprocess.run(
                [
                    sys.executable,
                    "-I",
                    str(file_path)
                ],
                cwd=str(self.project_root),
                capture_output=True,
                text=True,
                timeout=self.timeout,
                shell=False
            )

            return {
                "success": result.returncode == 0,
                "return_code": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "error": None
            }

        except subprocess.TimeoutExpired:

            return {
                "success": False,
                "return_code": None,
                "stdout": "",
                "stderr": "",
                "error": f"Execution timed out after {self.timeout} seconds"
            }

        except OSError as error:

            return {
                "success": False,
                "return_code": None,
                "stdout": "",
                "stderr": "",
                "error": str(error)
            }
