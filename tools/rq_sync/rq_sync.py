#!/usr/bin/env python3
"""Pull Running Quotient (runningquotient.com) activity metrics into a Google Sheet.

RQ has no public API. Its 表格紀錄 page (https://www.runningquotient.com/calendar/grid)
is a server-rendered Yii GridView: 30 activities per page, newest first, with 跑力,
訓練指數, distance, time, pace, HR and climb per activity. This script fetches that page
with your session cookie, reads the HTML table, and upserts the rows into the
`RQ_Activities` tab keyed by 開始訓練時間 (one row per activity).

Columns come from the table's own header, so a column RQ adds later just becomes a new
column in the sheet. Each run re-reads every activity started in the last LOOKBACK_DAYS
(default 14) because RQ recomputes 跑力/訓練指數 when a late workout or profile change
arrives; `--all` walks every page once to backfill the full history.

Environment
-----------
RQ_COOKIE                     the Cookie header of a logged-in browser request. Required.
GOOGLE_SERVICE_ACCOUNT_JSON   service-account key JSON (the whole file contents).
RQ_SHEET_ID                   target spreadsheet id.
LOOKBACK_DAYS                 days to re-read, default 14.

Local testing without network or Google:
    python3 rq_sync.py --from-file grid.html --dry-run
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import re
import sys
import time
from html.parser import HTMLParser
from urllib.parse import urljoin

BASE_URL = "https://www.runningquotient.com/calendar/grid"
DATA_TAB = "RQ_Activities"
META_TAB = "Meta"
KEY_COL = "開始訓練時間"
ID_COL = "RQ_ID"
LINK_COL = "RQ_Link"
DROP_COLS = {"#", ""}          # row counter and the trailing action column
TZ = dt.timezone(dt.timedelta(hours=8))
NUM_RE = re.compile(r"^-?\d+(\.\d+)?$")
TOTAL_RE = re.compile(r"共\s*(?:<b>)?\s*([\d,]+)")


class SyncError(RuntimeError):
    pass


# ── HTML table parsing ───────────────────────────────────────────────────────

class GridParser(HTMLParser):
    """Collect the header and body rows of the first table that has a KEY_COL header.

    Body rows keep the <tr data-key> (RQ's activity id) and the first link in the row.
    """

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables: list[dict] = []
        self._t = None          # current table dict
        self._depth = 0         # nested-table depth inside the current table
        self._sect = None       # 'thead' | 'tbody' | None
        self._row = None
        self._cell = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "table":
            if self._t is None:
                self._t = {"header": [], "rows": []}
                self._depth = 0
            else:
                self._depth += 1
            return
        if self._t is None or self._depth:
            return
        if tag in ("thead", "tbody"):
            self._sect = tag
        elif tag == "tr":
            self._row = {"cells": [], "key": a.get("data-key"), "href": None,
                         "is_header": False}
        elif tag in ("th", "td") and self._row is not None:
            self._cell = []
            if tag == "th":
                self._row["is_header"] = True
        elif tag == "a" and self._row is not None and self._row["href"] is None:
            href = a.get("href") or ""
            if href and not href.startswith(("#", "javascript")) and "sort=" not in href:
                self._row["href"] = href

    def handle_endtag(self, tag):
        if self._t is None:
            return
        if tag == "table":
            if self._depth:
                self._depth -= 1
            else:
                self.tables.append(self._t)
                self._t = None
            return
        if self._depth:
            return
        if tag in ("th", "td") and self._cell is not None and self._row is not None:
            self._row["cells"].append(" ".join("".join(self._cell).split()))
            self._cell = None
        elif tag == "tr" and self._row is not None:
            r = self._row
            if r["is_header"] and not self._t["header"]:
                self._t["header"] = r["cells"]
            elif not r["is_header"] and self._sect != "thead":
                self._t["rows"].append(r)
            self._row = None
        elif tag in ("thead", "tbody"):
            self._sect = None

    def handle_data(self, data):
        if self._cell is not None and not self._depth:
            self._cell.append(data)


def _value(s: str):
    s = s.strip()
    if s in ("", "-", "—"):
        return ""
    if NUM_RE.match(s):
        return float(s) if "." in s else int(s)
    return s


def parse_grid(page_html: str) -> list[dict]:
    """HTML of one grid page → list of activity dicts keyed by the table's headers."""
    p = GridParser()
    p.feed(page_html)
    table = next((t for t in p.tables if KEY_COL in t["header"]), None)
    if table is None:
        if re.search(r'type=["\']password["\']', page_html, re.I):
            raise SyncError("RQ served the login page: the session cookie has expired. "
                            "Log in again and update the RQ_COOKIE secret.")
        raise SyncError(f"No table with a 「{KEY_COL}」 column found — RQ changed the "
                        "page. Save it from the browser and run --from-file to inspect.")
    hdr = table["header"]
    out = []
    for r in table["rows"]:
        if len(r["cells"]) != len(hdr):     # Yii's "no results" row spans every column
            continue
        rec = {h: _value(c) for h, c in zip(hdr, r["cells"]) if h not in DROP_COLS}
        if not rec.get(KEY_COL):
            continue
        rec = {KEY_COL: rec.pop(KEY_COL), **rec}
        if r["key"]:
            rec[ID_COL] = r["key"]
        if r["href"]:
            rec[LINK_COL] = urljoin(BASE_URL, html.unescape(r["href"]))
        out.append(rec)
    return out


def total_count(page_html: str) -> int | None:
    m = TOTAL_RE.search(page_html)
    return int(m.group(1).replace(",", "")) if m else None


# ── RQ fetch ─────────────────────────────────────────────────────────────────

def fetch_page(session, page: int) -> str:
    r = session.get(BASE_URL, params={"page": page, "sort": "-training_at"},
                    timeout=60, allow_redirects=False)
    if r.status_code in (301, 302, 303, 401, 403):
        raise SyncError(f"RQ answered {r.status_code} (→ {r.headers.get('Location', '?')}): "
                        "the session cookie has expired. Update the RQ_COOKIE secret.")
    r.raise_for_status()
    r.encoding = r.encoding or "utf-8"
    return r.text


def fetch_rq(since: str | None) -> list[dict]:
    """Walk pages newest-first until an activity older than `since` (or the end)."""
    import requests

    cookie = os.environ.get("RQ_COOKIE", "").strip()
    if not cookie:
        raise SyncError("RQ_COOKIE must be set.")
    if cookie.lower().startswith("cookie:"):
        cookie = cookie[7:].strip()
    s = requests.Session()
    s.headers.update({"Cookie": cookie, "User-Agent": "Mozilla/5.0 (rq-sheet-sync)",
                      "Accept-Language": "zh-TW,zh;q=0.9"})
    rows, seen, page, pages = [], set(), 1, None
    while True:
        text = fetch_page(s, page)
        batch = parse_grid(text)
        if pages is None:
            n = total_count(text)
            pages = -(-n // max(len(batch), 1)) if n else None
        new = [r for r in batch if r[KEY_COL] not in seen]
        if not new:                 # past the end: Yii clamps to the last page
            break
        seen.update(r[KEY_COL] for r in new)
        rows += new
        if since and min(str(r[KEY_COL]) for r in new) < since:
            break
        if pages and page >= pages:
            break
        page += 1
        time.sleep(1)               # be polite: one page a second
    if since:
        rows = [r for r in rows if str(r[KEY_COL]) >= since]
    return rows


# ── Google Sheets ────────────────────────────────────────────────────────────

def sheets_session():
    from google.oauth2.service_account import Credentials
    from google.auth.transport.requests import AuthorizedSession

    info = json.loads(os.environ["GOOGLE_SERVICE_ACCOUNT_JSON"])
    creds = Credentials.from_service_account_info(
        info, scopes=["https://www.googleapis.com/auth/spreadsheets"])
    return AuthorizedSession(creds)


def merge(existing: list[list], new_rows: list[dict]) -> list[list]:
    """Upsert new_rows into a header+rows grid keyed by KEY_COL, newest first. Pure."""
    old_hdr = list(existing[0]) if existing and existing[0] else []
    header = [KEY_COL] + [h for h in old_hdr if h != KEY_COL]
    table: dict[str, dict] = {}
    for r in existing[1:]:
        rec = dict(zip(old_hdr, r))
        if rec.get(KEY_COL):
            table[str(rec[KEY_COL])] = rec
    for row in new_rows:
        for k in row:
            if k not in header:
                header.append(k)
        table[str(row[KEY_COL])] = {**table.get(str(row[KEY_COL]), {}), **row}
    grid = [header]
    for k in sorted(table, reverse=True):
        grid.append(["" if table[k].get(h) is None else table[k].get(h) for h in header])
    return grid


def write_sheet(sid: str, rows: list[dict]) -> int:
    api = f"https://sheets.googleapis.com/v4/spreadsheets/{sid}"
    s = sheets_session()
    r = s.get(f"{api}/values/{DATA_TAB}!A1:ZZ",
              params={"valueRenderOption": "UNFORMATTED_VALUE"})
    r.raise_for_status()
    grid = merge(r.json().get("values", []), rows)
    s.post(f"{api}/values/{DATA_TAB}!A1:ZZ:clear").raise_for_status()
    # RAW keeps 平均配速 "5:31" as text; USER_ENTERED would read it as 5 h 31 min.
    s.put(f"{api}/values/{DATA_TAB}!A1", params={"valueInputOption": "RAW"},
          json={"values": grid}).raise_for_status()
    # Stamped last, so Meta only advances when the data write succeeded.
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    s.put(f"{api}/values/{META_TAB}!A1:B2", params={"valueInputOption": "RAW"},
          json={"values": [["last_sync_utc", "rows_written"], [now, len(rows)]]}
          ).raise_for_status()
    return len(grid) - 1


# ── main ─────────────────────────────────────────────────────────────────────

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--days", type=int, default=int(os.environ.get("LOOKBACK_DAYS") or 14))
    ap.add_argument("--all", action="store_true", help="read every page (full backfill)")
    ap.add_argument("--from-file", help="parse a saved grid page instead of fetching")
    ap.add_argument("--dry-run", action="store_true", help="print rows, don't write the sheet")
    a = ap.parse_args()

    since = None if a.all else (dt.datetime.now(TZ).date()
                                - dt.timedelta(days=a.days)).isoformat()
    try:
        if a.from_file:
            with open(a.from_file, encoding="utf-8") as f:
                rows = parse_grid(f.read())
        else:
            rows = fetch_rq(since)
        if not rows:
            print(f"No activities since {since}; nothing to write.")
            return 0
        print(f"Read {len(rows)} activit{'y' if len(rows) == 1 else 'ies'} "
              f"({rows[-1][KEY_COL]} → {rows[0][KEY_COL]}); columns: {', '.join(rows[0])}")
        if a.dry_run:
            for r in rows[:5]:
                print(json.dumps(r, ensure_ascii=False))
            return 0
        total = write_sheet(os.environ["RQ_SHEET_ID"], rows)
        print(f"Wrote {len(rows)} row(s); {DATA_TAB} now holds {total}.")
        return 0
    except SyncError as e:
        print(f"::error::{e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
