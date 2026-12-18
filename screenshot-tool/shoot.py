#!/usr/bin/env python3
"""
Screenshot Tool
===============
Takes a full-page screenshot of every URL in a spreadsheet (.xlsx or .csv),
files them in tidy folders, and writes a manifest that ties each image back
to its spreadsheet row.

Run with no arguments (or --gui) for pop-up windows, or from a terminal:

    python shoot.py my-sheet.xlsx --name launch-audit --mobile --workers 3

See "How to use this.md" for the plain-English guide.
"""
from __future__ import annotations

import argparse
import asyncio
import csv
import hashlib
import io
import json
import logging
import os
import re
import subprocess
import sys
import time
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

TOOL_DIR = Path(__file__).resolve().parent
DEFAULT_OUT = TOOL_DIR / "screenshots"

# --------------------------------------------------------------------------
# Settings
# --------------------------------------------------------------------------

DESKTOP_WIDTH = 1440
DESKTOP_HEIGHT = 900
MOBILE_WIDTH = 390
MOBILE_HEIGHT = 844

ADDED_COLUMNS = [
    "Screenshot",
    "Page Title",
    "Final URL",
    "HTTP Status",
    "Page Height (px)",
    "Captured At",
    "Result",
    "Error Message",
]

URL_HEADER_EXACT = {
    "url", "urls", "link", "links", "address", "web address", "website",
    "website url", "site", "site url", "page", "page url", "web page",
    "webpage", "href", "landing page", "landing page url", "full url",
}
URL_HEADER_WORDS = ("url", "link", "address", "website", "web page", "webpage")
URL_HEADER_EXCLUDE = ("email", "e-mail", "mail", "ip address", "street", "postal", "billing", "shipping")

WINDOWS_RESERVED = {
    "con", "prn", "aux", "nul",
    *(f"com{i}" for i in range(1, 10)),
    *(f"lpt{i}" for i in range(1, 10)),
}

DISABLE_MOTION_CSS = """
*, *::before, *::after {
  animation-duration: 0s !important;
  animation-delay: 0s !important;
  animation-iteration-count: 1 !important;
  transition-duration: 0s !important;
  transition-delay: 0s !important;
  scroll-behavior: auto !important;
  caret-color: transparent !important;
}
"""

# Cookie / consent banners: buttons we try to click, in order.
CONSENT_BUTTONS = [
    "#onetrust-accept-btn-handler",                 # OneTrust
    "#accept-recommended-btn-handler",              # OneTrust preference centre
    "#truste-consent-button",                       # TrustArc
    "#CybotCookiebotDialogBodyLevelButtonLevelOptinAllowAll",  # Cookiebot
    "#CybotCookiebotDialogBodyButtonAccept",
    "#didomi-notice-agree-button",                  # Didomi
    ".fc-cta-consent",                              # Google Funding Choices
    ".qc-cmp2-summary-buttons button[mode='primary']",  # Quantcast
    "button.sp_choice_type_11",                     # Sourcepoint "Accept"
    "#uc-btn-accept-banner",                        # Usercentrics (legacy)
    "button[data-testid='uc-accept-all-button']",   # Usercentrics
    "#cookie-accept", "#accept-cookies", "#acceptCookies",
    "button[aria-label='Accept all']", "button[aria-label='Accept All']",
    "button[aria-label='Accept cookies']",
]
CONSENT_TEXT = re.compile(
    r"^\s*(accept|accept all|accept all cookies|accept cookies|accept and close|accept & close|"
    r"allow all|allow all cookies|allow cookies|i accept|i agree|agree|agree and close|"
    r"agree & close|yes, i agree|got it|ok|okay|i understand)\s*[.!]?\s*$",
    re.I,
)
# Region / age "gate" pop-ups (e.g. "Are you a resident of the United States? Yes / No").
# We only click when the pop-up's text matches GATE_TEXT, so ordinary "Yes" buttons are left alone.
GATE_TEXT = re.compile(
    r"(resident of|are you (located|based|visiting) (in|from)|select your (country|region|location)|"
    r"regional disclaimer|country selection|which country|are you (over|at least) \d\d|"
    r"\b(18|21)\+|age verification|verify your age|of legal (drinking )?age|date of birth)", re.I)
GATE_BUTTON = re.compile(
    r"^\s*(yes|yes,? i am|yes,? i'?m (a resident|over \d\d|\d\d\+?)|i am|i'?m over \d\d|"
    r"i am (over|at least) \d\d|continue|enter|enter site|confirm|i confirm|united states|usa|us)\s*[.!]?\s*$",
    re.I)
CONSENT_FRAME_HINTS = ("consent", "cmp", "privacy", "sourcepoint", "sp_message", "trustarc",
                       "cookielaw", "onetrust", "didomi", "cookie", "gdpr", "usercentrics")
# Fallback: hide these banner containers if clicking didn't work.
HIDE_BANNERS_CSS = """
#onetrust-consent-sdk, #onetrust-banner-sdk, .onetrust-pc-dark-filter, #ot-sdk-btn-floating,
div[id^="sp_message_container"], #truste-consent-track, .truste_box_overlay, .truste_overlay,
#CybotCookiebotDialog, #CybotCookiebotDialogBodyUnderlay, .fc-consent-root, .qc-cmp2-container,
#usercentrics-root, #didomi-host, #cookie-law-info-bar, .cc-window, .cc-banner,
[id*="cookie-banner" i], [class*="cookie-banner" i], [id*="cookie-consent" i],
[class*="cookie-consent" i], [id*="consent-banner" i], [class*="consent-banner" i],
[id*="cookie-notice" i], [class*="cookie-notice" i]
{ display: none !important; visibility: hidden !important; }
html.sp-message-open, body.sp-message-open { overflow: auto !important; position: static !important; }
"""

SCROLL_JS = """
async ({step, delay, maxMs, maxScroll}) => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  document.querySelectorAll('img[loading="lazy"], iframe[loading="lazy"]').forEach(el => { el.loading = 'eager'; });
  const start = Date.now();
  let y = 0;
  while (Date.now() - start < maxMs) {
    const h = Math.max(document.documentElement.scrollHeight, document.body ? document.body.scrollHeight : 0);
    if (y + window.innerHeight >= h || y >= maxScroll) break;
    y += step;
    window.scrollTo({top: y, left: 0, behavior: 'instant'});
    await sleep(delay);
  }
  await sleep(delay * 2);
  window.scrollTo({top: 0, left: 0, behavior: 'instant'});
  await sleep(400);
}
"""

WAIT_IMAGES_JS = """
async (ms) => {
  const pending = [...document.images].filter(i => !i.complete);
  const loaded = Promise.all(pending.map(i => new Promise(r => {
    i.addEventListener('load', r, {once: true});
    i.addEventListener('error', r, {once: true});
  })));
  const fonts = document.fonts ? document.fonts.ready : Promise.resolve();
  await Promise.race([Promise.all([loaded, fonts]), new Promise(r => setTimeout(r, ms))]);
}
"""

