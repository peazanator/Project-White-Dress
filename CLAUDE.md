# Project notes for Claude

This repo holds two unrelated things: a small Word Guess web game (root files) and the
**Screenshot Tool** in `screenshot-tool/`.

The owner is not a programmer. Explain things in plain language and don't ask them to type commands.

## "Run the screenshot tool on <file>"

When the user asks this, run it for them:

1. Find the spreadsheet they mean (an upload in the chat, or a file in the repo, e.g.
   `screenshot-tool/sample-data/news-sites.xlsx`).
2. Make sure the Python environment exists (cloud containers start fresh):
   `test -x .venv/bin/python || (python3 -m venv .venv && .venv/bin/pip install -q -r screenshot-tool/requirements.txt)`
   In the cloud, do **not** run `playwright install`; Chrome/Chromium are already present.
3. Run, from the repo root:
   `.venv/bin/python screenshot-tool/shoot.py "<file>" --name <short-run-name>`
   - add `--mobile` if they want 390px mobile captures too
   - add `--limit 3` (or `--rows 1-3`; numbers match the file names, first link = 1) for a test run
   - add `--resume` to continue the latest run with the same name (skips rows already OK)
   - `--workers N` changes how many pages run at once (default 3)
4. Output goes to `screenshot-tool/screenshots/<date>_<time>_<run-name>/` (git-ignored).
   Zip that folder and send it with SendUserFile, then summarise OK / Error counts and any
   error messages from `manifest.csv` in plain English.
5. Rows that fail with "Connection blocked by the network" mean the cloud environment's
   network policy doesn't allow that site. Tell the user which sites, and that they can allow
   them under the cloud environment menu → Edit → Network access (full access, or add the
   domains under Allowed domains). News sites also load images from other hosts
   (e.g. static01.nyt.com, media.cnn.com, a57.foxnews.com), so allow those too or the
   screenshots will be missing images.

Don't commit screenshot output unless the user asks.

## Tool layout

- `screenshot-tool/shoot.py` – the whole tool (CLI and the pop-up `--gui` mode)
- `screenshot-tool/Start Screenshot Tool (Mac).command` / `(Windows).bat` – double-click
  launchers that install Python deps into `screenshot-tool/.venv` on first run
- `screenshot-tool/How to use this.md` – the owner's plain-English guide; keep it in sync
