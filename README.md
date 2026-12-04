# TRaiLHEAD

A personal trail-running and recovery dashboard. Reads a Google Sheet of Garmin data and
renders it as Chart.js visualisations — training load on one tab, sleep and recovery on the
other.

**Live:** https://bunnytailgra22.github.io/TRaiLHeaD/

The path is **case-sensitive** — it must match the repo name exactly. The old lowercase
`/trailhead/` URL 404s since the repo was renamed.

```
Garmin Connect  ──►  garmin_google_sync  ──►  Google Sheet  ──►  TRaiLHEAD
```

The sheet is written by [garmin_google_sync](https://github.com/BunnyTailGra22/garmin_google_sync),
a Python job that runs on GitHub Actions at 10:00 and 22:00 (UTC+8). This repo is the read-only
front end. The tab bar shows **Updated …**, the time the last sync run finished. It is in your
browser's timezone and comes from the sheet's `Meta` tab, so it isn't the time you loaded the page.

A second, optional sheet — **RQ_Sync_Sheet**, Running Quotient's per-activity numbers —
is written nightly (23:07 UTC+8) by the same repo's RQ job; its 訓練指數 feeds one chart; without it that
card simply hides.

---

## Running it

There is no build step. Open `index.html` in a browser, or serve the directory:

```bash
python3 -m http.server 8000
```

The spreadsheet ID and API key are compiled into the page, so no configuration is needed —
enter the access password and it loads. Without network access to the Sheets API, the
**Load Sample Data** button synthesises three years of plausible sessions and takes the
same render path as real data.

## What's in it

**Training tab** — year-over-year summary cards, then:

| | |
|---|---|
| Cumulative EP | Monthly EP, road vs trail |
| Training Load — a ratio tile per model, a verdict, and all three ratios on one chart (full width) | |
| Training Load detail — 7-Day Acute EP · Garmin 7-Day Acute Load · RQ 7-Day Acute 訓練指數, one tab at a time (full width) | |
| Recent 8 Weeks load table (full width) | |
| Distribution by Category | 專項訓練 Seasonality — EPH by season on the 劍 / 劍中劍 courses |
| 專項訓練 Long Runs — every session over 20 km | Course Heatmap — Slope % vs. EP, a static reference figure |

**Recovery tab**

| | |
|---|---|
| Sleep Duration → Score | Sleep Consistency |
| 心率變異度 vs. 安靜心率 — HRV vs Resting HR, fatigue warning when HRV ↓ and RHR ↑ | Body Composition — one metric, or two on twin axes; 4 / 8 / 13 wk scope |

HRV Status and Recovery Vitals are still in the page but hidden (`display:none` on their
row); remove that to bring them back.

Two metrics carry most of the weight:

- **EP (Effort Points)** = `distance_km + elevation_m/100` — one number for the size of a
  run that treats 100 m of climb as equivalent to 1 km flat. **EPH** = `EP/hours` is its
  density. Every load chart is built on these.
- **7-Day Acute EP** (formerly Progressive Overload) is an acute:chronic model over EP.
  **Acute EP** applies exponential decay to past workouts: a workout logged today counts
  100% of its EP and fades out continuously over roughly 7 days (×6/7 per day, so steady
  training reads as its 7-day total). **Chronic EP** is a 28-day exponentially weighted
  moving average of daily EP, read in EP per week so the ratio centres on 1.0. A grey band
  spans 0.8–1.2× chronic; the Chronic EP line itself is an overlay, hidden by default. The two curves are computed independently, so the ratio is a
  genuine comparison against preparation — though being a ratio it stays scale-free and
  still cannot judge progression.
- **Garmin 7-Day Acute Load** is the second opinion — Garmin's own Acute Load against a grey
  **Chronic band** (Garmin's Chronic Load × 0.8–1.2, i.e. Load Ratio 0.8–1.2).
- **RQ 7-Day Acute 訓練指數** is the third — Running Quotient's per-activity 訓練指數 through
  the same model as 7-Day Acute EP.

The three sit in one **Training Load** section, read through the number they share, Load
Ratio (ACWR) = Acute ÷ Chronic. Its first card has a **tile per model** (today's ratio, its
zone in words and a glyph, acute and chronic, and how fresh that source is — flagged when
the Activities sheet already has a run the source hasn't scored), a one-line **verdict**
("2 of 3 in range. ↑ Garmin over 1.2× at 1.31×…"), and the **three ratios on one axis** —
one solid line each in its own colour, dark to light — over the 0.8–1.2× band and under a dashed 1.5×
line. The second card shows **one model at a time**, by tab, in its own units. One scope
(4 wk to 1 year) drives both cards; pointing at a day on either chart marks the same day on
the other. A model whose sheet is missing drops out of the tiles, the ratio chart and the tabs.

All three model charts colour each dot by that day's ratio the same way — green 0.8–1.2×,
orange under 0.8× or over 1.2×, red over 1.5×, all one size in a view (smaller in the 1-year
view) — over the same grey 0.8–1.2× band, with a red dashed line at chronic × 1.5. On each,
the chronic line (**Chronic EP** / **Chronic Load** / **Chronic 訓練指數**), **VO₂ Max** and
**HRV Status** are legend entries like Acute and the Chronic band — hidden (struck through)
by default, a click shows them. All shade Garmin's own Recovery and Strained stretches
behind the curves, so a bad patch lines up across the models at a glance. One ⓘ on the
section explains all three. See [docs/DESIGN.md](docs/DESIGN.md).

Nothing on the tab judges *progression*, only spike risk: a scale-free ratio structurally
can't. The level and slope that would are worked out in
[docs/PROGRESSION.md](docs/PROGRESSION.md) and its script, deliberately not charted.

How the two tabs relate to each other is written up in
[docs/RECOVERY-PATTERN.md](docs/RECOVERY-PATTERN.md). Short version: a run costs **one**
night of elevated resting HR and suppressed HRV and is back by the second, the effect is
about 1 bpm after a long day, and **duration predicts that cost roughly three times better
than EP does** — worth knowing before reading too much into a single EP number.

**Recovery Vitals** judges Resting HR, SpO₂ and respiration against your *own* 30-day
rolling baseline rather than absolute numbers, because 48 bpm or 95% means nothing without
knowing what is normal for you. The strongest signal is co-movement — a "watch day" is one
where two of the three sit a standard deviation on their bad side at once.

Resting HR carries a **second** reading on top of that: a 7-day rolling average against a
baseline lagged a full week behind it, read in absolute bpm on the overtraining tiers from
[ctyeh.com/articles/14686](https://ctyeh.com/articles/14686) — 3 days at +3 bpm is fatigue
accumulating, 5 days at +5 is early sympathetic overtraining, a drop under 35 bpm is the
parasympathetic kind, and a 10 bpm jump from one night to the next reads as infection
rather than training. The z-score answers "is tonight unusual"; this answers "where is the week
heading", and the two are kept separate because only the z-score is unit-free enough to
compare across the three vitals. Formulas and the full tier table are in
[docs/SPEC.md](docs/SPEC.md).

## Files

```
index.html               the whole dashboard — HTML, CSS and JS in one file
training_dashboard.html  byte-identical copy, kept for the descriptive filename
prototype-monthly.html   scratch prototype, not part of the site
assets/
  EP_vs_Slope.png        static route-plan figure shown on the Training tab
  EP_vs_Slope-dark.png   its dark-theme rendering
tools/
  course_heatmap.py      regenerates both of the above
tokens/                  design tokens — reference only, not loaded at runtime
docs/
  ARCHITECTURE.md        how it's put together, data flow, rendering pattern
  DESIGN.md              palette, encoding rules, layout, responsive breakpoints
  SPEC.md                every derived metric and its formula
  RECOVERY-PATTERN.md    findings: how recovery responds to load
  PROGRESSION.md         findings: defining optimal load, and VO₂max
analysis/
  load_recovery.py       offline analysis, reproduces RECOVERY-PATTERN.md
  progression.py         offline analysis, reproduces PROGRESSION.md
```

`analysis/` is offline and not part of the site — a standard-library script that reads the
same sheet and reuses the formulas in SPEC.md, so the findings describe the metrics as the
charts actually define them.

`index.html` is what GitHub Pages serves. **The two HTML files must stay identical** —
nothing enforces it, so `cp index.html training_dashboard.html` on every commit that
touches the dashboard.

The only external dependency is Chart.js 4.4.1 from cdnjs. No CDN, no charts.

## Theme and export

A **light/dark toggle** sits in the top bar. The stored choice wins; with none stored the
page follows `prefers-color-scheme` and keeps following it until the toggle is used. An
inline script in `<head>` sets `data-theme` before the stylesheet paints, so there is no
flash of the wrong theme.

Chart.js cannot read CSS custom properties, so the chrome colours it needs — text, muted,
border, gridlines, band fills, tooltip, the Garmin status washes — are named as variables
and pulled through `TH()` at *render* time. A theme flip therefore has to redraw the
canvases, which `applyTheme()` does by re-running the visible panel's renderers. The
Course Heatmap is a PNG rather than a canvas, so it has a second dark rendering that is
swapped alongside.

Every chart card carries a **⤓ PNG** button. It composites the canvas onto the current
theme's background with the card's title and header note, at 2x, and downloads it as
`trailhead-<title>-<date>.png`. Tables and the static figure have no canvas and so get no
button; the figure links its own full-resolution original instead.

One asset sits beside the HTML: `assets/EP_vs_Slope.png`, a rendered figure of the
Notion **route-plan** table. It is the only thing on the dashboard that is not drawn live
from the sheet, so its card says so in the header. Opening `index.html` straight from the
filesystem still works — the image is referenced by relative path, not embedded — but the
two files are no longer strictly self-contained on their own.

## Access

A client-side password gate: MD5 of the typed password is compared against a constant and
the hash is stored in `localStorage` so the device stays unlocked. To change it:

```bash
echo -n "newpassword" | md5
```

then update the `PASS_HASH` constant and push.

This is **obfuscation, not security.** The hash, the spreadsheet ID and the API key are all
in the page source. It keeps a casual visitor out of the URL; it does not protect the data.
The real controls are the sheet's sharing setting (link → Viewer, read-only) and the API
key's HTTP-referrer restriction to `bunnytailgra22.github.io/*`.

## Contributing to it later

Worth knowing before editing:

- Chart heights live in CSS on the `.chart-box` **wrapper**, one rule per id. Never put
  `height: !important` on a `<canvas>` — it fights Chart.js's device-pixel-ratio sizing and
  squashes the bitmap.
- Derived series are computed over **full history and then sliced** to the visible scope, so
  a rolling baseline is already warm at the left edge instead of ramping from zero. Scope
  pills never refilter the source data.
- `null` means "no data", never zero. Renderers produce a gap rather than invent a value.
- Every renderer must `destroy()` its previous Chart instance, or Chart.js throws
  *"Canvas is already in use"*.
- Switching tabs re-renders: a chart built inside a `display:none` panel measures 0×0.
