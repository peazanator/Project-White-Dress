#!/usr/bin/env python3
"""
Helpers for saving a run to Google Drive.

    python drive_manifest.py plan <run-folder>
        Prints one JSON line per screenshot to upload: its local path, sha256, the Drive
        folders to put it in, and its Drive title (the page's title, exactly as in its HTML
        <title>; the URL if the page had no title).

    python drive_manifest.py <run-folder> <links.json>
        Makes a copy of the run's manifest.xlsx whose screenshot links open the Drive copies.

links.json maps each screenshot's path inside the run folder (as it appears in the
manifest, e.g. "omnipod.com/_home/0001__home__omnipod.png") to its Google Drive URL.
Writes <run-folder>/manifest-drive.xlsx, ready to upload to Drive as a Google Sheet.
"""
import hashlib
import json
import sys
from pathlib import Path

import openpyxl

LINK_HEADERS = {"Screenshot", "Mobile Screenshot"}


def main(run_dir: str, links_file: str) -> None:
    run = Path(run_dir)
    links = json.loads(Path(links_file).read_text(encoding="utf-8"))
    wb = openpyxl.load_workbook(run / "manifest.xlsx")
    changed = missing = 0
    for ws in wb.worksheets:
        header_row, cols = None, []
        for row in ws.iter_rows(min_row=1, max_row=30):
            found = [c.column for c in row if isinstance(c.value, str) and c.value.strip() in LINK_HEADERS]
            if found:
                header_row, cols = row[0].row, found
                break
        if header_row is None:
            continue
        for col in cols:
            for r in range(header_row + 1, ws.max_row + 1):
                cell = ws.cell(row=r, column=col)
                if not cell.value:
                    continue
                url = links.get(str(cell.value))
                if url:
                    cell.hyperlink = url
                    cell.style = "Hyperlink"
                    changed += 1
                else:
                    cell.hyperlink = None
                    missing += 1
    out = run / "manifest-drive.xlsx"
    wb.save(out)
    print(f"Wrote {out} ({changed} links to Drive" + (f", {missing} without a Drive copy" if missing else "") + ")")


def plan(run_dir: str) -> None:
    run = Path(run_dir).resolve()
    latest = {}
    prog = run / ".progress.jsonl"
    if not prog.exists():
        sys.exit(f"No .progress.jsonl in {run}")
    for line in prog.read_text(encoding="utf-8").splitlines():
        try:
            rec = json.loads(line)
            latest[int(rec["row"])] = rec
        except (ValueError, KeyError):
            continue
    for row in sorted(latest):
        rec = latest[row]
        title = rec.get("drive_title") or rec.get("sheet_url") or rec.get("url")
        for key in ("file", "mobile_file"):
            rel = rec.get(key)
            if not rel or not (run / rel).exists():
                continue
            path = run / rel
            print(json.dumps({
                "row": rec.get("index", row), "manifest_path": rel,
                "folders": [run.name] + rel.split("/")[:-1],
                "drive_title": title, "path": str(path),
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            }))


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "plan":
        plan(sys.argv[2])
    elif len(sys.argv) == 3:
        main(sys.argv[1], sys.argv[2])
    else:
        sys.exit(__doc__)