HEIGHT_JS = ("Math.max(document.documentElement.scrollHeight, "
             "document.body ? document.body.scrollHeight : 0)")

log = logging.getLogger("screenshots")


# --------------------------------------------------------------------------
# Spreadsheet reading
# --------------------------------------------------------------------------

@dataclass
class Row:
    number: int          # row number as shown in Excel / the CSV line number
    url: str             # cleaned URL ("" if the row has none)
    raw_url: str
    index: int = 0       # position below the header: first data row = 1 (used in file names)


@dataclass
class Sheet:
    path: Path
    kind: str                         # "xlsx" or "csv"
    sheet_name: str | None
    header_row: int                   # spreadsheet row number of the header
    headers: list[str]
    url_col: int                      # 0-based column index
    rows: list[Row]
    table: list[list[str]] = field(default_factory=list)  # header + data, as text (for CSV manifest)
    table_row_numbers: list[int] = field(default_factory=list)
    csv_dialect: object = None
    csv_encoding: str = "utf-8"
    synthetic_header: bool = False    # the file had no header row; we made one up ("URL", "Column 2", ...)


def _text(v) -> str:
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    if isinstance(v, datetime):
        return v.isoformat(sep=" ")
    return str(v).strip()


def looks_like_url(s: str) -> bool:
    s = s.strip().lower()
    return s.startswith(("http://", "https://", "www."))


def clean_url(s: str) -> str:
    s = (s or "").strip().strip("<>\"'")
    if not s:
        return ""
    if s.lower().startswith(("http://", "https://")):
        return s
    if s.lower().startswith("www.") or re.match(r"^[a-z0-9-]+(\.[a-z0-9-]+)+(/|$)", s, re.I):
        return "https://" + s
    return s


def find_url_column(headers: list[str], data: list[list[str]], forced: str | None) -> int | None:
    norm = [re.sub(r"\s+", " ", h.strip().lower()) for h in headers]
    if forced:
        f = forced.strip().lower()
        if f in norm:
            return norm.index(f)
        if f.isdigit() and 1 <= int(f) <= len(headers):
            return int(f) - 1
        if re.fullmatch(r"[a-z]{1,3}", f):  # Excel column letter, e.g. "C"
            n = 0
            for ch in f:
                n = n * 26 + (ord(ch) - 96)
            return n - 1
        raise SystemExit(f'Could not find a column called "{forced}". Columns are: {", ".join(headers)}')

    def url_share(col: int) -> float:
        vals = [r[col] for r in data if col < len(r) and r[col].strip()]
        if not vals:
            return 0.0
        return sum(looks_like_url(v) for v in vals) / len(vals)

    for i, h in enumerate(norm):
        if h in URL_HEADER_EXACT and url_share(i) > 0:
            return i
    for i, h in enumerate(norm):
        if any(w in h for w in URL_HEADER_WORDS) and not any(x in h for x in URL_HEADER_EXCLUDE):
            if url_share(i) >= 0.3:
                return i
    for i in range(len(headers)):
        if url_share(i) >= 0.5:
            return i
    return None


def _pick_header(rows: list[list[str]]) -> int:
    """Index (into rows) of the header row: a row that names a URL column, else the first non-empty row."""
    for i, r in enumerate(rows[:15]):
        cells = [c.strip().lower() for c in r]
        if any(c in URL_HEADER_EXACT for c in cells):
            return i
    for i, r in enumerate(rows):
        if any(c.strip() for c in r):
            return i
    return 0


def _split_header(grid: list[list[str]], h_idx: int, forced_col: str | None):
    """Return (headers, data, url_col, synthetic). If the 'header' row is really data (it holds
    web addresses), the file has no header: make one up and keep that row as data."""
    first = grid[h_idx]
    if any(looks_like_url(c) for c in first):
        data = grid[h_idx:]
        width = max((len(r) for r in data), default=1)
        while width > 1 and not any(len(r) >= width and r[width - 1].strip() for r in data):
            width -= 1
        headers = [f"Column {i + 1}" for i in range(width)]
        col = find_url_column(headers, data, forced_col)
        if col is not None:
            headers[col] = "URL"
        return headers, data, col, True
    headers = list(first)
    while headers and not headers[-1]:
        headers = headers[:-1]
    data = grid[h_idx + 1:]
    return headers, data, find_url_column(headers, data, forced_col), False


def read_sheet(path: Path, forced_col: str | None = None) -> Sheet:
    ext = path.suffix.lower()
    if ext in (".xlsx", ".xlsm"):
        return _read_xlsx(path, forced_col)
    if ext in (".csv", ".txt", ".tsv"):
        return _read_csv(path, forced_col)
    raise SystemExit(f"Sorry, I can only read .xlsx, .csv or .txt files (got {path.name}).")


def _read_xlsx(path: Path, forced_col: str | None) -> Sheet:
    import openpyxl
    wb_vals = openpyxl.load_workbook(path, data_only=True)
    wb_links = openpyxl.load_workbook(path, data_only=False)
    order = [wb_vals.active.title] + [n for n in wb_vals.sheetnames if n != wb_vals.active.title]
    last_headers: list[str] = []
    for name in order:
        ws, ws_l = wb_vals[name], wb_links[name]
        grid = [[_text(c) for c in row] for row in ws.iter_rows(values_only=True)]
        if not grid:
            continue
        h_idx = _pick_header(grid)
        headers, data, col, synthetic = _split_header(grid, h_idx, forced_col)
        last_headers = headers
        if col is None:
            continue
        # With a made-up header, the manifest gets a header row inserted above the data,
        # so every data row moves down by one; row numbers below are manifest row numbers.
        header_row = h_idx + 1
        first_data_sheet_row = h_idx + 1 if synthetic else h_idx + 2
        rows: list[Row] = []
        for offset, values in enumerate(data):
            number = header_row + 1 + offset
            if not any(v.strip() for v in values):
                continue
            raw = values[col] if col < len(values) else ""
            if not looks_like_url(raw):
                # The cell might show text but carry a hyperlink (or a HYPERLINK formula).
                cell = ws_l.cell(row=first_data_sheet_row + offset, column=col + 1)
                if cell.hyperlink is not None and cell.hyperlink.target:
                    raw = cell.hyperlink.target
                elif isinstance(cell.value, str) and cell.value.upper().startswith("=HYPERLINK("):
                    m = re.search(r'HYPERLINK\(\s*"([^"]+)"', cell.value, re.I)
                    if m:
                        raw = m.group(1)
            rows.append(Row(number=number, url=clean_url(raw), raw_url=raw, index=number - header_row))
        table = [headers] + data
        nums = [header_row] + [header_row + 1 + i for i in range(len(data))]
        return Sheet(path, "xlsx", name, header_row, headers, col, rows, table, nums,
                     synthetic_header=synthetic)
    raise SystemExit(
        "I couldn't find a column of web addresses in this spreadsheet.\n"
        f"Columns I saw: {', '.join(h for h in last_headers if h) or '(none)'}\n"
        'Tip: name the column "URL", or make sure the addresses start with http.'
    )


