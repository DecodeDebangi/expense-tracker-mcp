# Expense Tracker MCP

[![CI](https://github.com/DecodeDebangi/expense-tracker-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/DecodeDebangi/expense-tracker-mcp/actions/workflows/ci.yml)

Track your spending and income by chatting with Claude. Your records stay in one file on your own computer, and every total is calculated exactly by a database query, not by the AI.

It's an [MCP server](https://modelcontextprotocol.io), so it adds tools to Claude Desktop and Claude Code rather than being another app to open.

![Claude Code logging an expense, showing cash flow and arrears left, on fake demo data](docs/demo.gif)

## What you can say

| You say | What it does |
|---|---|
| "I spent ₹450 on lunch at Demo Cafe" | Saves ₹450 at Demo Cafe under Food, dated today |
| "₹100 on food" | Saves it without a merchant; it never invents one |
| "Paid my two-wheeler EMI, ₹3,200" | Saves it under Loans & EMIs |
| "Got my salary of ₹85,000 and ₹60,000 arrears for April to October" | Saves two income entries, with the months the arrears cover |
| "From the arrears I gave Maa ₹25,000 for the interiors" | Saves the expense and links it to the arrears, so you can ask what's left |
| "How much did I spend each day this week?" | Exact daily totals |
| "Show my cash flow since September" | Income, spending, net and savings rate for each month |

It also handles subcategories, several currencies (kept apart, never converted), duplicate checks before saving, and undoing deletes. Claude asks before creating a category that looks like one you already have.

Claude chooses the category and subcategory from what you say, so check its reply and ask it to fix anything it got wrong.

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

## Privacy

**Who can see your data?** Your records live in one file on your own computer. This app has no accounts, servers, analytics or telemetry, and it never connects to the internet. A test blocks all internet access and runs every tool, and CI runs it on macOS, Windows and Linux for every change.

**One limit to know about:** when you talk to Claude, what you type and what the tools send back become part of that conversation, so they go to Anthropic under its own data policies. The app can keep your records local, but it can't change how Claude handles your conversations.

**To delete everything:** delete the data folder below, and any backup folder you set, then remove the `expense-tracker` entry from Claude Desktop's settings or run `claude mcp remove expense-tracker`.

See [SECURITY.md](SECURITY.md) to report a problem privately.

## Tools

| Tool | What it does |
|---|---|
| `add_expense` | Log an expense, with optional merchant, subcategory, note, date and income link |
| `list_expenses` | List expenses with filters for dates, category, merchant and more |
| `update_expense` | Change any part of an expense |
| `delete_expense` / `restore_expense` | Delete an expense, or bring it back |
| `summarize` | Exact totals by category, subcategory, merchant, month or day |
| `list_categories` | Categories and subcategories with how many expenses each has |
| `manage_categories` | Create, rename, archive, merge categories and subcategories |
| `add_income` | Log salary, arrears, bonuses or other income, with the months it covers |
| `list_income` | List income, with how much of each entry linked expenses have used |
| `update_income` | Change any part of an income entry |
| `delete_income` / `restore_income` | Delete an income entry, or bring it back |
| `summarize_income` | Income totals by type, source or month, split into regular and one-off |
| `list_income_types` / `manage_income_types` | See and manage income types, and which count as regular |
| `cash_flow` | Income against spending per month, with net and savings rate |
| `export_csv` | Write expenses or income to a CSV file on your computer |
| `backup_status` | Whether automatic backups are working |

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
uv run expense-tracker-admin restore <path-to-backup>.db --force
```

Restoring saves a copy of the current database first. Quit Claude before restoring.

Backups stay on this computer, so they won't survive losing it. Point `backup_dir` at another drive if you want a copy elsewhere.

## Development

```bash
uv run pytest
```

Tests use fake data and a temporary home folder, so they never touch your real records. To record a demo safely, see [docs/recording-a-demo.md](docs/recording-a-demo.md). [PLAN.md](PLAN.md) has the roadmap.

## Licence

[MIT](LICENSE)
