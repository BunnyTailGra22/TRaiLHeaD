#!/usr/bin/env python3
"""Pull daily metrics from Running Quotient (runningquotient.com) into a Google Sheet.

RQ has no public API. The calendar page (https://www.runningquotient.com/calendar/grid)
loads its numbers — 訓練指數, 跑力, load, fatigue … — from an XHR endpoint behind the
login. This script replays that request with your session cookie, finds the per-day
records in whatever JSON comes back, and upserts them into the `RQ_Daily` tab keyed by
date. It never needs to know RQ's field names: every field becomes a column, and a
field RQ adds later simply becomes a new column on the right.

Each run re-fetches the last LOOKBACK_DAYS (default 14) rather than just yesterday,
because RQ recomputes fitness/fatigue backwards when a late workout syncs in.

Environment
-----------
RQ_DATA_URL          the XHR URL copied from DevTools, with the dates replaced by
                     {start} and {end} (YYYY-MM-DD). Required.
RQ_DATE_FORMAT       strftime for {start}/{end} if RQ wants something other than
                     %Y-%m-%d (e.g. %s for epoch seconds). Optional.
RQ_COOKIE            the Cookie header from that same request. Required.
RQ_EXTRA_HEADERS     optional JSON object of extra request headers (e.g. a CSRF token).
GOOGLE_SERVICE_ACCOUNT_JSON   service-account key JSON (the whole file contents).
RQ_SHEET_ID          target spreadsheet id.
LOOKBACK_DAYS        days to re-fetch, default 14.

Local testing without network or Google:
    python3 rq_sync.py --from-file response.json --dry-run
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys

DATA_TAB = "RQ_Daily"
META_TAB = "Meta"
DATE_COL = "Date"
TZ = dt.timezone(dt.timedelta(hours=8))  # RQ days are Taiwan days

DATE_KEY_RE = re.compile(r"date|day|time|ymd|^dt$", re.I)
DATE_STR_RE = re.compile(r"^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})")


class SyncError(RuntimeError):
    pass


# ── parsing ──────────────────────────────────────────────────────────────────

def to_date(v) -> str | None:
    """Normalise a date-ish value to YYYY-MM-DD, or None if it isn't one."""
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        # Epoch seconds or ms, plausible range 2000–2100 only, so plain metrics
        # (a 跑力 of 52) are never mistaken for dates.
        s = v / 1000 if v > 1e11 else v
        if 946684800 <= s <= 4102444800:
            return dt.datetime.fromtimestamp(s, TZ).strftime("%Y-%m-%d")
        return None
    if isinstance(v, str):
        m = DATE_STR_RE.match(v.strip())
        if m:
            y, mo, d = map(int, m.groups())
            try:
                return dt.date(y, mo, d).isoformat()
            except ValueError:
                return None
        if v.strip().isdigit():
            return to_date(int(v.strip()))
    return None


def flatten(obj, prefix="") -> dict:
    """Nested dicts become dotted columns; lists are kept as compact JSON text."""
    out = {}
    for k, v in obj.items():
        key = f"{prefix}{k}"
        if isinstance(v, dict):
            out.update(flatten(v, key + "."))
        elif isinstance(v, list):
            out[key] = json.dumps(v, ensure_ascii=False, separators=(",", ":"))
        else:
            out[key] = v
    return out


def record_date(rec: dict) -> tuple[str | None, str | None]:
    """(YYYY-MM-DD, the key it came from). String dates beat epoch numbers, so a
    record with both `date` and `updated_at` is filed under its calendar day."""
    hits = [(k, to_date(v), isinstance(v, str)) for k, v in rec.items()
            if DATE_KEY_RE.search(str(k))]
    hits = sorted((h for h in hits if h[1]), key=lambda h: not h[2])
    return (hits[0][1], hits[0][0]) if hits else (None, None)


def _candidates(obj, path="$"):
    """Yield (path, [(date, record), ...]) for every place per-day records could live."""
    if isinstance(obj, list):
        dicts = [x for x in obj if isinstance(x, dict)]
        if dicts:
            dated = []
            for x in dicts:
                d, key = record_date(x)
                if d:
                    dated.append((d, {k: v for k, v in x.items() if k != key}))
            if dated:
                yield path, dated
        for i, x in enumerate(obj):
            yield from _candidates(x, f"{path}[{i}]")
    elif isinstance(obj, dict):
        # Shape {"2026-11-30": {...}, "2026-12-01": {...}}
        keyed = [(to_date(k), v) for k, v in obj.items() if isinstance(v, dict)]
        keyed = [(d, v) for d, v in keyed if d]
        if keyed and len(keyed) >= len(obj) / 2:
            yield path, keyed
        for k, v in obj.items():
            yield from _candidates(v, f"{path}.{k}")


def extract_rows(payload) -> tuple[str, list[dict]]:
    """Pick the largest set of dated records and turn it into one row per date.

    Several records on the same date (e.g. two workouts) are merged: numeric fields
    that differ are kept from the record with the most fields, so a daily-summary
    record wins over a per-activity one.
    """
    best_path, best = None, []
    for path, recs in _candidates(payload):
        if len(recs) > len(best):
            best_path, best = path, recs
    if not best:
        raise SyncError("No dated records found in the RQ response — the endpoint "
                        "or its shape changed. Run with --dump to inspect it.")
    by_date: dict[str, dict] = {}
    for d, rec in sorted(best, key=lambda t: len(t[1])):
        row = by_date.setdefault(d, {})
        row.update({k: v for k, v in flatten(rec).items() if v not in (None, "")})
    rows = [{DATE_COL: d, **r} for d, r in sorted(by_date.items())]
    return best_path, rows


