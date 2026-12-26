
from pathlib import Path


class FileManager:

    def __init__(self, project_root):

        self.project_root = Path(project_root).resolve()

        self.project_root.mkdir(
            parents=True,
            exist_ok=True
        )

    def get_file_path(self, filename):

        if not isinstance(filename, str) or not filename.strip():
            raise ValueError("Invalid filename")

        file_path = (self.project_root / filename).resolve()

        # Prevent path traversal
        if not file_path.is_relative_to(self.project_root):
            raise ValueError("Access outside project directory is forbidden")

        return file_path

    def write_code(self, filename, code, overwrite=False):

        if not isinstance(code, str) or not code.strip():
            raise ValueError("Code cannot be empty")

        file_path = self.get_file_path(filename)

        if file_path.exists() and not overwrite:
            raise FileExistsError(
                f"File already exists: {filename}"
            )

        file_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        file_path.write_text(
            code,
            encoding="utf-8"
        )

        return str(file_path)

    def read_file(self, filename):

        file_path = self.get_file_path(filename)

        if not file_path.is_file():
            raise FileNotFoundError(filename)

        return file_path.read_text(
            encoding="utf-8"
        )

    def delete_file(self, filename):

        file_path = self.get_file_path(filename)

        if not file_path.is_file():
            raise FileNotFoundError(filename)

        file_path.unlink()

        return True

    def list_files(self):

        return [
            str(path.relative_to(self.project_root))
            for path in self.project_root.rglob("*")
            if path.is_file()
        ]

    def file_exists(self, filename):

        file_path = self.get_file_path(filename)

        return file_path.is_file()