def _read_csv(path: Path, forced_col: str | None) -> Sheet:
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    sample = text[:20000]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    grid = [[c.strip() for c in r] for r in csv.reader(io.StringIO(text), dialect)]
    if not grid:
        raise SystemExit("That CSV file is empty.")
    h_idx = _pick_header(grid)
    headers, data, col, synthetic = _split_header(grid, h_idx, forced_col)
    if col is None:
        raise SystemExit(
            "I couldn't find a column of web addresses in this file.\n"
            f"Columns I saw: {', '.join(headers)}\n"
            'Tip: name the column "URL", or make sure the addresses start with http.'
        )
    header_row = h_idx + 1
    rows = []
    for offset, values in enumerate(data):
        if not any(v.strip() for v in values):
            continue
        r = values[col] if col < len(values) else ""
        rows.append(Row(number=header_row + 1 + offset, url=clean_url(r), raw_url=r, index=offset + 1))
    nums = [header_row] + [header_row + 1 + i for i in range(len(data))]
    return Sheet(path, "csv", None, header_row, headers, col, rows, [headers] + data, nums,
                 csv_dialect=dialect, csv_encoding="utf-8-sig", synthetic_header=synthetic)


# --------------------------------------------------------------------------
# Names and folders
# --------------------------------------------------------------------------

