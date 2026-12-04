import json
import subprocess
from datetime import datetime
from pathlib import Path

import pytest

from expense_tracker import admin, setup
from expense_tracker.errors import ExpenseError
from expense_tracker.setup import (
    SERVER_NAME,
    add_to_claude_code,
    add_to_claude_desktop,
    claude_desktop_config_path,
)

COMMAND = ["/venv/python", "-m", "expense_tracker.server"]
ENTRY = {"command": "/venv/python", "args": ["-m", "expense_tracker.server"]}
NOW = datetime(2026, 12, 4, 10, 0, 0)


@pytest.fixture
def desktop(tmp_path: Path) -> Path:
    folder = tmp_path / "Claude"
    folder.mkdir()
    return folder / "claude_desktop_config.json"


def test_settings_file_locations() -> None:
    home = Path("/home/someone")
    assert claude_desktop_config_path({}, "darwin", home) == home / "Library/Application Support/Claude/claude_desktop_config.json"
    assert claude_desktop_config_path({"APPDATA": "C:/AppData"}, "win32", home) == Path("C:/AppData/Claude/claude_desktop_config.json")
    assert claude_desktop_config_path({}, "linux", home) is None


def test_adds_entry_and_keeps_everything_else(desktop: Path) -> None:
    original = {"mcpServers": {"other": {"command": "x"}}, "preferences": {"theme": "dark"}}
    desktop.write_text(json.dumps(original))

    assert add_to_claude_desktop(desktop, COMMAND, NOW) == "added"

    data = json.loads(desktop.read_text())
    assert data["mcpServers"] == {"other": {"command": "x"}, SERVER_NAME: ENTRY}
    assert data["preferences"] == {"theme": "dark"}
    backup = desktop.with_name("claude_desktop_config.json.backup-20261204-100000")
    assert json.loads(backup.read_text()) == original


def test_running_twice_changes_nothing(desktop: Path) -> None:
    add_to_claude_desktop(desktop, COMMAND, NOW)
    before = desktop.read_text()
    assert add_to_claude_desktop(desktop, COMMAND, NOW) == "unchanged"
    assert desktop.read_text() == before
    assert len(list(desktop.parent.iterdir())) == 1


def test_existing_entry_is_updated_with_a_backup(desktop: Path) -> None:
    desktop.write_text(json.dumps({"mcpServers": {SERVER_NAME: {"command": "/old/path"}}}))
    assert add_to_claude_desktop(desktop, COMMAND, NOW) == "updated"
    assert json.loads(desktop.read_text())["mcpServers"][SERVER_NAME] == ENTRY
    assert len(list(desktop.parent.glob("*.backup-*"))) == 1


def test_missing_or_empty_file_is_created(desktop: Path) -> None:
    assert add_to_claude_desktop(desktop, COMMAND, NOW) == "added"
    desktop.write_text("")
    assert add_to_claude_desktop(desktop, COMMAND, NOW) == "added"
    assert json.loads(desktop.read_text()) == {"mcpServers": {SERVER_NAME: ENTRY}}


@pytest.mark.parametrize("text", ["{not json", json.dumps({"mcpServers": []}), json.dumps([1])])
def test_unexpected_files_are_never_changed(desktop: Path, text: str) -> None:
    desktop.write_text(text)
    with pytest.raises(ExpenseError, match="wasn't changed"):
        add_to_claude_desktop(desktop, COMMAND, NOW)
    assert desktop.read_text() == text
    assert len(list(desktop.parent.iterdir())) == 1


def test_no_claude_desktop_means_no_changes(tmp_path: Path) -> None:
    assert add_to_claude_desktop(tmp_path / "missing" / "config.json", COMMAND) == "not_installed"
    assert add_to_claude_desktop(None, COMMAND) == "not_installed"
    assert not (tmp_path / "missing").exists()


class FakeClaude:
    def __init__(self, has_server: bool = False, add_fails: bool = False) -> None:
        self.has_server, self.add_fails, self.calls = has_server, add_fails, []

    def __call__(self, args, **kwargs) -> subprocess.CompletedProcess:
        self.calls.append(args)
        if args[1:3] == ["mcp", "get"]:
            return subprocess.CompletedProcess(args, 0 if self.has_server else 1, "", "")
        return subprocess.CompletedProcess(args, 1 if self.add_fails else 0, "", "bad config")


def test_claude_code_gets_the_server_for_all_projects() -> None:
    fake = FakeClaude()
    assert add_to_claude_code(COMMAND, which=lambda _: "claude", run=fake) == "added"
    assert fake.calls[-1] == ["claude", "mcp", "add", "--scope", "user", SERVER_NAME, "--", *COMMAND]


def test_claude_code_existing_server_is_left_alone() -> None:
    fake = FakeClaude(has_server=True)
    assert add_to_claude_code(COMMAND, which=lambda _: "claude", run=fake) == "already_set_up"
    assert len(fake.calls) == 1


def test_claude_code_problems_are_reported() -> None:
    assert add_to_claude_code(COMMAND, which=lambda _: None) == "not_installed"
    with pytest.raises(ExpenseError, match="bad config"):
        add_to_claude_code(COMMAND, which=lambda _: "claude", run=FakeClaude(add_fails=True))


def test_setup_command_end_to_end(isolated_home: Path, monkeypatch, capsys) -> None:
    desktop_file = isolated_home / "Claude" / "claude_desktop_config.json"
    desktop_file.parent.mkdir()
    monkeypatch.setattr(setup, "claude_desktop_config_path", lambda environ: desktop_file)
    fake = FakeClaude()
    monkeypatch.setattr(setup, "add_to_claude_code", lambda command: add_to_claude_code(command, lambda _: "claude", fake))

    assert admin.main(["setup", "--currency", "usd"]) == 0
    output = capsys.readouterr().out
    assert "Claude Desktop: connected." in output
    assert "Claude Code: connected." in output
    assert "Restart Claude" in output
    settings = admin.load_settings()
    assert settings.default_currency == "USD"
    assert settings.db_path.is_file()
    assert json.loads(desktop_file.read_text())["mcpServers"][SERVER_NAME]["args"] == ["-m", "expense_tracker.server"]

    assert admin.main(["setup", "--skip-code"]) == 0
    output = capsys.readouterr().out
    assert "Kept your existing settings" in output
    assert "Claude Desktop: already connected." in output
    assert "Claude Code: skipped." in output
    assert "Restart Claude" not in output
