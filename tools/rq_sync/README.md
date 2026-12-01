# RQ → Google Sheet

Every night at 23:07 (Asia/Taipei), `.github/workflows/rq-sync.yml` reads Running Quotient's
**表格紀錄** page (`/calendar/grid`) and upserts every activity started in the last 14 days into
[RQ_Sync_Sheet](https://docs.google.com/spreadsheets/d/1b1B1bSsESkmzK7hPnjvPBRTvGyWqa7BlwmFSDS57lOE/edit)
(Drive › Health Exam):

| Tab | Content |
|---|---|
| `RQ_Activities` | one row per activity, keyed by `開始訓練時間`, newest first: 名稱, 類型, **跑力**, **訓練指數**, 公里, 訓練時間, 平均配速, 平均心率, 最大心率, 爬升公尺, 資料來源, plus `RQ_ID` / `RQ_Link` |
| `Meta` | `A2` = finish time of the last successful sync (UTC), `B2` = rows written |

RQ has no API, so the job requests the page as your logged-in browser does and reads the HTML table
(a Yii GridView, 30 rows a page). Columns come from the table header, so a column RQ adds later
becomes a new sheet column. It re-reads 14 days rather than one because RQ recomputes 跑力 /
訓練指數 when a late workout arrives. A blank cell is RQ's `-`: no value, not zero.

## One-time setup

1. **Copy the cookie.** Logged in at <https://www.runningquotient.com/calendar/grid>, open
   DevTools › Network › *Doc*, reload, click `grid` › *Headers* › *Request Headers*, and copy the
   value of **Cookie**.
2. **Secrets** (repo › Settings › Secrets and variables › Actions):

   | Secret | Value |
   |---|---|
   | `RQ_COOKIE` | that Cookie value |
   | `GOOGLE_SERVICE_ACCOUNT_JSON` | the service-account key, the same one Garmin_Google_Sync uses |

3. **Share the sheet** with the service account's `client_email` as *Editor*.
4. Merge to `main` (schedules only run from the default branch), then Actions ›
   *RQ → Google Sheet* › *Run workflow* with **all** ticked once to backfill the full history.

## When it fails

The run fails red and GitHub emails you; nothing partial is written:

- *session cookie has expired* / *login page* — log in again, copy the new Cookie, update `RQ_COOKIE`.
- *No table with a 「開始訓練時間」 column* — RQ changed the page. Save it from the browser
  (`⌘S`, *Webpage, HTML Only*) and check it locally:

```bash
python3 tools/rq_sync/rq_sync.py --from-file grid.html --dry-run
```
