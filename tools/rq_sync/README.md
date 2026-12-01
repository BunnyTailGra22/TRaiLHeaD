# RQ → Google Sheet

Every night at 23:07 (Asia/Taipei), `.github/workflows/rq-sync.yml` pulls the last 14 days of
Running Quotient daily metrics (訓練指數, 跑力, load, fatigue …) into
[RQ_Sync_Sheet](https://docs.google.com/spreadsheets/d/1b1B1bSsESkmzK7hPnjvPBRTvGyWqa7BlwmFSDS57lOE/edit)
(Drive › Health Exam):

| Tab | Content |
|---|---|
| `RQ_Daily` | one row per date, one column per RQ field, upserted by `Date` |
| `Meta` | `A2` = finish time of the last successful sync (UTC), `B2` = days written |

RQ has no public API, so the job replays the browser's own request to the calendar page.
It keeps every field RQ sends; a field RQ adds later simply becomes a new column.
It re-fetches 14 days, not one, because RQ recalculates past days when a late workout arrives.

## One-time setup

1. **Find the data request.** Log in at <https://www.runningquotient.com/calendar/grid>,
   open DevTools › Network › *Fetch/XHR*, reload, and click the request whose *Response*
   holds the daily numbers. Right-click › *Copy › Copy as cURL*.
2. **Secrets** (repo › Settings › Secrets and variables › Actions):

   | Secret | Value |
   |---|---|
   | `RQ_DATA_URL` | the request URL, with its dates replaced by `{start}` and `{end}` |
   | `RQ_COOKIE` | the `Cookie:` header from the cURL |
   | `RQ_EXTRA_HEADERS` | *(only if the cURL has e.g. `X-CSRF-Token`)* `{"X-CSRF-Token":"…"}` |
   | `GOOGLE_SERVICE_ACCOUNT_JSON` | the service-account key, the same one Garmin_Google_Sync uses |

   If the URL takes epoch seconds rather than `YYYY-MM-DD`, add the repo **variable**
   `RQ_DATE_FORMAT` = `%s`.
3. **Share the sheet** with the service account's `client_email` as *Editor*.
4. Actions › *RQ → Google Sheet* › *Run workflow*. Put a `start` date to backfill history.

## When it fails

The run fails red, and GitHub emails you, rather than writing a partial sheet:

- *session cookie has expired* / *non-JSON* — log in again, copy the new `Cookie`, update `RQ_COOKIE`.
- *No dated records found* — RQ changed its endpoint or response shape. Save the response and
  check it locally:

```bash
python3 tools/rq_sync/rq_sync.py --from-file response.json --dry-run
```
