import sys
from pathlib import Path

import pytest

from expense_tracker import config
from expense_tracker.config import (
    Settings,
    default_data_dir,
    ensure_config,
    load_settings,
    write_config,
)
from expense_tracker.errors import ExpenseError
from expense_tracker.server import backup_if_due
from expense_tracker.storage import Storage

CODE_FOLDER = Path(config.__file__).resolve().parents[2]
HOME = Path("/home/someone")


@pytest.mark.parametrize(
    ("platform", "environ", "expected"),
    [
        ("darwin", {}, HOME / "Library" / "Application Support" / "expense-tracker"),
        ("win32", {"APPDATA": "C:/Users/someone/AppData/Roaming"}, Path("C:/Users/someone/AppData/Roaming/expense-tracker")),
        ("win32", {}, HOME / "AppData" / "Roaming" / "expense-tracker"),
        ("linux", {"XDG_DATA_HOME": "/data"}, Path("/data/expense-tracker")),
        ("linux", {}, HOME / ".local" / "share" / "expense-tracker"),
    ],
)
def test_each_os_gets_its_usual_data_folder(platform, environ, expected) -> None:
    assert default_data_dir(environ, platform, HOME) == expected


def test_defaults_without_a_config_file(tmp_path: Path) -> None:
    settings = load_settings({"EXPENSE_DB_PATH": str(tmp_path / "expenses.db")})
    assert settings == Settings(db_path=tmp_path / "expenses.db", backup_dir=None, default_currency="INR")
    assert settings.local_backup_dir == tmp_path / "backups"


def test_default_location_is_never_inside_the_code_folder(isolated_home: Path) -> None:
    settings = load_settings()
    assert isolated_home in settings.db_path.parents
    assert CODE_FOLDER not in settings.db_path.parents
    assert CODE_FOLDER not in settings.local_backup_dir.parents


def test_config_file_next_to_the_database_is_used(tmp_path: Path) -> None:
    write_config(tmp_path / "config.toml", "usd", tmp_path / "my backups")
    settings = load_settings({"EXPENSE_DB_PATH": str(tmp_path / "expenses.db")})
    assert (settings.default_currency, settings.backup_dir) == ("USD", tmp_path / "my backups")


def test_environment_overrides_the_config_file(tmp_path: Path) -> None:
    write_config(tmp_path / "config.toml", "USD", tmp_path / "from-file")
    settings = load_settings({
        "EXPENSE_DB_PATH": str(tmp_path / "expenses.db"),
        "EXPENSE_BACKUP_DIR": str(tmp_path / "from-env"),
        "EXPENSE_DEFAULT_CURRENCY": "EUR",
    })
    assert (settings.default_currency, settings.backup_dir) == ("EUR", tmp_path / "from-env")


def test_awkward_paths_survive_a_round_trip(tmp_path: Path) -> None:
    awkward = Path('C:\\Users\\a "quoted" name\\backups')
    write_config(tmp_path / "config.toml", backup_dir=awkward)
    assert load_settings({"EXPENSE_DB_PATH": str(tmp_path / "expenses.db")}).backup_dir == awkward


@pytest.mark.parametrize(
    "text",
    ['default_currency = "XYZ"', 'backupdir = "/tmp"', "default_currency = 5", "not toml at all ["],
)
def test_bad_config_files_give_clear_errors(tmp_path: Path, text: str) -> None:
    (tmp_path / "config.toml").write_text(text)
    with pytest.raises(ExpenseError):
        load_settings({"EXPENSE_DB_PATH": str(tmp_path / "expenses.db")})


def test_first_run_creates_an_editable_config_and_keeps_an_existing_one(tmp_path: Path) -> None:
    settings = Settings(db_path=tmp_path / "data" / "expenses.db")
    ensure_config(settings)
    text = settings.config_path.read_text()
    assert 'default_currency = "INR"' in text
    assert "# backup_dir" in text

    write_config(settings.config_path, "USD")
    ensure_config(settings)
    assert 'default_currency = "USD"' in settings.config_path.read_text()


def test_startup_backup_runs_once_when_due_and_never_raises(storage: Storage, monkeypatch) -> None:
    settings = storage.settings
    backup_if_due(settings)
    backup_if_due(settings)
    assert len(list(settings.local_backup_dir.iterdir())) == 1

    monkeypatch.setattr("expense_tracker.backup._notify_failure", lambda: None)
    broken = Settings(db_path=settings.db_path, backup_dir=settings.data_dir / "missing" / "deeper")
    (settings.backup_status_path).unlink()
    backup_if_due(broken)
    assert "missing" in __import__("json").loads(settings.backup_status_path.read_text())["last_error"]
