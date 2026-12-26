
from tools.test_runner import TestRunner


def test_successful_tests(tmp_path):

    (tmp_path / "test_sample.py").write_text(
        "def test_add():\n"
        "    assert 2 + 2 == 4\n",
        encoding="utf-8"
    )

    runner = TestRunner(tmp_path)

    result = runner.run_tests("test_sample.py")

    assert result["success"] is True
    assert result["tests_passed"] == 1
    assert result["tests_failed"] == 0


def test_failed_tests(tmp_path):

    (tmp_path / "test_sample.py").write_text(
        "def test_add():\n"
        "    assert 2 + 2 == 5\n",
        encoding="utf-8"
    )

    runner = TestRunner(tmp_path)

    result = runner.run_tests("test_sample.py")

    assert result["success"] is False
    assert result["tests_failed"] == 1


def test_missing_test_file(tmp_path):

    runner = TestRunner(tmp_path)

    try:
        runner.run_tests("missing.py")
        assert False

    except FileNotFoundError:
        assert True


def test_path_traversal(tmp_path):

    runner = TestRunner(tmp_path)

    try:
        runner.run_tests("../outside.py")
        assert False

    except ValueError:
        assert True


def test_timeout(tmp_path):

    (tmp_path / "test_slow.py").write_text(
        "import time\n"
        "def test_slow():\n"
        "    time.sleep(10)\n",
        encoding="utf-8"
    )

    runner = TestRunner(tmp_path, timeout=2)

    result = runner.run_tests("test_slow.py")

    assert result["success"] is False
    assert result["error"] is not None
