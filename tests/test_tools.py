from pathlib import Path
import shutil

import pytest

from tools.files import list_files, read_file
from tools.search import search_code
from tools.safety import resolve_workspace_path, should_skip
from tools.tests import run_tests


def test_resolve_workspace_path_blocks_escape(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        resolve_workspace_path(tmp_path, "../outside.txt")


def test_read_file_returns_bounded_lines(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    target = tmp_path / "sample.py"
    target.write_text("one\ntwo\nthree\n", encoding="utf-8")
    monkeypatch.setenv("REPOPILOT_WORKSPACE", str(tmp_path))
    monkeypatch.setenv("REPOPILOT_MAX_FILE_LINES", "2")

    result = read_file("sample.py", start_line=1, end_line=3)

    assert result["path"] == "sample.py"
    assert [line["text"] for line in result["lines"]] == ["one", "two"]
    assert result["truncated"] is True


def test_secret_env_files_are_skipped(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / ".env").write_text("OPENAI_API_KEY=secret\n", encoding="utf-8")
    (tmp_path / ".~lock.README.md#").write_text("local editor lock\n", encoding="utf-8")
    (tmp_path / "main.py").write_text("print('ok')\n", encoding="utf-8")
    monkeypatch.setenv("REPOPILOT_WORKSPACE", str(tmp_path))

    listing = list_files("*", max_results=10)
    read_result = read_file(".env")

    assert ".env" not in listing["files"]
    assert ".~lock.README.md#" not in listing["files"]
    assert read_result["error"] == "Refusing to read skipped path: .env"
    assert should_skip(tmp_path / ".env") is True
    assert should_skip(tmp_path / ".~lock.README.md#") is True


def test_search_code_excludes_env_files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    if not shutil.which("rg"):
        pytest.skip("ripgrep is not installed")

    (tmp_path / ".env").write_text("SECRET_TOKEN=hidden\n", encoding="utf-8")
    (tmp_path / "app.py").write_text("SECRET_TOKEN = 'visible test fixture'\n", encoding="utf-8")
    monkeypatch.setenv("REPOPILOT_WORKSPACE", str(tmp_path))

    result = search_code("SECRET_TOKEN")

    assert result["count"] == 1
    assert result["matches"][0]["path"] == "app.py"


def test_run_tests_executes_workspace_local_pytest(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    tests_dir = tmp_path / "tests"
    tests_dir.mkdir()
    (tests_dir / "test_sample.py").write_text(
        "def test_sample():\n    assert 1 + 1 == 2\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("REPOPILOT_WORKSPACE", str(tmp_path))
    monkeypatch.setenv("REPOPILOT_TOOL_TIMEOUT_SECONDS", "10")

    result = run_tests("tests")

    assert result["exit_code"] == 0
    assert "1 passed" in result["output"]
