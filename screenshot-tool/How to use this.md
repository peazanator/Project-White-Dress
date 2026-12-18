# Screenshot Tool: How to use this

This tool opens every web address in your spreadsheet, takes a picture of the **whole page** (top to bottom), and files the pictures so you can match each one to its row.

---

## The easy way: ask Claude

1. Open this project in Claude Code (the same place you're reading this).
2. Give Claude your list of web addresses, whichever way is easiest:
   - **Drag a spreadsheet** (.xlsx or .csv) into the chat. It can have any columns you like. Claude finds the one with the web addresses. A plain list with no title row works too.
   - **Or paste the addresses** straight into your message, one per line.
3. Type: **"Run the screenshot tool on this."** You can add a run name, for example *"call it june-audit"*. You can also ask for mobile screenshots.
4. **Approve the websites.** The cloud computer Claude uses can only visit websites you've allowed. When your list has new websites, an approval card pops up. Click **Allow**. You only do this once per website.
5. Claude runs the tool and saves everything to your **Google Drive**, in the folder **Screenshot Tool runs**, with one folder per run. Inside each run, the **manifest** opens as a Google Sheet, and clicking a screenshot name opens the picture. Claude sends you the link.

Tip: for a long list, ask Claude to **"test the first 3 rows"** first. That way you can check the results before the full run.

**If you'd rather not approve websites one by one:** open the cloud environment menu at the top of the session and click **Edit**. Under **Network access**, choose full access. After that, any website works.

---

## The other way: on your own computer (no typing needed)

1. Download this project from GitHub. Click the green **Code** button, then **Download ZIP**, then unzip it.
2. Open the **screenshot-tool** folder and double-click:
   - **Mac:** *Start Screenshot Tool (Mac)*. If your Mac says it's from an unidentified developer, right-click the file, choose **Open**, then click **Open** again.
   - **Windows:** *Start Screenshot Tool (Windows)*. If a blue "Windows protected your PC" box appears, click **More info**, then **Run anyway**.
3. **The first time only**, it sets itself up. If Python (the free program it runs on) is missing, it tells you exactly what to click to install it. Then it installs everything else by itself in a few minutes.
4. Follow the pop-ups: **choose your spreadsheet** → **type a run name** (optional) → **choose whether to take mobile screenshots** (default is No).
5. A progress bar shows how far along it is. When it finishes, the results folder opens by itself.

---

## What you get

Each run gets its own folder named with the date, time and run name, for example `2026-12-18_1430_june-audit`. Inside:

| Item | What it is |
|---|---|
| **manifest.xlsx** | A copy of your spreadsheet with new columns: a **clickable link** to each screenshot, the page title, the final address (after redirects), the status code, the page height, the capture time, and **OK / Error** with the reason. |
| **manifest.csv** | The same information as a plain CSV file. |
| **run.log** | A detailed diary of the run, useful if something went wrong. |
| **One folder per website** | For example `nytimes.com`, split into sections like `_home` (the homepage), `politics` and `section`. |
| **_mobile** | Only if you asked for mobile screenshots. It has the same layout, with phone-size pictures. |

**Each picture is named after the page's title** (the name you see on the browser tab):
- **In Google Drive**, the name is exactly the page title, for example `Omnipod | Insulin Pump Therapy, Simplified`.
- **In a downloaded copy**, computers don't allow characters like `|`, `/`, `:` or `?` in file names, so those become `_`, for example `Omnipod _ Insulin Pump Therapy, Simplified.png`.
- If two pages in the same folder have the same title (for example two "Page Not Found" pages), the later one gets its row number added, for example `(row 7)`, so nothing gets overwritten.
- The manifest shows each picture's web address next to it, so you can always match a picture to its row.

Each picture also stores its web address, title and capture time inside the file.

---

## Good to know

- **One bad link never stops the run.** It's tried 3 times, marked *Error* in the manifest, and the run moves on.
- **Running the same spreadsheet again** with the same run name lets you *continue* the earlier run. Only rows without a good screenshot are redone.
- **Cookie pop-ups** are clicked away or hidden automatically. Pop-ups that ask *"Are you a US resident?"* or confirm your age are answered **Yes**. Animations are paused so pictures come out clean.
- **Very long pages** (over about 30,000 pixels) are captured from the top, and the manifest says so.
- **"HTTP 403" in the manifest** usually means the website refused automated visitors. The screenshot shows what the site displayed.
- **Paywalls and logins:** the tool sees what a first-time visitor sees, so sites like the New York Times may show a subscribe message.
- **Time:** expect roughly 15–30 seconds per page, with 3 pages done at once.
