# Expense Tracker MCP

A personal MCP server for logging and evaluating expenses through Claude. Totals come from SQL rather than Claude's own arithmetic. It's in early development; see [PLAN.md](PLAN.md).

Only code and fake test data live in this repo. Your expenses are stored in a database in your computer's app-data folder, never inside the code folder.

## Setup

Works on macOS, Windows and Linux, with Claude Desktop (macOS and Windows) or Claude Code.

1. Install [uv](https://docs.astral.sh/uv/getting-started/installation/).
2. Download this repo and set it up:

   ```bash
   git clone https://github.com/DecodeDebangi/expense-tracker-mcp.git
   cd expense-tracker-mcp
   uv run expense-tracker-admin setup
   ```

   `setup` creates your database and settings, and connects the server to Claude Desktop and Claude Code if they're installed. It saves a copy of Claude Desktop's settings file before changing it, and only adds its own entry.

3. Restart Claude, then say something like "I spent ₹450 on lunch".

Options: `--currency USD` sets a different default currency, `--backup-dir PATH` keeps backups elsewhere, and `--skip-desktop` or `--skip-code` leaves that app alone.

On macOS you can also add a daily 9pm backup with `uv run expense-tracker-admin install-schedule`.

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
uv run expense-tracker-admin status
uv run expense-tracker-admin backup --force
uv run expense-tracker-admin restore backups/<file>.db --force
```

Restoring saves a copy of the current database first. Quit Claude before restoring.

Backups stay on this computer, so they won't survive losing it. Point `backup_dir` at another drive if you want a copy elsewhere.
