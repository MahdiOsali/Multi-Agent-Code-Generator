import subprocess
import sys
import re
import uuid

from pathlib import Path


class TestRunner:

    __test__ = False

    def __init__(
        self,
        project_root,
        timeout=120,
        use_docker=False
    ):

        self.project_root = Path(project_root).resolve()
        self.timeout = timeout
        self.use_docker = use_docker

        self.docker_image = "mas-sandbox:latest"

    def _docker_command(self, test_file, container_name):

        relative_path = test_file.relative_to(
            self.project_root
        ).as_posix()

        return [
            "docker",
            "run",
            "--rm",
            "--name",
            container_name,
            "--network",
            "none",
            "--read-only",
            "--cap-drop",
            "ALL",
            "--security-opt",
            "no-new-privileges",
            "--user",
            "10000:10000",
            "--memory",
            "4g",
            "--cpus",
            "2",
            "--pids-limit",
            "256",
            "--tmpfs",
            "/tmp:rw,size=536870912",
            "--mount",
            (
                f"type=bind,"
                f"source={self.project_root},"
                f"target=/workspace,readonly"
            ),
            "--workdir",
            "/workspace",
            "--env",
            "HOME=/tmp",
            "--env",
            "OMP_NUM_THREADS=2",
            "--env",
            "PYTHONDONTWRITEBYTECODE=1",
            "--entrypoint",
            "python",
            self.docker_image,
            "-m",
            "pytest",
            relative_path,
            "-v",
            "--tb=short",
            "-p",
            "no:cacheprovider"
        ]

    def _cleanup_container(self, container_name):

        if not container_name:
            return

        try:

            subprocess.run(
                ["docker", "rm", "-f", container_name],
                capture_output=True,
                timeout=15,
                shell=False
            )

        except (OSError, subprocess.TimeoutExpired):

            pass

    def run_tests(self, test_path):

        if not isinstance(test_path, str) or not test_path.strip():

            raise ValueError("Invalid test path")

        test_file = (
            self.project_root / test_path
        ).resolve()

        if not test_file.is_relative_to(self.project_root):

            raise ValueError(
                "Test path outside project directory"
            )

        if not test_file.is_file():

            raise FileNotFoundError(test_path)

        container_name = None

        if self.use_docker:

            container_name = (
                f"mas-test-{uuid.uuid4().hex[:12]}"
            )

            command = self._docker_command(
                test_file,
                container_name
            )

            print(
                "[SANDBOX] Running tests inside Docker..."
            )

        else:

            command = [
                sys.executable,
                "-m",
                "pytest",
                str(test_file),
                "-v",
                "--tb=short"
            ]

        try:

            result = subprocess.run(
                command,
                cwd=str(self.project_root),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=self.timeout,
                shell=False
            )

            output = (
                result.stdout
                + "\n"
                + result.stderr
            )

            summary_matches = re.findall(
                r"=+\s*(.*?)\s+in\s+[\d.]+s\s*=+",
                output
            )

            summary = (
                summary_matches[-1]
                if summary_matches
                else ""
            )

            def get_count(pattern):

                match = re.search(
                    pattern,
                    summary
                )

                return (
                    int(match.group(1))
                    if match
                    else 0
                )

            passed = get_count(r"(\d+)\s+passed")
            failed = get_count(r"(\d+)\s+failed")
            errors_count = get_count(r"(\d+)\s+errors?")

            execution_error = None

            if (
                self.use_docker
                and result.returncode in (125, 126, 127)
            ):

                execution_error = (
                    f"Docker execution failed: {result.stderr}"
                )

            return {
                "success": result.returncode == 0,
                "return_code": result.returncode,
                "tests_passed": passed,
                "tests_failed": failed,
                "tests_errors": errors_count,
                "output": output,
                "error": execution_error
            }

        except subprocess.TimeoutExpired:

            return {
                "success": False,
                "return_code": None,
                "tests_passed": 0,
                "tests_failed": 0,
                "tests_errors": 0,
                "output": "",
                "error": (
                    f"Tests timed out after "
                    f"{self.timeout} seconds"
                )
            }

        except OSError as error:

            return {
                "success": False,
                "return_code": None,
                "tests_passed": 0,
                "tests_failed": 0,
                "tests_errors": 0,
                "output": "",
                "error": str(error)
            }

        finally:

            if self.use_docker:

                self._cleanup_container(
                    container_name
                )