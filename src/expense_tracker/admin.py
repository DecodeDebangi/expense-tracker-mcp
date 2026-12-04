"""Maintenance commands that run without Claude: backups, restoring and the daily schedule."""

import argparse
import os
import plistlib
import subprocess
import sys
from pathlib import Path

from expense_tracker import backup, demo, setup
from expense_tracker.config import Settings, ensure_config, load_settings, write_config
from expense_tracker.db import migrate
from expense_tracker.errors import ExpenseError

LABEL = "local.expense-tracker.backup"
BACKUP_HOUR = 21


def plist_path() -> Path:
    return Path.home() / "Library" / "LaunchAgents" / f"{LABEL}.plist"


def build_plist(settings: Settings, python: str) -> dict:
    """Runs at 9pm and at login, so that a day the Mac was off still gets a backup.

    Other settings come from config.toml next to the database, so they aren't copied in here.
    """
    log = str(settings.data_dir / "backup.log")
    environment = {"EXPENSE_DB_PATH": str(settings.db_path)}
    return {
        "Label": LABEL,
        "ProgramArguments": [python, "-m", "expense_tracker.admin", "backup"],
        "EnvironmentVariables": environment,
        "StartCalendarInterval": {"Hour": BACKUP_HOUR, "Minute": 0},
        "RunAtLoad": True,
        "StandardOutPath": log,
        "StandardErrorPath": log,
    }


def _launchctl(*args: str, check: bool = True) -> None:
    subprocess.run(["launchctl", *args], check=check, capture_output=True)


def install_schedule(settings: Settings) -> None:
    settings.data_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = plist_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    domain = f"gui/{os.getuid()}"
    _launchctl("bootout", f"{domain}/{LABEL}", check=False)
    with open(path, "wb") as file:
        plistlib.dump(build_plist(settings, sys.executable), file)
    _launchctl("bootstrap", domain, str(path))


def uninstall_schedule() -> None:
    _launchctl("bootout", f"gui/{os.getuid()}/{LABEL}", check=False)
    plist_path().unlink(missing_ok=True)


SETUP_MESSAGES = {
    "added": "connected",
    "updated": "updated to this copy of the server",
    "unchanged": "already connected",
    "already_set_up": "already has an expense-tracker server, so it was left alone",
    "not_installed": "not found, so skipped",
    "skipped": "skipped",
}


def run_setup(args: argparse.Namespace) -> None:
    settings = load_settings()
    if settings.config_path.exists():
        print(f"Kept your existing settings in {settings.config_path}.")
    else:
        backup_dir = args.backup_dir.expanduser().resolve() if args.backup_dir else None
        write_config(settings.config_path, args.currency, backup_dir)
        settings = load_settings()
        print(f"Created settings in {settings.config_path}.")
    migrate(settings.db_path, settings.local_backup_dir)
    print(f"Database ready at {settings.db_path}.")

    command = setup.server_command()
    desktop = "skipped" if args.skip_desktop else setup.add_to_claude_desktop(
        setup.claude_desktop_config_path(os.environ), command
    )
    code = "skipped" if args.skip_code else setup.add_to_claude_code(command)
    print(f"Claude Desktop: {SETUP_MESSAGES[desktop]}.")
    print(f"Claude Code: {SETUP_MESSAGES[code]}.")
    if "added" in (desktop, code) or desktop == "updated":
        print("Restart Claude, then try: \"I spent 450 on lunch\".")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="expense-tracker-admin", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    first_run = commands.add_parser(
        "setup", help="create the database and settings, and connect the server to Claude"
    )
    first_run.add_argument("--currency", default="INR", help="default currency for a new settings file")
    first_run.add_argument("--backup-dir", type=Path, help="backup folder for a new settings file")
    first_run.add_argument("--skip-desktop", action="store_true", help="don't change Claude Desktop")
    first_run.add_argument("--skip-code", action="store_true", help="don't change Claude Code")
    commands.add_parser("init", help="create the database if it doesn't exist")
    demo_parser = commands.add_parser("demo-data", help="create a separate database of fake data for demos")
    demo_parser.add_argument("--db", type=Path, required=True, help="where to create the demo database")
    run = commands.add_parser("backup", help="back up now, unless one ran recently")
    run.add_argument("--force", action="store_true", help="back up even if one ran recently")
    commands.add_parser("status", help="show whether backups are working")
    restore = commands.add_parser("restore", help="restore a database from a backup file")
    restore.add_argument("file", type=Path)
    restore.add_argument("--to", type=Path, help="where to restore; defaults to the live database")
    restore.add_argument("--force", action="store_true", help="replace an existing database")
    commands.add_parser("install-schedule", help="run the local backup daily")
    commands.add_parser("uninstall-schedule", help="stop the daily backup")
    args = parser.parse_args(argv)

    try:
        settings = load_settings()
        if args.command == "setup":
            run_setup(args)
        elif args.command == "demo-data":
            target = args.db.expanduser().resolve()
            if target.exists() or target == settings.db_path.resolve():
                raise ExpenseError(f"{target} already exists. Demo data only goes into a new file.")
            from expense_tracker.storage import Storage

            counts = demo.load_demo_data(Storage(Settings(db_path=target)))
            print(f"Created {target} with {counts['expenses']} expenses and {counts['income']} income entries.")
        elif args.command == "init":
            migrate(settings.db_path, settings.local_backup_dir)
            ensure_config(settings)
            print(f"Database ready at {settings.db_path}.")
            print(f"Settings are in {settings.config_path}.")
        elif args.command == "backup":
            outcome = backup.run_backup(settings, force=args.force)
            print({"backed_up": f"Backed up to {outcome.path}", "skipped": "Backed up recently; skipped.",
                   "no_database": "No database yet; nothing to back up."}[outcome.status])
        elif args.command == "status":
            for key, value in backup.backup_health(settings).items():
                print(f"{key}: {value}")
        elif args.command == "restore":
            safety = backup.restore_backup(
                args.file, args.to or settings.db_path, settings.local_backup_dir, args.force
            )
            print(f"Restored to {args.to or settings.db_path}.")
            if safety:
                print(f"The replaced database was saved to {safety}.")
        elif args.command == "install-schedule":
            install_schedule(settings)
            print(f"Daily backup installed, to {settings.local_backup_dir}.")
        elif args.command == "uninstall-schedule":
            uninstall_schedule()
            print("Daily backup removed.")
    except ExpenseError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
