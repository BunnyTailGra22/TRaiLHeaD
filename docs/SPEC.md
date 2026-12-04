# TRaiLHEAD — Metric Spec

Every derived number in the dashboard, and how it is computed. Formulas here are the
source of truth for what the charts mean.

## EP — Effort Points

```
EP = distance_km + elevation_gain_m / 100
```

One number for the size of a run, treating **100 m of climb as equivalent to 1 km flat**.
Every load metric in the Training tab is built on it.

**EPH** = `EP / hours` — effort density, i.e. how hard a session was rather than how big.

> EP measures the *size* of a run and is kept that way deliberately. It is **not** the best
> predictor of the overnight recovery cost — duration is, by roughly 3× the explained
> variance, because `elev / 100` under-weights climb against the clock. See
> [RECOVERY-PATTERN.md](RECOVERY-PATTERN.md#ep-is-not-the-best-dose-variable--duration-is).
> Changing the divisor would break comparability with three years of history, so it stays.

Only activities whose type contains `run` are counted. Type is bucketed to `trail` if the
type string contains `trail`, otherwise `road`.

---

## Training tab

### Training Load — Acute ÷ Chronic

Rows 2–3 of the tab. The three load models — **7-Day Acute EP**, **Garmin 7-Day Acute
Load** and **RQ 7-Day Acute 訓練指數**, each specified below — read through the one number
they share, Load Ratio (ACWR) = Acute ÷ Chronic. Two cards:

**Card 1 — summary and ratio chart.**

- **Tiles**, one per model with data. Each gives today's ratio (two decimals, `×`), its zone
  in words with a glyph (✓ In range · ↑ Over 1.2× · ↓ Under 0.8× · ⚠ Over 1.5×) in the zone
  colour, acute and chronic in the model's unit, and how fresh the source is. "Today" is
  the grid's last day (`loadGridEnd()`) for EP and RQ, whose models run to today, and the
  latest reported day for Garmin. The freshness line reads `latest activity <day>` (EP,
  RQ) or `as of <day>` (Garmin), and adds `· a newer run is not in yet`, in orange, when
  the Activities sheet already has a later session than that source. A tile out of range
  takes a light tint of its zone colour. Tiles reflow to two or one across when a model
  is missing, and stack one per row on a phone.
- **Verdict** — one line: how many scored models are in range, then the others worst
  first, then whether any is past 1.5×:
  `2 of 3 in range. ↑ Garmin over 1.2× at 1.31×; no model past 1.5×.` With all in range:
  `All 3 in range.` (`Both in range.` with two, `In range.` with one). A model with no
  chronic yet is left out of the count.
- **Ratio chart** — the three ratios on one axis (`Acute ÷ Chronic`, ticks `1.0×`), over
  the grey 0.8–1.2× band, under a red dashed line at 1.5×, with Garmin's Recovery /
  Strained washes behind. Solid lines, no dots, 2.25px: EP `--load-ep`, Garmin
  `--load-garmin`, RQ `--load-rq` (see DESIGN.md), keyed in an HTML row with drawn line
  samples (no Chart.js legend). The axis spans at least 0.6–1.6× and widens to the data in view. Tooltip: each
  model's ratio and zone, plus Garmin's status that day. EP and RQ ratios come from
  `computeAcuteChronic` over full history; Garmin's is recomputed as Acute / Chronic.

**Card 2 — model detail.** Tabs (`.load-tab`, a `tablist`; arrow keys move) pick one model;
its chart, as specified below, is the only one drawn. A model with no data has no tab, and
if it was open the first available one opens instead.

**Shared behaviour.**

- **One scope** — 4 wk / 8 wk / 13 wk / 1 year (`#load-scope-pills`, default 8 wk),
  `_loadDays` = 28 / 56 / 91 / 365, drives the ratio chart and the model chart alike. Every
  model is computed over full history and sliced, so the scope only pans.
- **Same dates, same x.** Both charts span the last `_loadDays` local days ending on
  `loadGridEnd()`. Their left axes are padded to one width (`alignLoadAxis`) and their
  right edges levelled after every draw (`alignLoadCharts`: whichever plot reaches further
  right gets right padding, iterated because Chart.js takes the larger of the padding and
  the x axis's label overhang), so a date sits at the same x on both — also while a model
  chart shows its VO₂ axis.
- **Linked hover** — pointing at a day on either chart sets the same day active on the
  other: its dots, its tooltip and a dashed crosshair (`_loadCrosshair`). Charts carry their
  date keys (`$loadKeys`) and are matched by key, never by index (`_loadLink`). Leaving the
  chart clears both.
- **One ⓘ** for the section (`#load-info`): the shared zones, band, spike line, washes and
  "as of" meaning once, then each model's definition — EP's and Garmin's in the owner's
  own words — then the overlays.
- **PNG export** on card 2 exports the chart on show, titled with its tab name.

### 7-Day Acute EP

*Formerly "Progressive Overload — Acute EP for Stimulation".*

An acute:chronic model over a **gap-free daily EP series**: sessions summed per calendar
day, from the first session through `max(today, last session)`, with **rest days
contributing 0**. Rest days are real data points, not gaps — that is what makes the decay
actually decay.

Both curves are computed from that daily series **independently**. Chronic is not derived
from acute, so the ratio compares current load against an independent measure of
preparation.

The section's **ⓘ** carries the owner's definition verbatim, followed by a definition
of every mark built from the same constants the chart draws with.

**Acute EP** — exponential decay applied to past workouts. A workout logged today
contributes **100%** of its EP; as days pass, its influence decays continuously, fading out
over roughly 7 days:

```
ACUTE_DAYS  = 7
ACUTE_DECAY = 1 - 1/7 = 6/7 ≈ 0.857          weight kept per day of age
acute[i]    = ep[i] + ACUTE_DECAY · acute[i-1]
acute[-1]   = 0
```

A workout of age `t` days counts `(6/7)^t = e^(-t/τ)` of its EP, with **τ ≈ 6.5 d** and a
half-life of ≈ 4.5 d: 86% after a day, 34% after 7, 12% after 14, 4% after 21. The decay is
set so the weights sum to exactly 7 days (`Σ d^k = 1/(1-d) = 7`), so steady training reads
as its **7-day total** — that is what "7-Day" in the title means, and it puts the curve in
EP per week.

**Chronic EP** — exponentially weighted moving *average* of daily EP over 28 days:

```
CHRONIC_DAYS   = 28
CHRONIC_LAMBDA = 2 / (28 + 1) ≈ 0.069        Williams et al. (2017) EWMA smoothing factor
ewma[27]       = mean(ep[0 .. 27])            seed
ewma[i]        = λ·ep[i] + (1 - λ)·ewma[i-1]
```

Null until a full 28 days exist. A short window would flatter the ratio by dividing by
less preparation than the model claims to measure, so nothing is drawn and the day is
"not scored" rather than optimistically scored.

**The two are put on one scale before dividing.** The EWMA is a per-*day* average, while
acute's weights total 7 days. Chronic is therefore multiplied by acute's total weight —
`ACUTE_GAIN = 1/(1 - ACUTE_DECAY) = 7` — so it reads as the acute EP that steady training at
your 28-day average would carry, and **both curves read EP per week**:

```
chronic[i] = ewma[i] × 7
ratio[i]   = acute[i] / chronic[i]
```

Steady training at any constant daily load gives exactly `ratio = 1.000000` — verified
numerically, and the check worth re-running if either constant is ever changed.

**The ratio** — three colours, matched most severe first, so a day only ever gets one:

| Ratio | Reading | Colour | Meaning |
|---|---|---|---|
| > 1.5 | Over 1.5× | red `#ab5a52` | sharp spike against 28-day preparation |
| > 1.2 – 1.5 | Over 1.2× | orange `#c08552` | load running ahead of preparation (above the band) |
| 0.8 – 1.2 | **In range** | green `#7f9d78` | load matched to preparation |
| < 0.8 | Under 0.8× | orange `#c08552` | load dropping below preparation |
| no chronic yet | not scored | grey `#9d9488` | fewer than 28 days of history |

Every dot in a view is the same size, whatever its zone: `LOAD_DOT_R = 3` (5 on hover),
or `LOAD_DOT_R_YEAR = 1.5` in the 1-year view, where 300+ days share ~570 px and r 3 dots
would fuse into a band that hides the line (`loadDotR(days)`). Bounds are
inclusive on the green side: exactly 0.8 and exactly 1.2 are green, exactly 1.5 is
orange. Green and orange share a lightness, so the reading does not rest on hue alone: the
band gives it by position, and the tooltip names the zone. The zones come
from `loadZones()`, the same builder Garmin 7-Day Acute Load uses, so colours, size and
wording are identical across the pair — only the thresholds are each chart's own constants.

The chart carries **no static key**, like the other two model charts. The zones and the
Recovery / Strained washes are defined in the section's ⓘ panel and named in the tooltip;
the row above the plot holds only the HRV key, while that overlay is showing.

**Drawn reference.** The shaded Chronic band, `0.8 × chronic` to `1.2 × chronic`
(`ACWR_LO` → `ACWR_HI`), is the only reference drawn by default. It is exactly the green
range: orange dots sit just outside it on either side, red ones past 1.5×. It rides with chronic, so every question the chart asks is
"relative to your own recent preparation", never against a fixed target. A thin red dashed
**spike line** at `1.5 × chronic` (`ACWR_SPIKE`, `spikeLine()`) marks where red begins,
as on the other two model charts; it is not in the tooltip. Chronic itself is a dashed grey
line, but only as an **overlay** (below). All use `spanGaps:false`, so nothing is drawn
across the first 28 days.

**Reading** — the ratio, zone, acute and chronic for today are on the section's EP tile
(see Training Load above), not in a header note.

**Tooltip** — Acute EP, Chronic EP, ACWR to two decimals, the band in EP/wk for that day,
the zone (✓ in range, inside the band · ↑ 1.2–1.5×, above it · ↓ under 0.8×, below it · ⚠ over 1.5× chronic), and the Garmin status if
the day was flagged; VO₂ Max and HRV Status join it while their overlays are on.

**Overlays** — three legend entries, hidden by default and independent (see the Garmin
section for how the legend toggles them):

| Overlay | Drawn as |
|---|---|
| Chronic EP | dashed grey `#9d9488` line, 28 d EWMA in EP/wk, on the load axis; this chart only |
| VO₂ Max | as on Garmin 7-Day Acute Load |
| HRV Status | as on Garmin 7-Day Acute Load |

The Chronic EP toggle shows or hides the line only — the band is drawn from chronic either
way, and the tile and tooltip always give its value. It hides itself until 28 days
of history exist. VO₂ Max and HRV Status are drawn by the same shared code as on Garmin
7-Day Acute Load (see that section for sources, scales and constants). Each chart keeps its
own on/off state. Both are joined onto the EP grid **by date key**, like the
Garmin washes, so they appear only from the date their tabs start (2026-01 here) and
leave earlier days empty rather than guessing. The VO₂ Max pill hides itself without a
TrainingLoad tab; the HRV Status pill without an HRV column in Sleep.

**Palette note.** Green, orange and red are the shared load constants `LOAD_IN`,
`LOAD_ORANGE` and `LOAD_RED`, the same as on Garmin 7-Day Acute Load and RQ. Orange and
red are the DESIGN heat ramp's own `#c08552` and `#ab5a52`, not new hues. See DESIGN.md.

**Garmin Recovery / Strained** are painted as vertical washes behind the curves, the same
`_loadStatusBands` plugin and the same colours as on Garmin 7-Day Acute Load and the ratio chart — so a bad
stretch lines up visually across both models.

They are joined **by date key, not by index**: this series starts with the first activity
(2024-01 here) while the TrainingLoad tab starts 2026-01, so index alignment would be
meaningless. Days with no TrainingLoad row simply carry no band. The key is built from
**local** date fields (`localDayKey`), because the EP grid keys on local midnight while the
sheet's date strings parse as UTC — comparing `Date` objects directly slips a day in any
timezone behind UTC.

**View scope** — the section's shared 4 wk / 8 wk / 13 wk / 1 year pills, i.e. the last
28 / 56 / 91 / 365 days (default 8 wk), pan the x-axis only. Acute and
chronic are computed over full history and then sliced, so the curves themselves never
change with the scope; only how much of them you see does.

> **On the thresholds.** 0.8–1.2 and 1.5 follow the commonly cited ACWR figures. They come
> from team-sport cohorts, mostly with session-RPE or GPS load rather than an
> elevation-weighted trail metric, so treat them as a calibrated starting point for this
> dataset, not a law. EP also under-weights climb against the clock relative to what
> actually drives overnight recovery cost — see
> [RECOVERY-PATTERN.md](RECOVERY-PATTERN.md#ep-is-not-the-best-dose-variable--duration-is).

> **Reading a single dot.** Acute is a decayed *sum*, so it jumps by the whole EP of a run on
> the day it is logged, while chronic barely moves. With few runs a week the ratio swings
> within each week — one 70 EP run a week, nothing else, cycles between about 0.75 the day
> before and 1.24 the day of it. An orange dot on a long-run day, or the day before one, is
> that rhythm; a run of orange or any red is the signal.

**The ratio still cannot judge progression.** Being a ratio it is scale-free: a week at
half your usual volume against a correspondingly low chronic reads the same as a week at
twice it. Level and slope are what judge progression, and those are worked out in
[PROGRESSION.md](PROGRESSION.md), not charted. Chronic is still a meaningful quantity in
its own right — weighted average weekly EP over the last month — so the Chronic EP overlay
carries information on its own.

### Garmin 7-Day Acute Load

Garmin's own `Acute Load` (its 7-day exponentially weighted load) against Garmin's own
`Chronic Load`. Nothing is derived from EP here — this is the second opinion, on the
Garmin tab of the Training Load detail card.

The section's **ⓘ** carries the owner's description of the model verbatim — Acute
Load as the short-term fatigue indicator, built on EPOC and an exponentially weighted
moving average, and Load Ratio (ACWR) = Acute Load / Chronic Load comparing ~7 days of
fatigue against ~28 days of fitness — followed by a definition of every mark, built from
the same constants the chart draws with.

**Chronic band** — Garmin's own `Chronic Load`, scaled:

```
GARMIN_BAND_LO  = 0.8
GARMIN_BAND_HI  = 1.2                          green / orange edge
GARMIN_BAND_TOP = GARMIN_BAND_HI = 1.2
band = Chronic × 0.8  →  Chronic × 1.2        ⇔  Load Ratio (Acute / Chronic) 0.8–1.2
spike line = Chronic × GARMIN_RED_OVER (1.5)
```

Garmin's acute and chronic share one unit, so the band goes straight onto the acute axis —
no ×7 rescale, which 7-Day Acute EP needs only because its chronic is a per-day EWMA.

**The band matches the other two.** It runs 0.8–1.2, exactly the green range, as on 7-Day
Acute EP and RQ, so one grey band means one thing on all three; the red threshold is the
dashed spike line at 1.5×. (Until 2026-12 this band ran 0.8–1.5, its top edge at the red
threshold; it was matched when the three models were brought into one section.) The dot
zones are built by the same `loadZones`. Same grey fill and invisible-upper-bound
construction as the Chronic band on 7-Day Acute EP, and a row with no Chronic Load leaves a
gap rather than a guessed band.

**Dot colour — the day's Load Ratio:**

```
ratio = Acute / Chronic                         recomputed, never the sheet's column
GARMIN_RED_OVER = 1.5
```

| Load Ratio | Zone | Colour |
|---|---|---|
| > 1.5 | Over 1.5× | red `#ab5a52` |
| > 1.2 – 1.5 | Above band | orange `#c08552` |
| 0.8 – 1.2 | In range | green `#7f9d78` |
| < 0.8 | Below band | orange `#c08552` |
| no Chronic Load | not scored | grey `#9d9488` |

Every dot in a view is the same size, whatever its zone: `LOAD_DOT_R = 3` (5 on hover),
or `LOAD_DOT_R_YEAR = 1.5` in the 1-year view, where 300+ days share ~570 px and r 3 dots
would fuse into a band that hides the line (`loadDotR(days)`). Edges are
inclusive of the band: 0.8 and 1.2 are green, 1.5 is orange. Orange and red are the
dashboard's existing orange and red (HRV Unbalanced and Low), so they mean "drifting" and
"alarm" here as well. Green and orange share a lightness, so in / out of range is also
read from the dot's position against the grey band, and the tooltip names the zone.

The chart carries **no static key**. The zones and the Recovery / Strained washes are
defined in the section's ⓘ panel and named in the tooltip; the row above the plot holds
only the HRV key while that overlay is on.

The ratio is recomputed as `Acute / Chronic`, not read from the sheet's `Load Ratio`
column: Garmin **truncates** that to one decimal (308 of 313 rows match a floor, 158 a
round), so a 1.29 day would read "1.2" — green — while its ratio is past the 1.2× edge.

**Reading** — today's ratio, zone, acute and chronic are on the section's Garmin tile,
for the latest day Garmin has reported (`as of <day>`).

**Tooltip** — Acute Load, Chronic (28d), Load Ratio (ACWR) to two decimals, the band's
range for that day, the zone (✓ in range, inside the band · ↑ 1.2–1.5×, above it · ↓ under 0.8×, below it · ⚠ over 1.5× chronic, above the band) and
Garmin's Training Status; VO₂ Max and HRV Status join it while their overlays are on.

Garmin's Recovery and Strained stretches are painted as vertical washes behind the line by
the `_loadStatusBands` plugin — Chart.js has no band primitive on a category axis. Bands
are passed as **plugin options**, not hung off the config object: Chart.js wraps that in
its own `Config`, so a stray property on it never reaches the chart.

**View scope** — the section's shared pills (default 8 wk), panning the x-axis only.
The axis is **the same calendar days as 7-Day Acute EP**: the last 28 / 56 / 91 / 365 local
days ending where the EP grid ends (`loadGridEnd()` — today, or a later-dated session), not
the last N sheet rows. TrainingLoad rows join onto it by date key; a day with no row is an
empty slot, so the line gaps there. At 1 year that means the first weeks are empty until
the tab's 2026-01 start, and today's slot is empty until the sync lands. The tile reads
the latest day Garmin has reported. Alignment with the ratio chart above is the section's
(`alignLoadAxis`, `alignLoadCharts`), so the Recovery / Strained washes line up vertically.

**Overlays** — three **legend entries**, styled and toggled like Acute Load and the Chronic
band: hidden (struck through) by default, a click shows or hides one. Unlike those two, an
overlay click updates the chart's overlay state and re-renders (`overlayLegend`), so the VO₂
axis and the HRV headroom follow, and the choice survives scope changes and theme flips. An
overlay with no data anywhere in history gets no legend entry. VO₂ Max and HRV Status come from shared code
(`loadOverlays`, `addLoadOverlays`) that draws them on 7-Day Acute EP too, joined by date
key; each chart keeps its own on/off state. Legend order: Acute · chronic line · VO₂ Max ·
HRV Status · band. Chronic Load is this chart's own, passed to
`loadOverlays` as `own` exactly as 7-Day Acute EP passes its Chronic EP: the toggle shows
or hides the line only — the band is drawn from Chronic Load either way, and the tile and
tooltip always give its value.

| Overlay | Source | Drawn as |
|---|---|---|
| Chronic Load | TrainingLoad `Chronic Load` | dashed grey `#9d9488` line `[4,3]`, no points, styled like Chronic EP; the band's 1.0× middle |
| VO₂ Max | TrainingLoad `VO₂ Max` (`VO2 Max` accepted) | stepped line, `--vo2` steel blue, right axis in ml/kg/min; latest value in the legend |
| HRV Status | Sleep `HRV Status`, joined on the date key | strip of status markers along the top, HRV Status chart's shapes and colours |

```
VO2_MIN_SPAN = 4                    right axis spans ≥ 4 ml/kg/min, centred on the view
half = max((max − min)/2 + 0.5, VO2_MIN_SPAN/2)
y1   = floor(mid − half) … ceil(mid + half)
HRV_STRIP_Y  = 0.955                strip height on a hidden 0–1 axis
HRV_HEADROOM = 0.14                 load axis suggestedMax = top + 14% of the data range
```

VO₂ Max moves in 0.1 steps and spanned 1.4 points over seven months
([PROGRESSION.md](PROGRESSION.md)); auto-scaling would stretch one step across the plot,
so the axis is held to a minimum span. HRV Status is categorical, so it gets a strip rather
than a second scale; the load axis is padded at the top only — Chart.js `grace` pads both
ends and would drag the axis toward zero. Nights with no Sleep row draw no marker.

> Read the Recovery wash as the *trough*, not the summit. Every Recovery onset in this data
> landed on a day when acute load had already fallen to 296–452 at ratio 0.5–0.6, after a
> peak in the preceding fortnight — so the orange dots *below* the band often sit inside a
> Recovery wash, and the spike that caused it is the orange or red run before it. And
> Training Status is not a load model: Garmin folds in HRV and sleep, which is why the one
> Strained episode began at a below-median load of 496.

> **History.** Until 2026-11 this chart drew a derived *ceiling* — the highest acute load
> never followed by a Recovery or Strained flag within 14 days (890 on Jan–Jul 2026) — and
> coloured dots two-state against it. It was replaced by the ratio zones above.

### Cumulative EP — Year-over-Year
Running cumulative total by day-of-year, one line per year, metric switchable between
Total EP / Distance / Elevation / Sessions.

### Monthly EP — Road vs Trail
Stacked bars, one year at a time, EP split by session type.

### 專項訓練 Seasonality — EPH by season
Pace on the two **fixed courses**, grouped by season, one course at a time (pills:
**劍** = the 劍% category, an 8.9 km / +235 m loop; **劍中劍** = the 18 km / +490 m double
loop). On a fixed route EPH is a pace, so a seasonal shift is a heat or fitness signal.
Races and other long runs are deliberately left out: each is a different course, so
their EPH tracks terrain, not season — they are read in the Long Runs table below.

- **x** = season, meteorological: Winter Dec–Feb, Spring Mar–May, Summer Jun–Aug,
  Autumn Sep–Nov. December counts toward the **following** year's winter, so Winter '25
  is Dec 2024 – Feb 2025, one continuous stretch.
- Inside each season the years sit side by side, dodged and labelled `'24 '25 '26`
  under the group, each in its `YEAR_COLORS` colour — position and label carry the year,
  so it never rests on colour alone. Years are legend entries; hiding one drops it from
  every median.
- **Dot** = one session (EPH), jittered deterministically. **Bar** = that year's median
  for the season.
- **Above the plot**: the season's median across all visible years, and its n.
- **Summer** sits on a light warm-grey wash (the heat season); the dashed grey line is
  the all-season median, labelled in the right margin.

Categories come from the shared resolver `FOCUS_CATS`, matched **most-specific first**,
so a session only ever lands in one. The Distribution chart and the Long Runs table use
the same resolver:

| Category | Test |
|---|---|
| 劍中劍 | name contains 劍中劍 |
| 劍% | name contains 劍 |
| 三進 | name contains 三進 |
| ≥50 km | distance ≥ 50 |
| >20 km | distance > 20 |

> **History.** Until 2026-11 this chart was a bubble plot of every 專項 session —
> x = date within the calendar year, y = EPH, size = EP, colour = category. All years
> shared one Jan–Dec axis, the ~130 near-identical 劍 bubbles overplotted, and EPH was
> compared across courses of very different steepness. It was replaced by the view above.

### 專項訓練 Long Runs — sessions over 20 km

A table of every 專項 session (any `FOCUS_CATS` category; runs only, positive moving
time) with **distance > 20 km**, newest first — the races and long runs the Seasonality
chart leaves out. The Category column is the resolver's most-specific-first assignment —
a 25 km 劍中劍 run is listed as 劍中劍, not as ">20 km". The 20 km cut is
`LONGRUN_MIN_KM`, strictly greater than, matching the ">20 km" category test.

Columns in display order — the three effort measures lead, so they are what stays in
view when the table scrolls sideways on a narrow screen:

| Column | Formula |
|---|---|
| EP | `dist + elev / 100` |
| EPH | `EP / hrs` |
| VAM | `elev / hrs` (vertical m per hour) |
| Category | the `FOCUS_CATS` category |
| Date | session date, local |
| Activity | name from the sheet |
| Distance | `dist` (km) |
| Elevation | `elev` — elevation **gain** (m) |
| Slope | `elev / (dist × 1000) × 100` (%) |
| Time | `hrs`, shown h:mm |

**Slope is gain over distance, not net grade.** It measures how hilly the route is — a
loop that climbs 1,000 m and descends 1,000 m over 20 km reads 5%, although its net grade
is zero. It is the right number for comparing how much climbing a route packs per km.

**VAM** uses total moving time, flats and descents included, so it is lower than the
climbing-only VAM a watch reports on a single ascent. It is comparable between rows in this
table, not against published climb VAMs.

The header note gives the count, total distance and total climb. The table caps at 440 px
with a sticky header, so it stays one card tall as the list grows. Activity names are
HTML-escaped before insertion — they come from the sheet.

### Distribution by Category
Hand-rolled box-and-whisker per category: whisker min→max, box Q1→Q3, median rule, plus
faint jittered dots for the raw sessions. Quartiles by linear interpolation between order
statistics.

### Recent 8 Weeks Load Summary
Table of the last 8 ISO weeks: EP, distance, elevation, hours, session count, EPH, and
the road/trail split as a percentage of that week's EP.

---

## Recovery tab

### 心率變異度 vs. 安靜心率 — HRV vs Resting HR

HRV 看的是「今天」的即時身心狀態。把兩條線疊在一起看：最可靠的疲勞警訊，是「心率變異度下降、
同時安靜心率上升」。The chart puts the two on one time axis, paired with Body
Composition in row 2. (HRV Status and Recovery Vitals, below, are hidden but still
rendered.)

Built on the Recovery Vitals dense daily grid. HRV joins that grid as `HRV_VITAL`
(bad = −1, sdFloor 2 ms) but **not** `VITAL_ORDER`, so it never enters the Vitals chart or
the watch-day count.

```
lines      hrv7, rhr7 = mean of the trailing 7 calendar days INCLUDING tonight, ≥4 nights
           (rhr7 is the Resting HR tracker's own figure; hrv7 is built identically)
baseline   trailing 30 days STRICTLY BEFORE the night, median ± max(SD, sdFloor), ≥10 nights
z          sign-normalised, positive = toward worse recovery
           hrvZ = −(hrv − median) / spread      rhrZ = +(rhr − median) / spread
warning    hrvZ ≥ 1 AND rhrZ ≥ 1 on the same night          (FATIGUE_Z = 1)
one-sided  exactly one of the two ≥ 1 — tooltip only, not washed
not scored either reading or either baseline missing
```

| Element | Encoding |
|---|---|
| HRV 7-d mean | green `--hrvrhr-hrv`, solid, left axis |
| RHR 7-d mean | blue `--hrvrhr-rhr`, dashed, right axis |
| Nightly dots | translucent ● HRV · ■ RHR; on a warning night full colour, larger, HRV ▼ · RHR ▲ |
| Warning night | vertical wash `--shade-fatigue`, one category wide |

Stat cards: latest HRV (% vs its 30-day median), latest RHR (bpm vs its 30-day median) —
no date on either, the Signal card carries it —
**今日訊號 Signal** — the latest night with both scored, its age when older than 2 days, the
run length when warnings are consecutive, greyed when older than 7 days — and **警訊夜數**,
warning nights out of scored nights in scope. The header note is just nights and warnings. Scope 4 / 8 / 13 / 26 wk (default 8),
computed over full history then sliced.

Reading: a single warning night after a long day is the expected one-night cost of the run
([RECOVERY-PATTERN.md](RECOVERY-PATTERN.md)); consecutive warning nights, or one with no hard
session behind it, are the signal. The 7-day lines can differ from Garmin's own `7d Avg (ms)`
on the HRV Status chart by rounding and by nights Garmin excludes.

### HRV Status — Overnight HRV vs Baseline Range

Straight from Garmin — nothing is derived. Plots nightly `Overnight HRV (ms)` against
Garmin's own `Baseline Low (ms)` / `Baseline High (ms)` band and its `7d Avg (ms)` line.

Baseline bounds are **forward-filled** (and leading blanks back-filled) so the band spans
the full width instead of fragmenting on rows where Garmin left the columns empty.

Overnight HRV is drawn as **dots only, no connecting line** — the line implied a
continuity across nights that the data does not have. Each dot is shaped *and* coloured by
Garmin's `HRV Status`:

| Status | Marker | Colour |
|---|---|---|
| Balanced | ● circle | green `#7f9d78` |
| Unbalanced | ■ square | orange `#c08552` |
| Low | ▲ triangle | red `#ab5a52` |
| Poor | ▲ triangle | deep red `#8f3f38` |

The ramp is deliberately green → orange → red → deeper red, so severity reads as heat even
before you consult the legend. Poor is a darkened Low rather than a new hue, so the two most
serious states group visually.

Status matching is exact-first, then substring with **longest key first** — otherwise
`UNBALANCED` would match on `BALANCED`. Unknown/blank status falls back to grey `#9d9488`.

Scope: 4 / 8 / 13 / 26 wk (default 8), applied as a date cutoff before rendering.

### Recovery Vitals — Nightly vs Personal 30-day Baseline

Three sleep-derived vitals, each judged against **its own** rolling personal baseline.

```
window  = trailing 30 calendar days, STRICTLY BEFORE the day itself
min n   = 10 non-null days in that window, else no baseline (a gap, not a guess)
centre  = median of the window          (robust to one bad night)
spread  = max(sample SD, sdFloor)       (sdFloor guards a zero-width band)
band    = median ± spread
```

Excluding the day itself is deliberate: tonight's spike must not widen the band that
judges tonight.

| Vital | Bad direction | dp | sdFloor |
|---|---|---|---|
| Resting HR | high (+1) | 0 | 0.8 |
| Avg SpO₂ | low (−1) | 1 | 0.4 |
| Avg Respiration | high (+1) | 1 | 0.3 |

**Sign-normalised z** — the key trick. Positive always means *toward worse recovery*, for
every vital, regardless of which direction is bad for that metric:

```
z = bad_sign × (value - median) / spread
```

**Status** — each dot is shaped and coloured by z, on the same three-state scale:

| z | Status | Marker | Colour |
|---|---|---|---|
| z < −1 | Above baseline | ● circle | blue `#6f97a6` |
| −1 ≤ z ≤ 1 | Within baseline | ■ square | green `#7f9d78` |
| z > 1 | Off baseline | ▲ triangle | red `#ab5a52` |

Green marks the *expected* state here — "within your normal" is the healthy reading, so it takes
the reassuring colour. Blue (not green) marks Above baseline because better-than-usual is
noteworthy rather than a goal, and it must stay visually distinct from "normal".

Dots only, no connecting line, same reasoning as the HRV chart.

**"All (deviation)" mode** plots all three z-series together. There, **colour stays the
metric identity and shape alone carries the status** — recolouring by status would fuse
the three series into one indistinguishable cloud.

**Watch day** — the co-movement flag: a night where **≥2 of 3** vitals sit ≥1 SD on their
bad side. Requires all three vitals present; otherwise the night is "not scored" rather
than counted as clean.

Computed over full history then sliced to the scope (4 / 8 / 13 / 26 wk, default 8), so
the 30-day window is 30 *calendar* days and the band is warm at the left edge.

### Resting HR — 7-day rolling-average tracker

RHR carries a **second** reading, in absolute bpm, alongside the 30-day z-score above.
The two answer different questions and neither replaces the other:

| | 30-day z | 7-day tracker |
|---|---|---|
| Question | is *tonight* unusual for me? | where is *the week* heading? |
| Units | SD | bpm |
| Feeds | "All (deviation)" mode, watch days | the RHR chart and its tier panel |

Selecting **Resting HR** switches the chart to the tracker; the other two vitals are
unchanged. Thresholds and the five-tier reading come from
[ctyeh.com/articles/14686](https://ctyeh.com/articles/14686).

#### The two windows

```
rhr7     mean RHR over the trailing 7 calendar days, INCLUDING today   (min 4 nights)
rhrBase  mean RHR over the 7-day block ENDING 7 days before today      (min 4 nights)
         i.e. days i-13 … i-7 — a full window clear of the current one

Δ7   = rhr7 - rhrBase     the "7天平均值變化" of the table — the week's trend
dev  = rhr  - rhrBase     tonight's own rise — what the consecutive-day rules count
```

The baseline is **lagged by a full window** on purpose. A trailing average that includes
the days it is judging climbs along with them, so a genuine five-day rise would shrink to
nothing by the time the fifth day arrived. Lagging it keeps the reference fixed while an
episode plays out. The cost is that a *permanent* shift stops registering after two weeks —
which is correct: by then it is the athlete's new normal, not an episode.

Same rules as everywhere else in this file: too few nights yields `null`, never a guess,
and **a night with no reading breaks a streak** rather than being skipped over — two
separate episodes must not be welded into one by a missing night.

#### The tiers

Evaluated top-down; the first match wins.

| Tier | Rule | Reading | Action |
|---|---|---|---|
| **重度警訊 Severe** ● | RHR < 35 bpm for 3 days running, and exercise HR will not lift | 副交感型 OTS | Stop high-intensity work now, seek a sports-medicine assessment |
| **異常反彈 Abnormal rebound** ★ | tonight is > 10 bpm above last night | Infection or inflammation | Pause training, watch temperature and symptoms |
| **中度警訊 Moderate** ▲ | RHR up 5–8 bpm on 5 consecutive days | Early sympathetic overtraining | 2–3 days complete rest, then active recovery |
| **輕度警訊 Mild** ▲ | RHR up 3–4 bpm on 3 consecutive days | Fatigue accumulating | Cut volume 20–30%, add an hour of sleep |
| **正常波動 Normal** ■ | nothing above tripped | Normal training adaptation | Keep the current plan |

Two details are ours, not the article's:

- **Normal is the residual**, not a band. The article defines 正常波動 as \|Δ7\| < 2 bpm,
  but it is the only tier left once the four warnings have had their turn, so *any* week
  that trips none of them lands here — drifted up 2–3 bpm without a consecutive-day run,
  or settled 3 bpm below baseline, alike. The warning tiers are all defined on consecutive
  days or on absolute bpm, and none of them catches a plain shift in the average. The panel
  prints Δ7 next to the tier for exactly this reason: **the tier says no rule fired, the
  number says whether the week is actually flat, and reading only the tier will lose that.**
- **Severe is only half-checkable here.** The sheet carries no workout HR, so only the
  RHR < 35 bpm half is evaluated. The panel says so; the exercise-HR half is a manual
  confirmation before acting on it.

A falling RHR gets no tier of its own: it is usually adaptation, and the one case where it
is not — a sustained drop under 35 bpm with flat exercise HR — is Severe's job.

**Rebound has no window in it at all** — no baseline, no 7-day average, no lookback. It is
`rhr[i] - rhr[i-1] > 10`: a single overnight step, measured against last night and nothing
else. Anything wider changes what it detects. A baseline-relative version cannot see a
rebound that plays out entirely above the baseline; an average-relative one smears the low
it should be measuring from; and a *lowest-of-the-last-N-nights* version silently accepts a
slow climb of several nights as though it were one jump, which is precisely the shape a
rebound is meant to be distinguished from.

"Last night" is the previous **calendar** day, strictly. If that night has no reading there
is no step to measure and no rebound is claimed — the same rule the streak counters follow,
and for the same reason: a gap must never be quietly closed up so two nights a week apart
are compared as though consecutive.

Severe likewise needs no history, being an absolute threshold. Both are therefore checked
*before* the gate that requires a baseline; rebound can fire on the second night of data.
Moderate and Mild wait for `rhrBase`; Normal additionally requires `rhr7`, because it
claims the *week* tripped nothing and so needs a week to say it of — a lone night in a
sparse week scores as *not scored* rather than as reassurance.

#### What is drawn

Three layers, coarsest first: the ±2 bpm normal band around the lagged baseline, the 7-day
average riding through it, then the nightly dots tiered by the table. Absolute bpm
throughout — the tiers are stated in bpm, so an SD axis would put the reading and its rule
in different units. The 7-day average is drawn as a **line**: it is a smoothed series, the
one thing the dots-not-lines rule allows.

The panel above the chart reports the tier as of **the most recent scored night**, which is
not always last night. It prints that date, and greys the tier out past 7 days — a stale
異常反彈 sitting in red as though it were tonight's would be the worst failure this chart
could have.

Watch days and "All (deviation)" mode are untouched: co-movement across three vitals needs
one unit-free scale, and bpm tiers cannot supply it.

### Sleep quality scale (shared)

**One** colour scale for both sleep charts. They sit side by side; a colour must mean the
same thing in each.

| Band | Score | Colour |
|---|---|---|
| Excellent | ≥ 90 | slate blue `#5f7d8c` |
| Good | 80 – 89 | sage green `#7f9d78` |
| Fair | 60 – 79 | gold `#bd9a4f` |
| Poor | < 60 | rose `#b3746e` |

`sleepQuality(quality, score)` prefers Garmin's own `Quality` label and falls back to the
score bands (Garmin's own cutoffs) when the column is absent — which the raster needs,
having no quality column of its own. No score and no label → grey `#9d9488`.

### Sleep Consistency — one bar = one night
One horizontal floating bar per night, bedtime → wake, on a clock axis running from 18:00
(`hrsSince18`, so an evening→morning night maps to a single monotonic 0–24 range).
Newest night on top. Median bedtime and median wake are drawn as dashed vertical rules.
Regularity is reported as the **standard deviation of bedtime in minutes** — aligned bar
edges mean a consistent schedule. Scope 30 / 60 / 90 d.

### Sleep Duration → Score
Scatter, x = duration (h), y = sleep score, colour = shared quality scale, one dataset per
band so the legend is interactive. The most recent night is drawn as a large hollow ring.

A **trail** connects the last `TRAIL_NIGHTS` (4) nights *in scope*, oldest → newest, as a
fifth dataset with `showLine:true`. Because the band datasets group by quality rather than
by date, consecutive nights land in different datasets and the recent trajectory is
invisible without it; the trail re-joins them so you can see which way duration and score
are moving together. Segment opacity ramps 0.28 → 0.72 toward the newest night, and the
line carries `order: 99` so it paints behind the dots (Chart.js draws its sorted metasets
back-to-front, so a higher `order` sits further back). Fewer than 2 in-scope nights → no
trail. Excluded from the legend and named in the header note instead, since a point-style
legend key would draw it as a dot.
Pearson **r** and the regression are computed on duration vs score and reported in the
header, with |r| bucketed as negligible (<0.2) / weak (<0.4) / moderate (<0.6) / strong.
Scope 30 / 60 / 90 / 180 / 365 d.

### Body Composition
Straight plots of the Biometrics tab: weight, body fat %, muscle mass, BMI, body water %,
visceral fat. Stat cards show the latest non-null reading per metric.
Plot one metric, or two at once: the first on the left axis, the second on the right. A third
pick drops the oldest; the last one can't be cleared. With two, the x-axis is every date either
was measured on, and a date missing one of them is a gap in that line, bridged — not a zero.

Scope 4 / 8 / 13 wk (default 8): only measurements dated on or after today minus the scope
are plotted, and the note gives the count and, per plotted metric, the change from the
first to the last measurement inside the scope. With nothing in scope the note says so and
the plot is empty. The stat cards ignore the scope — they always show the latest reading.

---

## Source data

Google Sheet, five tabs, read via the Sheets v4 REST API.

| Tab | Default range | Used for |
|---|---|---|
| Activities | `Activities!A1:L5000` | sessions, all Training-tab charts |
| Sleep | `Sleep!A1:V5000` | sleep map, HRV, vitals, both sleep charts |
| Biometrics | `Biometrics!A1:J3000` | body composition |
| TrainingLoad | `TrainingLoad!A1:G1300` | Garmin 7-Day Acute Load; VO₂ Max overlay and Recovery/Strained washes on both load charts |
| Meta | `Meta!A1:A2` | the *Updated* stamp in the tab bar |

**Activities columns** (name-mapped, configurable): Start Time, Distance (km), Elevation
Gain (m), Duration (min), Type. `Activity Name` is read if present, for 專項 categories.

**Sleep columns**: Date, Resting HR (bpm), Overnight HRV (ms), Total (min), Sleep Score,
Avg SpO₂, Avg Respiration *(all configurable)*; Quality, Sleep Start, Sleep End, Baseline
Low (ms), Baseline High (ms), 7d Avg (ms), HRV Status *(hardcoded header names)*.

**Biometrics columns** (all hardcoded): Date, Weight (kg), BMI, Body Fat %, Body Water %,
Muscle Mass (kg), Bone Mass (kg), Visceral Fat, Metabolic Age, Physique Rating.

**Meta**: one header, `Last Sync (UTC)`, over one ISO 8601 UTC timestamp
(`2026-10-21T02:01:33Z`) that the sync rewrites at the end of every run.

Lookup is by header name, case-insensitive, so column order in the sheet does not matter.
A missing column resolves to `-1` and yields `null` values rather than an error.

**TrainingLoad columns** (all hardcoded): Date, Acute Load, Chronic Load, Load Ratio,
Training Status, and VO₂ Max for the opt-in overlay only. Training Readiness is in the tab
but **not read**. See [PROGRESSION.md](PROGRESSION.md) for why VO₂max is shown only as raw
context and never fitted to.

> The `TrainingLoad` tab *upserts* rather than appending, because Garmin revises recent
> load figures for days afterwards. Anything reading it must expect rows to change, not
> just accumulate — the last week of Garmin 7-Day Acute Load can move without any new training.
> It also starts far later than Activities (2026-01 here, against 2024-01), so the chart
> covers a shorter window than the rest of the Training tab and **hides itself entirely**
> when the tab is absent rather than rendering an empty frame.
>
> Reading it does **not** make it the source for 7-Day Acute EP. That chart still
> computes its own ACWR from EP, so the model stays inspectable and trail elevation is
> weighted in. The two sit side by side deliberately: one model this repo can explain,
> one Garmin's, as an independent second opinion.
