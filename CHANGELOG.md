# Changelog

## 1.0.0 (2026-12-04)

First public release.

- Log expenses and income by chatting with Claude Desktop or Claude Code.
- Categories and subcategories, including Loans & EMIs, Family Support and Home. Claude asks before creating a category that looks like an existing one.
- Income tracking for salary, arrears, bonuses and extra income, with the months each payment covers. Expenses can be linked to the income that paid for them, so you can see what's left.
- Exact totals by category, subcategory, merchant, month or day, plus monthly cash flow with net and savings rate. Currencies are kept apart, never converted.
- Duplicate checks before saving, undo for deletes, and CSV export.
- Data stays in one SQLite file in your computer's app-data folder. The app makes no network connections, and a test checks that on every change.
- Automatic backups when Claude starts the server, keeping the newest 30 plus one a month for two years, with a tested restore command.
- `setup` command that connects the server to Claude Desktop and Claude Code.
- Tested on macOS, Windows and Linux.

Known limits: Claude chooses categories from what you say, so check its replies. Backups stay on your computer unless you point them at another drive.