# ── RQ fetch ─────────────────────────────────────────────────────────────────

def fetch_rq(start: dt.date, end: dt.date):
    import requests

    url_t = os.environ.get("RQ_DATA_URL")
    cookie = os.environ.get("RQ_COOKIE")
    if not url_t or not cookie:
        raise SyncError("RQ_DATA_URL and RQ_COOKIE must be set.")
    fmt = os.environ.get("RQ_DATE_FORMAT", "%Y-%m-%d")
    as_dt = lambda d: dt.datetime.combine(d, dt.time(), TZ)  # noqa: E731
    url = url_t.format(start=as_dt(start).strftime(fmt), end=as_dt(end).strftime(fmt))
    headers = {
        "Cookie": cookie,
        "Accept": "application/json, text/plain, */*",
        "X-Requested-With": "XMLHttpRequest",
        "Referer": "https://www.runningquotient.com/calendar/grid",
        "User-Agent": "Mozilla/5.0 (rq-sheet-sync)",
    }
    headers.update(json.loads(os.environ.get("RQ_EXTRA_HEADERS") or "{}"))
    r = requests.get(url, headers=headers, timeout=60, allow_redirects=False)
    if r.status_code in (301, 302, 303, 401, 403) or "login" in r.headers.get("Location", ""):
        raise SyncError(f"RQ answered {r.status_code}: the session cookie has expired. "
                        "Log in again and update the RQ_COOKIE secret.")
    r.raise_for_status()
    try:
        return r.json()
    except ValueError:
        raise SyncError("RQ returned non-JSON (probably the login page): "
                        "update RQ_COOKIE.") from None


# ── Google Sheets ────────────────────────────────────────────────────────────

def sheets_session():
    from google.oauth2.service_account import Credentials
    from google.auth.transport.requests import AuthorizedSession

    info = json.loads(os.environ["GOOGLE_SERVICE_ACCOUNT_JSON"])
    creds = Credentials.from_service_account_info(
        info, scopes=["https://www.googleapis.com/auth/spreadsheets"])
    return AuthorizedSession(creds)


def _api(sid):
    return f"https://sheets.googleapis.com/v4/spreadsheets/{sid}"


def merge(existing: list[list], new_rows: list[dict]) -> list[list]:
    """Upsert new_rows into a header+rows grid, keyed by Date. Pure, so it's testable."""
    header = list(existing[0]) if existing and existing[0] else [DATE_COL]
    if not header or header[0] != DATE_COL:
        header = [DATE_COL] + [h for h in header if h != DATE_COL]
    table: dict[str, dict] = {}
    for r in existing[1:]:
        if r and r[0]:
            table[r[0]] = dict(zip(existing[0], r))
    for row in new_rows:
        for k in row:
            if k not in header:
                header.append(k)
        table.setdefault(row[DATE_COL], {}).update(row)
    grid = [header]
    for d in sorted(table):
        grid.append(["" if table[d].get(h) is None else table[d].get(h) for h in header])
    return grid


def write_sheet(sid: str, rows: list[dict]) -> int:
    s = sheets_session()
    r = s.get(f"{_api(sid)}/values/{DATA_TAB}!A1:ZZZ",
              params={"valueRenderOption": "UNFORMATTED_VALUE"})
    r.raise_for_status()
    grid = merge(r.json().get("values", []), rows)
    s.post(f"{_api(sid)}/values/{DATA_TAB}!A1:ZZZ:clear").raise_for_status()
    s.put(f"{_api(sid)}/values/{DATA_TAB}!A1", params={"valueInputOption": "RAW"},
          json={"values": grid}).raise_for_status()
    # Stamped last, so Meta only advances when the data write succeeded.
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    s.put(f"{_api(sid)}/values/{META_TAB}!A1:B2", params={"valueInputOption": "RAW"},
          json={"values": [["last_sync_utc", "rows_written"], [now, len(rows)]]}
          ).raise_for_status()
    return len(grid) - 1


# ── main ─────────────────────────────────────────────────────────────────────

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--days", type=int, default=int(os.environ.get("LOOKBACK_DAYS", 14)))
    ap.add_argument("--start", help="YYYY-MM-DD, overrides --days (for backfill)")
    ap.add_argument("--from-file", help="parse a saved RQ JSON response instead of fetching")
    ap.add_argument("--dry-run", action="store_true", help="print rows, don't write the sheet")
    ap.add_argument("--dump", action="store_true", help="print the raw RQ response and exit")
    a = ap.parse_args()

    today = dt.datetime.now(TZ).date()
    start = dt.date.fromisoformat(a.start) if a.start else today - dt.timedelta(days=a.days)

    try:
        if a.from_file:
            with open(a.from_file, encoding="utf-8") as f:
                payload = json.load(f)
        else:
            payload = fetch_rq(start, today)
        if a.dump:
            print(json.dumps(payload, ensure_ascii=False, indent=2)[:20000])
            return 0
        path, rows = extract_rows(payload)
        print(f"Found {len(rows)} day(s) at {path}, {start} → {today}; "
              f"columns: {', '.join(list(rows[0])[:12])}{' …' if len(rows[0]) > 12 else ''}")
        if a.dry_run:
            for r in rows[-5:]:
                print(json.dumps(r, ensure_ascii=False))
            return 0
        total = write_sheet(os.environ["RQ_SHEET_ID"], rows)
        print(f"Wrote {len(rows)} day(s); sheet now holds {total}.")
        return 0
    except SyncError as e:
        print(f"::error::{e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
