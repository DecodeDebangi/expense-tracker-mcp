# Expense Tracker MCP

A personal MCP server for logging and evaluating expenses through Claude. Totals come from SQL rather than Claude's own arithmetic. It's in early development; see [PLAN.md](PLAN.md).

Only code and fake test data live in this repo. Your expenses are stored in a database in your computer's app-data folder, never inside the code folder.

## Setup

Works on macOS, Windows and Linux. Requires [uv](https://docs.astral.sh/uv/).

```bash
uv sync
.venv/bin/expense-tracker-admin init
.venv/bin/expense-tracker-admin install-schedule   # optional, macOS only: extra daily backup at 9pm and at login
```

Connect it to Claude Code:

```bash
claude mcp add --scope user expense-tracker -- "$PWD/.venv/bin/expense-tracker"
```

For Claude Desktop, add this to `claude_desktop_config.json` using the full path, then restart the app:

```json
{ "mcpServers": { "expense-tracker": { "command": "/full/path/to/.venv/bin/expense-tracker" } } }
```

## Where your data lives

| OS | Folder |
|---|---|
| macOS | `~/Library/Application Support/expense-tracker` |
| Windows | `%APPDATA%\\expense-tracker` |
| Linux | `$XDG_DATA_HOME/expense-tracker`, or `~/.local/share/expense-tracker` |

That folder holds the database, `config.toml`, and a `backups` folder. Edit `config.toml` to change the default currency or the backup folder.

## Backups

The server backs up automatically whenever Claude starts it, if the last backup is more than 20 hours old. It keeps the newest 30 backups plus one per month for two years.


```bash
.venv/bin/expense-tracker-admin status
.venv/bin/expense-tracker-admin backup --force
.venv/bin/expense-tracker-admin restore backups/<file>.db --force
```

Restoring saves a copy of the current database first. Quit Claude before restoring.

Backups stay on this computer, so they won't survive losing it. Point `backup_dir` at another drive if you want a copy elsewhere.
