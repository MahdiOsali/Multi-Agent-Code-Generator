
import pytest

from tools.file_manager import FileManager


@pytest.fixture
def manager(tmp_path):

    return FileManager(tmp_path / "test_project")


def test_write_file(manager):

    path = manager.write_code(
        "main.py",
        "print('Hello MAS')"
    )

    assert manager.file_exists("main.py")
    assert "main.py" in path


def test_read_file(manager):

    manager.write_code(
        "main.py",
        "print('Hello MAS')"
    )

    content = manager.read_file("main.py")

    assert content == "print('Hello MAS')"


def test_overwrite_protection(manager):

    manager.write_code(
        "main.py",
        "print('First')"
    )

    with pytest.raises(FileExistsError):

        manager.write_code(
            "main.py",
            "print('Second')"
        )


def test_overwrite_enabled(manager):

    manager.write_code(
        "main.py",
        "print('First')"
    )

    manager.write_code(
        "main.py",
        "print('Second')",
        overwrite=True
    )

    assert manager.read_file("main.py") == "print('Second')"


def test_path_traversal_protection(manager):

    with pytest.raises(ValueError):

        manager.write_code(
            "../outside.py",
            "print('Unsafe')"
        )


def test_delete_file(manager):

    manager.write_code(
        "main.py",
        "print('Hello')"
    )

    assert manager.delete_file("main.py") is True
    assert not manager.file_exists("main.py")


def test_list_files(manager):

    manager.write_code("main.py", "print('A')")
    manager.write_code("utils.py", "print('B')")

    files = manager.list_files()

    assert len(files) == 2
    assert "main.py" in files
    assert "utils.py" in files
