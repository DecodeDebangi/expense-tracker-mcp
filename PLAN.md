# Expense Tracker MCP: Plan

An open-source MCP server for logging and analysing personal expenses and income by chatting with Claude. Everyone installs and runs their own copy, so their financial data stays on their own computer and no one else has access to it.

## The product

**Who it's for:** people who already use Claude Desktop or Claude Code and want to track money by saying things like "spent ₹450 on lunch" rather than filling in another app. It suits Indian money life out of the box: INR by default, EMIs, family support, arrears, and linking an expense to the income that paid for it.

**The promise:**
- **Your data stays with you.** It lives in one file on your computer. There's no account, server or telemetry, and the app makes no network connections.
- **The numbers are exact.** Every total comes from a database query, never from the AI's own arithmetic.
- **Nothing is lost.** Deletes can be undone, backups run automatically, and upgrades back up first.

**One honest limit to state everywhere:** the app keeps your records local, but whatever you type to Claude, and what the tools send back to it, goes to Claude as part of the conversation. Anthropic's data policies cover that part, not this app. The README must say this plainly, so the privacy promise is never overstated.

**How success is measured:** you keep using it yourself, and other people install it and keep using it (GitHub stars, issues and installs over the first month after launch).

## Principles

- **Code on GitHub, data never.** Real data lives outside the repo, and CI fails if a database, export or statement file is ever tracked.
- **SQL does the maths, Claude does the explaining.**
- **Nothing is lost.** Soft deletes, automatic backups and versioned migrations.
- **Ask before changing structure.** Claude can log freely, but creating categories should be deliberate, because duplicates silently split totals.
- **Works without the author.** Installing and upgrading must not depend on a repo folder, a particular Mac, or anything that costs money.

## Stack

| Part | Choice | Why |
|---|---|---|
| Language and packages | Python, `uv` | A lockfile keeps it runnable for years |
| MCP | Official `mcp` Python SDK, pinned | Currently 2.3.0, where `FastMCP` is renamed `MCPServer` |
| Storage | SQLite | One file, no server, easy to back up and inspect |
| Transport | stdio | Local only; no network or login needed |
| Clients | Claude Desktop, Claude Code | Others that support local MCP servers may work, but aren't tested |
| Tests and CI | `pytest`, GitHub Actions | Runs on every push |

## Data model

**`expenses`**

| Column | Notes |
|---|---|
| `id` | UUID |
| `amount_minor` | Integer in paise or cents; must be positive |
| `currency` | ISO code such as `INR`; defaults to the configured currency |
| `occurred_on` | Local date of the expense, separate from when it was logged |
| `merchant` | Optional; never invented |
| `category_id` | Required |
| `subcategory_id` | Optional; must belong to the category, enforced by database triggers |
| `funded_by_income_id` | Optional link to the income that paid for it |
| `note` | Optional |
| `source`, `import_hash` | Reserved for imports; currently unused |
| `client_request_id` | Unique when present; makes retried requests safe |
| `created_at`, `updated_at` | UTC timestamps |
| `deleted_at` | Soft delete; hidden from queries unless asked for |

**`categories` and `subcategories`:** unique names (within a category, for subcategories) with `archived_at`. Merging moves every expense and archives the old one.

**`income`:** amount, currency, `received_on`, `income_type_id`, optional `source`, `period_start` and `period_end` (months covered, such as arrears) and `note`, with the same retry and soft-delete columns as expenses. Amounts are take-home.

**`income_types`:** `name`, `is_regular`, `archived_at`. Starts with Salary (regular), Arrear, Bonus and Extra Income.

**Paying from income:** a link can't exceed what's left of that income or cross currencies, and income with linked expenses can't be deleted. "Remaining" only counts linked expenses, so it isn't a bank balance.

**Multiple currencies:** totals are grouped by currency and never converted.

## Done so far

- **Foundations:** public repo, CI, and checks that keep private data out of git.
- **Core:** expense logging, categories, totals by category, merchant, month and day, CSV export, migrations, and daily backups with tested restores.
- **Real use:** connected to Claude Desktop and Claude Code, and used for real for a month (43 expenses, 3 income entries by 2026-12-04).
- **Additions from real use:** subcategories, Loans & EMIs, Family Support and Home categories, optional merchants, income tracking with links to expenses, and monthly cash flow.

## What a month of real use showed

- **Claude created near-duplicate categories,** such as `Loan EMI` alongside `Loans & EMIs`, and `Home & Interiors` alongside `Home`. They were merged on 2026-12-04, but the tools still allow it.
- **Subcategories went unused.** None of the 68 had a single entry, so Claude isn't choosing them.

## Milestones

### M1: Fix what real use showed

- **Stop near-duplicate categories.** Creating a category or subcategory whose name closely matches an existing one (ignoring case, plurals, "&" and "and", and word order) returns `similar_exists` with the matches, and only creates it with `confirmed=true`. The server instructions say to create categories only when the user asks.
- **Make subcategories get used.** When an expense is saved without a subcategory in a category that has them, the response lists the options so Claude can pick one or ask. The instructions say to choose one when it fits.
- **Check it worked:** after two weeks of use, no new near-duplicates exist and most new expenses in categories with subcategories have one.

**Done when:** tests cover the matching rules with real examples from this month, and the two-week check passes.

### M2: Portable and self-contained

- **Standard data locations:** the database and backups go in each OS's usual app-data folder (macOS Application Support, Windows `%APPDATA%`, Linux `$XDG_DATA_HOME`), not the repo. The current `EXPENSE_BACKUP_DIR` setting keeps working for existing setups.
- **Backups without a scheduler:** the server backs up when it starts if the last backup is over 20 hours old, which works on every OS. The macOS `launchd` job becomes optional.
- **A small config file** for the default currency and backup folder, created on first run, instead of environment variables only.
- **CI on macOS, Windows and Linux.**

