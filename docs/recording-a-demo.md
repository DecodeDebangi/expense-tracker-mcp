# Recording a demo

Demos must use fake data only. These steps make Claude Code use a separate demo database inside one folder, so your real records can't appear on screen.

1. Create a folder with the demo database, from the repo folder:

   ```bash
   mkdir -p ~/expense-demo
   uv run expense-tracker-admin demo-data --db ~/expense-demo/demo.db
   ```

   That's three months of made-up salary, spending, EMIs, family support and arrears that paid for interiors.

2. Point Claude Code at the demo database for that folder only:

   ```bash
   cd ~/expense-demo
   claude mcp add --scope local expense-tracker -e EXPENSE_DB_PATH="$HOME/expense-demo/demo.db" -- "/full/path/to/expense-tracker-mcp/.venv/bin/python" -m expense_tracker.server
   claude mcp get expense-tracker
   ```

   Check that `get` shows **Local config** and the demo database path. Claude Code warns that the name exists in two scopes; inside this folder the local, demo one is used.

3. Start `claude` in that folder, then begin recording with `Cmd+Shift+5` on macOS. Good prompts to show:
   - "I spent ₹320 on chai and snacks today"
   - "How much did I spend on groceries each month?"
   - "Show my cash flow for September to November"
   - "How much of my arrears is left?"

4. Turn the recording into a GIF:

   ```bash
   ffmpeg -i recording.mov -vf "fps=12,scale=900:-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse" docs/demo.gif
   ```

5. Remove the demo override when you're done:

   ```bash
   cd ~/expense-demo && claude mcp remove --scope local expense-tracker
   ```

Before committing a GIF, watch it through once to check that no real names, amounts or other windows appear.
