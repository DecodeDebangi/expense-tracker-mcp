"""Where things live, and the settings people can change.

Settings come from environment variables first, then config.toml next to the database, then
defaults. Nothing is ever stored inside the code folder.
"""

import json
import os
import sys
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from expense_tracker.errors import ExpenseError
from expense_tracker.validation import parse_currency

APP_NAME = "expense-tracker"
CONFIG_NAME = "config.toml"
CONFIG_KEYS = ("default_currency", "backup_dir")


@dataclass(frozen=True)
class Settings:
    db_path: Path
    backup_dir: Path | None = None
    default_currency: str = "INR"

    @property
    def data_dir(self) -> Path:
        return self.db_path.parent

    @property
    def config_path(self) -> Path:
        return self.data_dir / CONFIG_NAME

    @property
    def local_backup_dir(self) -> Path:
        return self.backup_dir or self.data_dir / "backups"

    @property
    def export_dir(self) -> Path:
        return self.data_dir / "exports"

    @property
    def backup_status_path(self) -> Path:
        return self.data_dir / "backup-status.json"


def default_data_dir(
    environ: Mapping[str, str], platform: str = sys.platform, home: Path | None = None
) -> Path:
    """The folder each operating system expects an app's data in."""
    home = home or Path.home()
    if platform == "darwin":
        return home / "Library" / "Application Support" / APP_NAME
    if platform == "win32":
        return Path(environ.get("APPDATA") or home / "AppData" / "Roaming") / APP_NAME
    return Path(environ.get("XDG_DATA_HOME") or home / ".local" / "share") / APP_NAME


def _read_config(path: Path) -> dict[str, str]:
    try:
        with open(path, "rb") as file:
            values = tomllib.load(file)
    except FileNotFoundError:
        return {}
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise ExpenseError(f"Can't read the settings file {path}: {error}") from error
    unknown = set(values) - set(CONFIG_KEYS)
    if unknown:
        raise ExpenseError(f"Unknown settings in {path}: {', '.join(sorted(unknown))}.")
    if not all(isinstance(value, str) for value in values.values()):
        raise ExpenseError(f"Every setting in {path} must be text in quotes.")
    return values


def load_settings(environ: Mapping[str, str] | None = None) -> Settings:
    env = os.environ if environ is None else environ
    if env.get("EXPENSE_DB_PATH"):
        db_path = Path(env["EXPENSE_DB_PATH"]).expanduser()
    else:
        db_path = default_data_dir(env) / "expenses.db"
    from_file = _read_config(db_path.parent / CONFIG_NAME)
    backup_dir = env.get("EXPENSE_BACKUP_DIR") or from_file.get("backup_dir")
    currency = env.get("EXPENSE_DEFAULT_CURRENCY") or from_file.get("default_currency") or "INR"
    return Settings(
        db_path=db_path,
        backup_dir=Path(backup_dir).expanduser() if backup_dir else None,
        default_currency=parse_currency(currency),
    )


def write_config(path: Path, default_currency: str = "INR", backup_dir: Path | None = None) -> None:
    # JSON string escaping is valid TOML, which keeps Windows backslashes and quotes safe.
    backup_line = (
        f"backup_dir = {json.dumps(str(backup_dir))}"
        if backup_dir
        else '# backup_dir = "/path/to/folder"'
    )
    text = f"""# Expense Tracker settings. Delete this file to go back to the defaults.

# Currency used when you don't name one.
default_currency = {json.dumps(parse_currency(default_currency))}

# Folder for automatic backups. Leave it commented out to keep them in the
# "backups" folder next to the database.
{backup_line}
"""
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    partial = path.with_name(f".{path.name}.{os.getpid()}.partial")
    partial.write_text(text, encoding="utf-8")
    os.replace(partial, path)


def ensure_config(settings: Settings) -> None:
    """Create a settings file with the defaults on first run, so there's something to edit."""
    if not settings.config_path.exists():
        write_config(settings.config_path)
