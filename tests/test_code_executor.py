
from tools.code_executor import CodeExecutor


def test_successful_execution(tmp_path):

    executor = CodeExecutor(tmp_path)

    (tmp_path / "main.py").write_text(
        "print('Hello MAS')",
        encoding="utf-8"
    )

    result = executor.execute("main.py")

    assert result["success"] is True
    assert result["stdout"].strip() == "Hello MAS"
    assert result["return_code"] == 0


def test_execution_error(tmp_path):

    executor = CodeExecutor(tmp_path)

    (tmp_path / "main.py").write_text(
        "print(1 / 0)",
        encoding="utf-8"
    )

    result = executor.execute("main.py")

    assert result["success"] is False
    assert "ZeroDivisionError" in result["stderr"]


def test_timeout(tmp_path):

    executor = CodeExecutor(
        tmp_path,
        timeout=2
    )

    (tmp_path / "main.py").write_text(
        "while True:\n    pass",
        encoding="utf-8"
    )

    result = executor.execute("main.py")

    assert result["success"] is False
    assert "timed out" in result["error"]


def test_missing_file(tmp_path):

    executor = CodeExecutor(tmp_path)

    try:
        executor.execute("missing.py")
        assert False

    except FileNotFoundError:
        assert True


def test_invalid_extension(tmp_path):

    executor = CodeExecutor(tmp_path)

    (tmp_path / "main.txt").write_text(
        "Hello",
        encoding="utf-8"
    )

    try:
        executor.execute("main.txt")
        assert False

    except ValueError:
        assert True


def test_path_traversal(tmp_path):

    executor = CodeExecutor(tmp_path)

    try:
        executor.execute("../outside.py")
        assert False

    except ValueError:
        assert True