def slugify(s: str, maxlen: int) -> str:
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode("ascii").lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    if len(s) > maxlen:
        cut = s[:maxlen]
        if "-" in cut[maxlen // 2:]:
            cut = cut[: cut.rfind("-")]
        s = cut.strip("-")
    return s


def safe_folder(name: str) -> str:
    name = name.strip(" .") or "_"
    if name.split(".")[0].lower() in WINDOWS_RESERVED:
        name = "_" + name
    return name


def domain_folder(url: str) -> str:
    parts = urlsplit(url)
    host = (parts.hostname or "unknown-site").lower()
    if host.startswith("www."):
        host = host[4:]
    if parts.port:
        host += f"_{parts.port}"
    host = re.sub(r"[^a-z0-9.\-_]", "-", host)
    return safe_folder(host)


def _segments(url: str) -> list[str]:
    path = unquote(urlsplit(url).path or "/")
    segs = [s for s in path.split("/") if s]
    if len(segs) == 1 and re.fullmatch(r"(index|default|home)\.[a-z0-9]{2,5}", segs[0], re.I):
        segs = []
    return segs


def section_folder(url: str) -> str:
    segs = _segments(url)
    if not segs:
        return "_home"
    return safe_folder(slugify(segs[0], 50) or "_other")


def path_slug(url: str, maxlen: int = 80) -> str:
    segs = _segments(url)
    slug = slugify("-".join(segs), maxlen) if segs else "home"
    slug = slug or "page"
    query = urlsplit(url).query
    if query:
        slug += "-q" + hashlib.sha1(query.encode("utf-8")).hexdigest()[:6]
    return slug


ILLEGAL_FILENAME_CHARS = re.compile(r'[\\/:*?"<>|\x00-\x1f\s]')


def url_filename(url: str, suffix: str = "") -> str:
    """The page's URL as a file name: characters Mac/Windows forbid (/ : ? * " < > | \\) become "_".
    e.g. https://www.omnipod.com/what-is-omnipod -> https___www.omnipod.com_what-is-omnipod.png"""
    name = ILLEGAL_FILENAME_CHARS.sub("_", url.strip()).rstrip(" .")
    room = 180 - len(suffix) - len(".png")
    if len(name) > room:  # very long URLs: keep the start, add a short fingerprint so names stay unique
        name = name[: room - 9] + "_" + hashlib.sha1(url.encode("utf-8")).hexdigest()[:8]
    return f"{name}{suffix}.png"


TITLE_ILLEGAL_CHARS = re.compile(r'[\\/:*?"<>|\x00-\x1f]')


def title_filename(title: str, suffix: str = "") -> str:
    """The page title as a file name: characters Mac/Windows forbid (/ : ? * " < > | \\) become "_".
    e.g. "Omnipod | Insulin Pump Therapy, Simplified" -> "Omnipod _ Insulin Pump Therapy, Simplified.png"
    """
    name = TITLE_ILLEGAL_CHARS.sub("_", title or "")
    name = re.sub(r"\s+", " ", name).strip().rstrip(" .").lstrip(" .")
    name = name or "untitled"
    room = 180 - len(suffix) - len(".png")
    if len(name) > room:
        name = name[:room].rstrip(" ._")
    return f"{name}{suffix}.png"


def screenshot_name(row: int, url: str, title: str) -> str:
    title_slug = slugify(title, 60) or "untitled"
    pslug = path_slug(url)
    name = f"{row:04d}__{pslug}__{title_slug}.png"
    if len(name) > 180:  # trim the path part first, then the title
        room = 180 - len(f"{row:04d}____{title_slug}.png")
        pslug = path_slug(url, maxlen=max(10, room - 8))
        name = f"{row:04d}__{pslug}__{title_slug}.png"
    if len(name) > 180:
        name = name[:176].rstrip("-_") + ".png"
    return name


def run_folder_name(run_slug: str, when: datetime) -> str:
    return f"{when:%Y-%m-%d_%H%M}_{run_slug}"


def find_previous_runs(out_root: Path, run_slug: str) -> list[Path]:
    if not out_root.exists():
        return []
    pat = re.compile(r"^\d{4}-\d{2}-\d{2}_\d{4}_" + re.escape(run_slug) + r"$")
    runs = [p for p in out_root.iterdir() if p.is_dir() and pat.match(p.name)]
    return sorted(runs, key=lambda p: p.name, reverse=True)


# --------------------------------------------------------------------------
# Capturing
# --------------------------------------------------------------------------

class CaptureError(Exception):
    pass


def friendly_error(e: BaseException) -> str:
    msg = str(e).strip().splitlines()[0] if str(e).strip() else e.__class__.__name__
    table = [
        ("ERR_NAME_NOT_RESOLVED", "Website address not found (check the spelling)"),
        ("ERR_TUNNEL_CONNECTION_FAILED", "Connection blocked by the network (this site isn't allowed from here)"),
        ("ERR_CONNECTION_REFUSED", "The website refused the connection"),
        ("ERR_CONNECTION_RESET", "The connection was cut off by the website"),
        ("ERR_CONNECTION_TIMED_OUT", "The website didn't respond"),
        ("ERR_INTERNET_DISCONNECTED", "No internet connection"),
        ("ERR_CERT", "The website's security certificate is invalid"),
        ("ERR_TOO_MANY_REDIRECTS", "The page redirects in a loop"),
        ("ERR_ABORTED", "The page stopped loading (it may be a file download rather than a web page)"),
        ("Timeout", "The page took too long to load"),
        ("Target page, context or browser has been closed", "The browser tab crashed"),
        ("Cannot navigate to invalid URL", "This isn't a valid web address"),
        ("invalid URL", "This isn't a valid web address"),
    ]
    for key, nice in table:
        if key.lower() in msg.lower():
            return f"{nice} [{msg[:160]}]"
    return msg[:300]


def is_blank(png: bytes) -> bool:
    from PIL import Image
    with Image.open(io.BytesIO(png)) as im:
        w, h = im.size
        small = im.convert("L").resize((min(w, 200), max(1, min(h, 2000) * min(w, 200) // max(w, 1))))
        lo, hi = small.getextrema()
        return hi - lo < 4


def save_png(png: bytes, dest: Path, meta: dict[str, str]) -> None:
    from PIL import Image
    from PIL.PngImagePlugin import PngInfo
    info = PngInfo()
    for k, v in meta.items():
        if v:
            info.add_itxt(k, str(v))
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".tmp.png")
    with Image.open(io.BytesIO(png)) as im:
        im.save(tmp, format="PNG", pnginfo=info, compress_level=6)
    os.replace(tmp, dest)


@dataclass
class Config:
    input: Path
    run_name: str
    mobile: bool = False
    workers: int = 3
    retries: int = 2
    nav_timeout: float = 45.0
    idle_timeout: float = 10.0
    max_height: int = 30000
    name_style: str = "title"         # "title" (page title), "url" (page URL) or "descriptive"
    duplicate_urls: frozenset = frozenset()
    claimed: dict = field(default_factory=dict)   # (folder, lower-case name) -> row, to avoid clashes
    limit: int | None = None
    rows: str | None = None
    out_root: Path = DEFAULT_OUT
    run_dir: Path | None = None
    resume: bool = False
    url_column: str | None = None
    headed: bool = False
    open_when_done: bool = False


class Browser:
    """Launches Chrome (or Chromium as a fallback) and relaunches it if it crashes."""

    def __init__(self, pw, headed: bool):
        self.pw = pw
        self.headed = headed
        self.browser = None
        self.engine = ""
        self.user_agent = None
        self.lock = asyncio.Lock()

    async def get(self):
        async with self.lock:
            if self.browser is None or not self.browser.is_connected():
                await self._launch()
            return self.browser

    async def _launch(self):
        args = ["--disable-blink-features=AutomationControlled", "--hide-scrollbars"]
        errors = []
        for channel, label in (("chrome", "Google Chrome"), (None, "Chromium (built-in)")):
            try:
                kw = {"headless": not self.headed, "args": args}
                if channel:
                    kw["channel"] = channel
                self.browser = await self.pw.chromium.launch(**kw)
                self.engine = label
                break
            except Exception as e:  # noqa: BLE001
                errors.append(f"{label}: {str(e).splitlines()[0]}")
        else:
            # Neither Chrome nor the built-in browser is available: download the built-in one once.
            print("\nGoogle Chrome wasn't found, so I'm downloading a built-in browser (one time only)...")
            subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"], check=False)
            self.browser = await self.pw.chromium.launch(headless=not self.headed, args=args)
            self.engine = "Chromium (built-in)"
        if self.user_agent is None:
            page = await self.browser.new_page()
            ua = await page.evaluate("navigator.userAgent")
            await page.close()
            self.user_agent = ua.replace("HeadlessChrome", "Chrome")
        log.info("Browser: %s (%s)", self.engine, self.browser.version)


def context_options(user_agent: str, mobile: bool) -> dict:
    if mobile:
        return dict(
            viewport={"width": MOBILE_WIDTH, "height": MOBILE_HEIGHT},
            device_scale_factor=1, is_mobile=True, has_touch=True,
            user_agent=("Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 "
                        "(KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1"),
            locale="en-US", reduced_motion="reduce", ignore_https_errors=True,
        )
    return dict(
        viewport={"width": DESKTOP_WIDTH, "height": DESKTOP_HEIGHT},
        device_scale_factor=1, user_agent=user_agent,
        locale="en-US", reduced_motion="reduce", ignore_https_errors=True,
    )


async def dismiss_consent(page) -> str:
    frames = [page.main_frame] + [
        f for f in page.frames
        if f != page.main_frame and any(h in (f.url or "").lower() for h in CONSENT_FRAME_HINTS)
    ]
    for frame in frames:
        for sel in CONSENT_BUTTONS:
            try:
                loc = frame.locator(sel).first
                if await loc.count() and await loc.is_visible():
                    await loc.click(timeout=2500)
                    await page.wait_for_timeout(700)
                    return f"clicked {sel}"
            except Exception:  # noqa: BLE001
                continue
    for frame in frames:
        try:
            loc = frame.get_by_role("button", name=CONSENT_TEXT).first
            if await loc.count() and await loc.is_visible():
                label = (await loc.inner_text(timeout=1000)).strip()
                await loc.click(timeout=2500)
                await page.wait_for_timeout(700)
                return f'clicked "{label}"'
        except Exception:  # noqa: BLE001
            continue
    return ""


GATE_JS = """
({textRe, btnRe}) => {
  const tr = new RegExp(textRe, 'i'), br = new RegExp(btnRe, 'i');
  const cands = document.querySelectorAll('button, a, input[type=button], input[type=submit], [role=button]');
  for (const b of cands) {
    const label = (b.innerText || b.value || '').trim();
    if (!label || label.length > 40 || !br.test(label)) continue;
    const r = b.getBoundingClientRect();
    const st = getComputedStyle(b);
    if (r.width === 0 || r.height === 0 || st.visibility === 'hidden' || st.display === 'none') continue;
    let el = b.parentElement;
    for (let k = 0; k < 8 && el && el !== document.body; k++, el = el.parentElement) {
      const t = el.innerText || '';
      if (t.length > 3000) break;
      if (tr.test(t)) { b.setAttribute('data-shot-gate', '1'); return label; }
    }
  }
  return '';
}
"""


async def dismiss_gates(page) -> str:
    """Answer region/age pop-ups ("Are you a US resident?") with Yes.

    Looks for visible Yes/Continue-style buttons whose surrounding box (a few levels up)
    asks about country, region or age, so unrelated "Yes" buttons are never clicked."""
    try:
        label = await page.evaluate(GATE_JS, {"textRe": GATE_TEXT.pattern, "btnRe": GATE_BUTTON.pattern})
        if label:
            await page.locator("[data-shot-gate]").first.click(timeout=2500)
            await page.wait_for_timeout(800)
            return f'answered pop-up with "{label}"'
    except Exception:  # noqa: BLE001
        pass
    return ""


async def capture_page(browser: Browser, url: str, mobile: bool, cfg: Config) -> dict:
    """Open one URL and return the screenshot plus details. Raises on failure."""
    b = await browser.get()
    ctx = await b.new_context(**context_options(browser.user_agent, mobile))
    await ctx.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined});")
    notes: list[str] = []
    try:
        page = await ctx.new_page()
        width = MOBILE_WIDTH if mobile else DESKTOP_WIDTH
        response = await page.goto(url, wait_until="domcontentloaded", timeout=cfg.nav_timeout * 1000)
        status = response.status if response else None
        try:
            await page.wait_for_load_state("load", timeout=cfg.nav_timeout * 1000)
        except Exception:  # noqa: BLE001
            notes.append("page never finished loading; captured what was there")
        try:
            await page.wait_for_load_state("networkidle", timeout=cfg.idle_timeout * 1000)
        except Exception:  # noqa: BLE001
            pass  # busy pages (ads, trackers) never go fully idle; that's fine

        await page.add_style_tag(content=DISABLE_MOTION_CSS)
        consent = await dismiss_consent(page)
        gate = await dismiss_gates(page)

        await page.evaluate(SCROLL_JS, {"step": int((MOBILE_HEIGHT if mobile else DESKTOP_HEIGHT) * 0.75),
                                        "delay": 180, "maxMs": 30000, "maxScroll": cfg.max_height})
        try:
            await page.wait_for_load_state("networkidle", timeout=4000)
        except Exception:  # noqa: BLE001
            pass
        await page.evaluate(WAIT_IMAGES_JS, 6000)

        if not consent:
            consent = await dismiss_consent(page)  # some banners appear late
        if not gate:
            gate = await dismiss_gates(page)
        consent = "; ".join(x for x in (consent, gate) if x)
        await page.add_style_tag(content=HIDE_BANNERS_CSS)
        await page.add_style_tag(content=DISABLE_MOTION_CSS)  # re-apply in case the page replaced styles
        await page.wait_for_timeout(500)

        title = (await page.title() or "").strip()
        final_url = page.url
        height = int(await page.evaluate(HEIGHT_JS) or 0)

        png = None
        if height <= cfg.max_height:
            try:
                png = await page.screenshot(full_page=True, animations="disabled", timeout=90000)
                if is_blank(png):
                    notes.append("full-page capture came out blank")
                    png = None
            except Exception as e:  # noqa: BLE001
                notes.append(f"full-page capture failed ({friendly_error(e)[:80]})")
            fallback_h = min(height, 16000)
        else:
            notes.append(f"page is {height:,}px tall, over the {cfg.max_height:,}px limit")
            fallback_h = cfg.max_height
        if png is None:
            png = await page.screenshot(full_page=True, animations="disabled", timeout=90000,
                                        clip={"x": 0, "y": 0, "width": width, "height": max(fallback_h, 1)})
            notes.append(f"saved the top {fallback_h:,}px only")
            if is_blank(png):
                raise CaptureError("Screenshot came out blank (" + "; ".join(notes) + ")")
        return dict(png=png, title=title, final_url=final_url, status=status, height=height,
                    notes=notes, consent=consent)
    finally:
        await ctx.close()


def captured_at() -> str:
    return datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")


def file_name_for(row: Row, title: str, cfg: "Config", folder: Path) -> str:
    if cfg.name_style == "descriptive":
        return screenshot_name(row.index, row.url, title)
    if cfg.name_style == "url":
        # Same URL in several rows: add the row number so the files don't overwrite each other.
        suffix = f"__row{row.index:04d}" if row.url in cfg.duplicate_urls else ""
        return url_filename(row.url, suffix)
    # Page title. Two pages can share a title (e.g. "Page Not Found"), so if the name is already
    # taken in this folder by another row, add this row's number. Names compare without case,
    # as Mac and Windows do.
    name = title_filename(title)
    key = (folder.as_posix(), name.lower())
    if cfg.claimed.get(key, row.number) != row.number:
        name = title_filename(title, f" (row {row.index})")
        key = (folder.as_posix(), name.lower())
    cfg.claimed[key] = row.number
    return name


def drive_title_for(row: Row, title: str, cfg: "Config") -> str:
    """The name the screenshot gets in Google Drive (no character limits there)."""
    if cfg.name_style == "title" and title.strip():
        return re.sub(r"\s+", " ", title).strip()
    return (row.raw_url or row.url).strip()


async def capture_row(browser: Browser, row: Row, cfg: Config, run_dir: Path, old: dict | None) -> dict:
    rec = {"row": row.number, "index": row.index, "url": row.url,
           "sheet_url": (row.raw_url or row.url).strip(), "result": "", "file": "", "mobile_file": "",
           "title": "", "final_url": "", "status": "", "height": "", "captured_at": "", "error": ""}
    if not row.url:
        rec.update(result="Skipped", error="No URL in this row")
        return rec
    if not row.url.lower().startswith(("http://", "https://")):
        rec.update(result="Error", error=f'"{row.raw_url}" doesn\'t look like a web address')
        return rec

    folder = Path(domain_folder(row.url)) / section_folder(row.url)
    errors: list[str] = []

    # ---- desktop ----
    got = None
    for attempt in range(cfg.retries + 1):
        try:
            got = await capture_page(browser, row.url, False, cfg)
            if got["status"] and (got["status"] >= 500 or got["status"] == 429) and attempt < cfg.retries:
                log.warning("Row %s: HTTP %s, retrying", row.index, got["status"])
                await asyncio.sleep(3 * (attempt + 1))
                continue
            break
        except Exception as e:  # noqa: BLE001
            err = friendly_error(e)
            log.warning("Row %s attempt %d/%d failed: %s", row.index, attempt + 1, cfg.retries + 1, err)
            got = None
            if attempt < cfg.retries:
                await asyncio.sleep(3 * (attempt + 1))
            else:
                errors.append(err)

    if old:  # resumed row: remove the previous attempt's files so names don't pile up
        for key in ("file", "mobile_file"):
            if old.get(key):
                (run_dir / old[key]).unlink(missing_ok=True)

    when = captured_at()
    desktop_name = ""
    if got:
        name = desktop_name = file_name_for(row, got["title"], cfg, folder)
        rec["drive_title"] = drive_title_for(row, got["title"], cfg)
        rel = folder / name
        save_png(got["png"], run_dir / rel, {
            "Original URL": row.url, "Final URL": got["final_url"], "Title": got["title"],
            "Captured At": when, "Row Number": str(row.index), "Excel Row": str(row.number),
            "HTTP Status": str(got["status"] or ""), "Software": "Screenshot Tool",
        })
        rec.update(file=rel.as_posix(), title=got["title"], final_url=got["final_url"],
                   status=got["status"] or "", height=got["height"], captured_at=when)
        if got["status"] and got["status"] >= 400:
            errors.append(f"The site answered with HTTP {got['status']} (screenshot saved anyway; "
                          "the site may have blocked automated browsers or the page may not exist)")
        if got["notes"]:
            errors.append("Note: " + "; ".join(got["notes"]))
        if got["consent"]:
            log.info("Row %s: pop-ups: %s", row.index, got["consent"])
    else:
        rec["captured_at"] = when

    # ---- mobile ----
    if cfg.mobile:
        mob = None
        for attempt in range(cfg.retries + 1):
            try:
                mob = await capture_page(browser, row.url, True, cfg)
                break
            except Exception as e:  # noqa: BLE001
                log.warning("Row %s mobile attempt %d failed: %s", row.index, attempt + 1, friendly_error(e))
                if attempt < cfg.retries:
                    await asyncio.sleep(3 * (attempt + 1))
                else:
                    errors.append("Mobile: " + friendly_error(e))
        if mob:
            name = desktop_name or file_name_for(row, mob["title"], cfg, folder)
            rec.setdefault("drive_title", drive_title_for(row, mob["title"], cfg))
            rel = Path("_mobile") / folder / name
            save_png(mob["png"], run_dir / rel, {
                "Original URL": row.url, "Final URL": mob["final_url"], "Title": mob["title"],
                "Captured At": captured_at(), "Row Number": str(row.index), "Excel Row": str(row.number),
                "Viewport": f"{MOBILE_WIDTH}px mobile", "Software": "Screenshot Tool",
            })
            rec["mobile_file"] = rel.as_posix()
            if not got:
                rec.update(title=mob["title"], final_url=mob["final_url"], status=mob["status"] or "")
            if mob["notes"]:
                errors.append("Mobile note: " + "; ".join(mob["notes"]))

    hard_fail = (not got) or (got["status"] and got["status"] >= 400) or (cfg.mobile and not rec["mobile_file"])
    rec["result"] = "Error" if hard_fail else "OK"
    rec["error"] = " | ".join(errors)
    return rec


# --------------------------------------------------------------------------
# Manifest
# --------------------------------------------------------------------------

def manifest_columns(mobile: bool) -> list[str]:
    cols = list(ADDED_COLUMNS)
    if mobile:
        cols.insert(1, "Mobile Screenshot")
    return cols


def record_values(rec: dict, mobile: bool) -> list:
    vals = [rec.get("file", ""), rec.get("title", ""), rec.get("final_url", ""), rec.get("status", ""),
            rec.get("height", ""), rec.get("captured_at", ""), rec.get("result", ""), rec.get("error", "")]
    if mobile:
        vals.insert(1, rec.get("mobile_file", ""))
    return vals


def write_manifests(sheet: Sheet, records: dict[int, dict], run_dir: Path, mobile: bool) -> list[Path]:
    import openpyxl
    from openpyxl.styles import Font
    from openpyxl.utils import get_column_letter
    from copy import copy

    cols = manifest_columns(mobile)
    link_cols = {0, 1} if mobile else {0}
    written = []

    # --- manifest.xlsx: a copy of the original workbook with columns added ---
    if sheet.kind == "xlsx":
        wb = openpyxl.load_workbook(sheet.path)
        ws = wb[sheet.sheet_name]
        if sheet.synthetic_header:
            ws.insert_rows(sheet.header_row)
            for c_i, h in enumerate(sheet.headers):
                ws.cell(row=sheet.header_row, column=c_i + 1, value=h).font = Font(bold=True)
        start = ws.max_column + 1
        hdr_src = ws.cell(row=sheet.header_row, column=max(1, len(sheet.headers)))
    else:
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Manifest"
        for r_i, (num, values) in enumerate(zip(sheet.table_row_numbers, sheet.table)):
            for c_i, v in enumerate(values):
                ws.cell(row=num, column=c_i + 1, value=v)
        for c_i in range(len(sheet.headers)):
            ws.cell(row=sheet.header_row, column=c_i + 1).font = Font(bold=True)
        start = len(sheet.headers) + 1
        hdr_src = ws.cell(row=sheet.header_row, column=1)

    for j, name in enumerate(cols):
        c = ws.cell(row=sheet.header_row, column=start + j, value=name)
        if hdr_src.has_style:
            c.font, c.fill, c.border, c.alignment = (copy(hdr_src.font), copy(hdr_src.fill),
                                                     copy(hdr_src.border), copy(hdr_src.alignment))
        else:
            c.font = Font(bold=True)
    widths = {"Screenshot": 60, "Mobile Screenshot": 60, "Page Title": 45, "Final URL": 45,
              "HTTP Status": 12, "Page Height (px)": 16, "Captured At": 24, "Result": 10,
              "Error Message": 60}
    for j, name in enumerate(cols):
        ws.column_dimensions[get_column_letter(start + j)].width = widths.get(name, 20)

    for num, rec in records.items():
        for j, v in enumerate(record_values(rec, mobile)):
            c = ws.cell(row=num, column=start + j, value=v if v != "" else None)
            if j in link_cols and v:
                # Relative link (works when manifest.xlsx sits in the run folder). Spaces and other
                # special characters are %-encoded so Excel opens the right file.
                c.hyperlink = quote(v, safe="/")
                c.style = "Hyperlink"
            if cols[j] == "Result" and v:
                c.font = Font(bold=True, color="1E7B34" if v == "OK" else ("9C6500" if v == "Skipped" else "C00000"))
    xlsx_path = run_dir / "manifest.xlsx"
    try:
        wb.save(xlsx_path)
    except PermissionError:
        xlsx_path = run_dir / f"manifest ({datetime.now():%H%M%S}).xlsx"
        wb.save(xlsx_path)
        print(f"manifest.xlsx was open in another program, so I saved {xlsx_path.name} instead.")
    written.append(xlsx_path)

    # --- manifest.csv ---
    csv_path = run_dir / "manifest.csv"
    width = len(sheet.headers)
    try:
        with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            for num, values in zip(sheet.table_row_numbers, sheet.table):
                values = (list(values) + [""] * width)[:width]
                if num == sheet.header_row:
                    w.writerow(values + cols)
                elif num in records:
                    w.writerow(values + record_values(records[num], mobile))
                elif any(v.strip() for v in values):
                    w.writerow(values + [""] * len(cols))
        written.append(csv_path)
    except PermissionError:
        print("manifest.csv was open in another program, so I couldn't update it.")
    return written


# --------------------------------------------------------------------------
# Running
# --------------------------------------------------------------------------

def parse_row_filter(spec: str | None):
    if not spec:
        return None
    wanted = set()
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-", 1)
            wanted.update(range(int(a), int(b) + 1))
        elif part:
            wanted.add(int(part))
    return wanted


def setup_logging(run_dir: Path) -> None:
    log.setLevel(logging.INFO)
    log.handlers.clear()
    fh = logging.FileHandler(run_dir / "run.log", encoding="utf-8")
    fh.setFormatter(logging.Formatter("%(asctime)s  %(levelname)-7s %(message)s", "%Y-%m-%d %H:%M:%S"))
    log.addHandler(fh)


def load_progress(run_dir: Path) -> dict[int, dict]:
    done: dict[int, dict] = {}
    p = run_dir / ".progress.jsonl"
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            try:
                rec = json.loads(line)
                done[int(rec["row"])] = rec
            except (ValueError, KeyError):
                continue
    return done


def already_done(rec: dict | None, row: Row, run_dir: Path, mobile: bool) -> bool:
    if not rec or rec.get("result") != "OK" or rec.get("url") != row.url:
        return False
    if not rec.get("file") or not (run_dir / rec["file"]).exists():
        return False
    if mobile and (not rec.get("mobile_file") or not (run_dir / rec["mobile_file"]).exists()):
        return False
    return True


async def run(cfg: Config) -> tuple[Path, dict]:
    from playwright.async_api import async_playwright
    from tqdm import tqdm

    sheet = read_sheet(cfg.input, cfg.url_column)
    run_slug = slugify(cfg.run_name, 40) or slugify(cfg.input.stem, 40) or "run"

    if cfg.run_dir:
        run_dir = cfg.run_dir
    elif cfg.resume and (prev := find_previous_runs(cfg.out_root, run_slug)):
        run_dir = prev[0]
    else:
        run_dir = cfg.out_root / run_folder_name(run_slug, datetime.now())
    run_dir.mkdir(parents=True, exist_ok=True)
    setup_logging(run_dir)

    progress = load_progress(run_dir)
    wanted = parse_row_filter(cfg.rows)
    rows = [r for r in sheet.rows if wanted is None or r.index in wanted]
    if cfg.limit:
        rows = rows[: cfg.limit]
    seen: dict[str, int] = {}
    for r in sheet.rows:
        if r.url:
            seen[r.url] = seen.get(r.url, 0) + 1
    cfg.duplicate_urls = frozenset(u for u, n in seen.items() if n > 1)
    # File names already used by finished rows (when continuing a run).
    for r in rows:
        rec = progress.get(r.number)
        if rec and already_done(rec, r, run_dir, cfg.mobile) and rec.get("file"):
            parent, _, fname = rec["file"].rpartition("/")
            cfg.claimed[(parent, fname.lower())] = r.number
    todo = [r for r in rows if not already_done(progress.get(r.number), r, run_dir, cfg.mobile)]
    skipped = len(rows) - len(todo)

    header = sheet.headers[sheet.url_col] or f"column {sheet.url_col + 1}"
    print(f"\nSpreadsheet : {cfg.input.name}" + (f"  (sheet: {sheet.sheet_name})" if sheet.sheet_name else ""))
    print(f"URL column  : \"{header}\"")
    print(f"Rows        : {len(rows)}" + (f"  ({skipped} already done, skipping)" if skipped else ""))
    print(f"Output      : {run_dir}")
    print(f"Mobile too  : {'yes' if cfg.mobile else 'no'}    Pages at once: {cfg.workers}\n")
    log.info("Input %s | URL column %r | %d rows (%d already done) | mobile=%s workers=%d",
             cfg.input, header, len(rows), skipped, cfg.mobile, cfg.workers)

    prog_file = open(run_dir / ".progress.jsonl", "a", encoding="utf-8")
    counts = {"OK": 0, "Error": 0, "Skipped": 0, "already done": skipped}
    t0 = time.time()

    async with async_playwright() as pw:
        browser = Browser(pw, cfg.headed)
        if todo:
            await browser.get()
            print(f"Browser     : {browser.engine}\n")
        queue: asyncio.Queue[Row] = asyncio.Queue()
        for r in todo:
            queue.put_nowait(r)
        bar = tqdm(total=len(todo), unit="page", desc="Capturing", ncols=90,
                   bar_format="{desc}: {percentage:3.0f}%|{bar}| {n_fmt}/{total_fmt} [{elapsed}<{remaining}]")

        async def worker():
            while True:
                try:
                    row = queue.get_nowait()
                except asyncio.QueueEmpty:
                    return
                try:
                    rec = await capture_row(browser, row, cfg, run_dir, progress.get(row.number))
                except Exception as e:  # noqa: BLE001  (never let one row stop the run)
                    log.exception("Row %s crashed", row.index)
                    rec = {"row": row.number, "url": row.url, "result": "Error",
                           "error": friendly_error(e), "captured_at": captured_at()}
                progress[row.number] = rec
                prog_file.write(json.dumps(rec) + "\n")
                prog_file.flush()
                counts[rec["result"]] = counts.get(rec["result"], 0) + 1
                level = logging.INFO if rec["result"] == "OK" else logging.WARNING
                log.log(level, "Row %s %s  %s  %s", row.index, rec["result"], row.url or "-",
                        rec.get("error") or rec.get("file", ""))
                if rec["result"] == "Error":
                    bar.write(f"  Row {row.index}: {rec['error'][:110]}")
                bar.update(1)

        await asyncio.gather(*[worker() for _ in range(max(1, min(cfg.workers, len(todo) or 1)))])
        bar.close()
        if browser.browser:
            await browser.browser.close()
    prog_file.close()

    # Manifest covers every row in the spreadsheet, using the latest result for each.
    records = {r.number: progress[r.number] for r in sheet.rows if r.number in progress}
    write_manifests(sheet, records, run_dir, cfg.mobile)

    mins = (time.time() - t0) / 60
    summary = (f"Done in {mins:.1f} min.  OK: {counts['OK']}   Errors: {counts['Error']}   "
               f"No URL: {counts['Skipped']}   Already done: {counts['already done']}")
    print("\n" + summary)
    print(f"Results are in: {run_dir}")
    log.info(summary)
    return run_dir, counts


# --------------------------------------------------------------------------
# Pop-up window mode (used by the double-click launchers)
# --------------------------------------------------------------------------

def _mac_dialog(script: str) -> str | None:
    r = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


class Dialogs:
    """tkinter pop-ups, with macOS AppleScript and plain-text fallbacks."""

    def __init__(self):
        self.tk = None
        try:
            import tkinter as tk
            from tkinter import filedialog, messagebox, simpledialog
            root = tk.Tk()
            root.withdraw()
            root.attributes("-topmost", True)
            self.tk, self.root = tk, root
            self.filedialog, self.messagebox, self.simpledialog = filedialog, messagebox, simpledialog
        except Exception:  # noqa: BLE001
            self.tk = None

    def pick_file(self) -> str | None:
        if self.tk:
            return self.filedialog.askopenfilename(
                parent=self.root, title="Choose your spreadsheet",
                filetypes=[("Spreadsheets", "*.xlsx *.csv"), ("All files", "*.*")]) or None
        if sys.platform == "darwin":
            return _mac_dialog('POSIX path of (choose file with prompt "Choose your spreadsheet" '
                               'of type {"xlsx", "csv", "public.comma-separated-values-text", '
                               '"org.openxmlformats.spreadsheetml.sheet"})')
        return input("Drag your spreadsheet into this window and press Enter: ").strip().strip("'\"") or None

    def ask_text(self, title: str, prompt: str) -> str:
        if self.tk:
            return self.simpledialog.askstring(title, prompt, parent=self.root) or ""
        if sys.platform == "darwin":
            return _mac_dialog(f'text returned of (display dialog "{prompt}" default answer "" '
                               f'with title "{title}")') or ""
        return input(prompt + " ").strip()

    def ask_yes_no(self, title: str, prompt: str, default_yes: bool = False) -> bool:
        if self.tk:
            return bool(self.messagebox.askyesno(title, prompt, parent=self.root,
                                                 default="yes" if default_yes else "no"))
        if sys.platform == "darwin":
            d = "Yes" if default_yes else "No"
            return _mac_dialog(f'button returned of (display dialog "{prompt}" buttons {{"No", "Yes"}} '
                               f'default button "{d}" with title "{title}")') == "Yes"
        ans = input(prompt + (" [Y/n] " if default_yes else " [y/N] ")).strip().lower()
        return ans.startswith("y") if ans else default_yes

    def info(self, title: str, msg: str) -> None:
        if self.tk:
            self.messagebox.showinfo(title, msg, parent=self.root)
        elif sys.platform == "darwin":
            _mac_dialog(f'display dialog "{msg}" buttons {{"OK"}} default button "OK" with title "{title}"')
        else:
            print(msg)

    def close(self):
        if self.tk:
            self.root.destroy()


def open_folder(path: Path) -> None:
    try:
        if sys.platform == "darwin":
            subprocess.run(["open", str(path)], check=False)
        elif os.name == "nt":
            os.startfile(str(path))  # type: ignore[attr-defined]
        elif os.environ.get("DISPLAY"):
            subprocess.run(["xdg-open", str(path)], check=False)
    except Exception:  # noqa: BLE001
        pass


def gui_main(args) -> None:
    dlg = Dialogs()
    path = dlg.pick_file()
    if not path:
        print("No spreadsheet chosen. Nothing to do.")
        return
    name = dlg.ask_text("Run name", "Give this run a short name (optional).\n\n"
                        "Leave it blank to use the spreadsheet's file name.")
    mobile = dlg.ask_yes_no("Mobile screenshots?",
                            "Also take mobile-size screenshots (390px wide)?\n\n"
                            "This roughly doubles the time.", default_yes=False)
    run_slug = slugify(name, 40) or slugify(Path(path).stem, 40) or "run"
    run_dir = None
    prev = find_previous_runs(args.out, run_slug)
    if prev and dlg.ask_yes_no("Continue an earlier run?",
                               f'You already have a run called "{run_slug}" ({prev[0].name}).\n\n'
                               "Continue it? Rows that already have a good screenshot will be skipped.\n\n"
                               "Choose No to start a fresh folder.", default_yes=True):
        run_dir = prev[0]
    dlg.close()

    cfg = Config(input=Path(path), run_name=name, mobile=mobile, workers=args.workers,
                 out_root=args.out, run_dir=run_dir, max_height=args.max_height)
    try:
        out, counts = asyncio.run(run(cfg))
    except SystemExit as e:
        d = Dialogs()
        d.info("Screenshot Tool", str(e))
        d.close()
        return
    open_folder(out)
    d = Dialogs()
    d.info("Screenshot Tool - finished",
           f"All done!\n\nScreenshots OK: {counts['OK']}\nErrors: {counts['Error']}\n"
           f"Rows without a URL: {counts['Skipped']}\nAlready done earlier: {counts['already done']}\n\n"
           "The folder with your screenshots and manifest is now open.")
    d.close()


# --------------------------------------------------------------------------

def main(argv=None) -> None:
    p = argparse.ArgumentParser(description="Full-page screenshots of every URL in a spreadsheet.")
    p.add_argument("input", nargs="?", help="the .xlsx or .csv file")
    p.add_argument("--gui", action="store_true", help="use pop-up windows (default when no file is given)")
    p.add_argument("--name", default="", help="short run name used in the output folder name")
    p.add_argument("--mobile", action="store_true", help="also capture at 390px wide into _mobile/")
    p.add_argument("--workers", type=int, default=3, help="pages captured at the same time (default 3)")
    p.add_argument("--retries", type=int, default=2, help="extra attempts for a failing page (default 2)")
    p.add_argument("--limit", type=int, help="only the first N rows (handy for a test)")
    p.add_argument("--rows", help='only these rows, counted like the file numbers (first link = 1), e.g. "1-10,15"')
    p.add_argument("--out", type=Path, default=DEFAULT_OUT, help="where run folders go")
    p.add_argument("--run-dir", type=Path, help="write into (and resume) this exact run folder")
    p.add_argument("--resume", action="store_true", help="continue the latest run with the same name")
    p.add_argument("--url-column", help="column name or letter holding the URLs (normally auto-detected)")
    p.add_argument("--timeout", type=float, default=45, help="seconds to wait for a page to load")
    p.add_argument("--idle-timeout", type=float, default=10, help="seconds to wait for network quiet")
    p.add_argument("--max-height", type=int, default=30000, help="tallest page (px) to capture in full")
    p.add_argument("--names", choices=["title", "url", "descriptive"], default="title",
                   help='file names: "title" = the page title (default); "url" = the page URL; '
                        '"descriptive" = row__path__title')
    p.add_argument("--headed", action="store_true", help="show the browser window while capturing")
    p.add_argument("--open", action="store_true", help="open the output folder when finished")
    p.add_argument("--list-sites", action="store_true", help="just print the websites in the list and stop")
    args = p.parse_args(argv)

    if args.list_sites and args.input:
        sheet = read_sheet(Path(args.input).expanduser(), args.url_column)
        hosts = sorted({(urlsplit(r.url).hostname or "") for r in sheet.rows if r.url} - {""})
        print("\n".join(hosts))
        return

    if args.gui or not args.input:
        gui_main(args)
        return

    cfg = Config(
        input=Path(args.input).expanduser().resolve(), run_name=args.name, mobile=args.mobile,
        workers=args.workers, retries=args.retries, nav_timeout=args.timeout,
        idle_timeout=args.idle_timeout, max_height=args.max_height, limit=args.limit, rows=args.rows,
        out_root=args.out.resolve(), run_dir=args.run_dir.resolve() if args.run_dir else None,
        resume=args.resume, url_column=args.url_column, headed=args.headed, name_style=args.names,
    )
    if not cfg.input.exists():
        raise SystemExit(f"File not found: {cfg.input}")
    out, _ = asyncio.run(run(cfg))
    if args.open:
        open_folder(out)


if __name__ == "__main__":
    main()