**Done when:** the full test suite passes on all three, and a fresh install never writes inside the code folder.

**Status (2026-12-04):** built and tested on macOS. The author's config keeps backups in the repo's ignored `backups/` folder, by choice.

### M3: Easy install

People install from the GitHub README. The goal is to cut the steps where non-technical users get stuck, especially editing Claude's settings file by hand.

- **A `setup` command** that creates the database and config, and adds the server to Claude Desktop's settings file and Claude Code's server list itself. It backs up the settings file first, and only adds its own entry.
- **A short README path:** install `uv`, clone, run `setup`, restart Claude.
- **Publish to PyPI,** so `uvx` can run it without cloning. This is optional for launch, and needs the package name to be free.

**Done when:** someone new follows the README and logs a first expense in under five minutes, without opening a settings file.

**Status (2026-12-04):** `setup` built. A fresh clone with a temporary home folder on macOS ran setup in 6 seconds with packages already cached, connected both apps, and logged a first expense through the configured command. Windows setup is covered by CI tests but hasn't been run on a real Windows machine. PyPI is not done; `expense-tracker-mcp` was free on PyPI on 2026-12-04.

### M4: Privacy you can check

- **No network, tested:** a test runs every tool with outgoing network connections blocked and fails if anything tries to connect.
- **No telemetry, accounts or analytics,** stated in the README and checked during code review.
- **A plain privacy section:** what's stored, where, how to back it up, how to delete everything, and the limit about conversations with Claude.
- **`SECURITY.md`** for reporting problems, and an MIT licence.

**Done when:** the network test runs in CI, and the README answers "who can see my data?" in one paragraph.

**Status (2026-12-04):** built. The offline test runs every tool in-process and in a real server process with internet access blocked, plus the admin commands, and fails if a new tool isn't covered. A static check rejects networking imports in the app's code. GitHub's private vulnerability reporting must be turned on in the repo settings for `SECURITY.md` to work.

### M5: Launch

- README with a two-minute setup, example conversations and a tool reference.
- Demo GIF recorded on fake data only.
- Tagged `v1.0` release.
- Listings in MCP server directories, and posts where Claude users gather.

**Done when:** it's listed and announced, and the first outside install is confirmed.

**Status (2026-12-04):** README rewritten with examples and a tool reference that a test keeps in sync. `demo-data` creates a separate fake database, and `docs/recording-a-demo.md` shows how to record with it. Not done: the GIF, the `v1.0` tag and release, and listings, which need the author's go-ahead.

**Launched:** `v1.0.0` tagged on 2026-12-04, at the author's choice, before the M1 real-use check. That check still runs around 2026-12-18.

#### Where to list it (researched 2026-12-04)

| Directory | How | Needs | Status |
|---|---|---|---|
| [mcp.so](https://mcp.so/submit) | Form with the GitHub repo URL; reviewed before going live | Probably a sign-in. Skip the optional $39 paid listing. | Open |
| [Glama](https://glama.ai/mcp/servers) | "Add Server" button; process not documented | Unknown; check the button | Open |
| [punkpeye/awesome-mcp-servers](https://github.com/punkpeye/awesome-mcp-servers) | Pull request to README, under Finance & Fintech, alphabetical | A Glama listing badge or backlink in our README, checked before merging | Active |
| [mcpservers.org](https://mcpservers.org/submit) | Website form (wong2's list takes no PRs) | Not researched yet | Unknown |
| [Official MCP Registry](https://github.com/modelcontextprotocol/registry) | `mcp-publisher` CLI with GitHub login, name `io.github.DecodeDebangi/...` | A published package: PyPI, with an `mcp-name:` line in its README. Description of 100 characters or fewer. In preview. | Needs PyPI first |
| PulseMCP | Submissions paused since 2026-09-03; says it will pick up servers from the official registry | - | Paused |
| Smithery | Docs gone; now part of Arcade | - | Not viable |
| appcypher/awesome-mcp-servers | Archived 2026-08-01 | - | Closed |

### M6: Deeper analysis

Shaped by `QUESTIONS.md` and feedback after launch. Starting list:

- `compare_periods`: this month against last, by category.
- `trends`: month-by-month totals over time.
- `find_recurring`: subscriptions, EMIs and repeat charges.
- `set_budget` and `budget_status`: spending against limits, with `effective_from` dates so past months aren't rejudged.
- `find_anomalies`: spending far outside the usual range.
- Merchant rules, so a merchant like Swiggy always goes to Food.

**Done when:** each tool is tested against seed data with hand-calculated answers.

## Not planned

- **A hosted service:** running everyone's data on one server would break the core promise and make the project responsible for other people's financial data.
- **Phone access:** the earlier plan to host this for phone logging conflicts with keeping data local. A self-hosted option, where each person runs their own server, may be considered later if people ask.
- **Bank account syncing or statement import:** statement files are sensitive and often password protected.
- Multiple users, investments and paid services.

## Decisions

- [x] Open source, self-installed, local-only
- [x] Licence: MIT
- [x] Default currency: INR, configurable
- [x] Database: SQLite
- [x] Author's own backups stay in the repo's ignored `backups/` folder, set in their `config.toml`
- [x] Install from GitHub instructions, with a `setup` command doing the settings edits
- [ ] PyPI package name (check availability in M3)
- [ ] One-click Claude Desktop extension: only after launch, if non-technical users show interest, and only if its format supports Python servers
