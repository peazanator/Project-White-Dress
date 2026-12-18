# Project notes for Claude

This repo holds two unrelated things: a small Word Guess web game (root files) and the
**Screenshot Tool** in `screenshot-tool/`.

The owner is not a programmer. Explain things in plain language and don't ask them to type commands.

## "Run the screenshot tool on <file / this list>"

When the user asks this, run it for them:

1. Get the list:
   - an uploaded spreadsheet (.xlsx / .csv / .txt), or a file in the repo such as
     `screenshot-tool/sample-data/news-sites.xlsx`; any columns are fine, a header row is optional;
   - or URLs pasted into the chat: write them to `screenshot-tool/inputs/<run-name>.csv` with a
     `URL` header, one URL per line, blank lines dropped (`inputs/` is git-ignored).
2. Make sure the Python environment exists (cloud containers start fresh):
   `test -x .venv/bin/python || (python3 -m venv .venv && .venv/bin/pip install -q -r screenshot-tool/requirements.txt)`
   In the cloud, do **not** run `playwright install`; Chrome/Chromium are already present.
3. Allow the sites first. The cloud network only reaches allowed hosts.
   `.venv/bin/python screenshot-tool/shoot.py --list-sites "<file>"` prints the hosts. Compare them
   with get_environment's allowed hosts, and request any missing ones in ONE update_environment
   call (`add_allowed_hosts`, both `www.` and bare forms). The user approves it on a card.
4. Run, from the repo root:
   `.venv/bin/python screenshot-tool/shoot.py "<file>" --name <short-run-name>`
   - add `--mobile` if they want 390px mobile captures too
   - add `--limit 3` (or `--rows 1-3`; numbers match the file names, first link = 1) for a test run
   - add `--resume` to continue the latest run with the same name (skips rows already OK)
   - `--workers N` changes how many pages run at once (default 3)
5. Output goes to `screenshot-tool/screenshots/<date>_<time>_<run-name>/` (git-ignored).
   Look at one or two screenshots (crop the top) to check for pop-ups or missing images.
   Zip the run folder (leave out `.progress.jsonl`) and send it with SendUserFile, then
   summarise OK / Error counts and the error messages from `manifest.csv` in plain English.
6. If images are missing, the agent-proxy lines after the run list hosts that were refused. Offer
   to allow the ones that belong to the site itself (its CDN / image hosts, e.g. static01.nyt.com,
   media.cnn.com); ignore ad and tracking hosts. Then do a fresh run (not --resume, since those
   rows already count as OK).

Don't commit screenshot output unless the user asks.

## Tool layout

- `screenshot-tool/shoot.py` – the whole tool (CLI and the pop-up `--gui` mode)
- `screenshot-tool/Start Screenshot Tool (Mac).command` / `(Windows).bat` – double-click
  launchers that install Python deps into `screenshot-tool/.venv` on first run
- `screenshot-tool/How to use this.md` – the owner's plain-English guide; keep it in sync
