# TRaiLHEAD — Design

The visual system: palette, how meaning is encoded, layout, and the responsive rules.

## Theme

**Morandi · modern minimalist**, visibility-tuned. Muted warm-greige surfaces, deepened
marks so they stay AA-legible against the light background, and categorical colours that
also separate in greyscale.

Tokens live in `tokens/trailhead-tokens.json` and `tokens/trailhead-tokens.css`. They are
**reference only** — neither file is loaded at runtime. The live values are the CSS custom
properties in the `:root` block of `index.html`. If you change one, change both.

### Base

| Token | Value | Use |
|---|---|---|
| `--bg` | `#e9e4dc` | page background, warm greige |
| `--card` | `#f9f6f1` | cards, nav, panels |
| `--card2` | `#ece6dd` | secondary fills, pill backgrounds |
| `--border` | `#dcd4c8` | hairline borders |
| `--text` | `#453f37` | primary text, ~10:1 on card |
| `--muted` | `#6f675c` | labels, axis ticks, ~5.6:1 — WCAG AA |

### Categorical

Years are spread on **lightness as well as hue**, so the cumulative chart still reads when
printed or seen by a colour-blind viewer: 2024 `#5f7d8c` (L≈120), 2025 `#8a9a5b` (L≈146),
2026 `#a5602a` (L≈107). Road/trail reuse the 2024/2025 pair.

Biometric series each own a hue: HRV mauve `#9c8196`, sleep powder-blue `#6f97a6`, SpO₂
sage `#7f9d78`, RHR dusty rose `#b3746e`, respiration slate `#7e8aa2`, weight ochre
`#b39555`. VO₂ Max, an opt-in overlay on the load charts, owns steel blue `--vo2`
`#4f7396` (dark `#8fb0d2`) — kept off the load palette's green, rose and grey so it never
reads as a status or a reference rule. RQ 7-Day Acute 訓練指數 is the third load chart and
uses the load palette unchanged: the same zone dots, grey band and dashed chronic overlay as
7-Day Acute EP, whose model and thresholds it shares.

On the **ratio chart** in the Training Load card the three models are lines, not dots, so
they need identities that are not zone colours. All three are **solid** (2.25px), each in
its own token: EP `--load-ep` `#453f37` (dark `#ece6dd`), Garmin `--load-garmin` blue
`#3f6f99` (dark `#7fa8d6`), RQ `--load-rq` plum `#b07aa6` (dark `#a8789f`). None is green,
orange or red, which on that chart would read as a zone. They step in lightness —
L≈26 / 42 / 54 light, 90 / 64 / 53 dark — so the three still separate in greyscale, and each
clears 3:1 on the card (light 9.7 / 4.9 / 3.2, dark 12.6 / 6.3 / 4.4). The key row and the
tooltip name every line, so colour is never the only signal.

**HRV vs Resting HR** has its own pair, by request: HRV green `--hrvrhr-hrv` `#6b8f5e`
(dark `#a3c79a`), RHR blue `--hrvrhr-rhr` `#3f6f99` (dark `#7fa8d6`). Both clear 3:1 on
the card (3.4:1 and 4.9:1 light), and the green is the lighter of the two in both themes,
so the pair also separates in greyscale — on top of solid vs dashed and ● vs ■.

### Dark theme

`html[data-theme="dark"]` redefines the same token names over a warm near-black
(`--bg #1c1a18`, `--card #26231f`) rather than neutral grey, so the Morandi hues keep their
character. The data colours are **lifted**, not reused: the light palette was deliberately
deepened for contrast on a pale card, which turns muddy on a dark one — `--trail` goes
`#8a9a5b` → `#a6b974`, `--muted` `#6f675c` → `#a79d91`.

Chart chrome is named as tokens (`--grid`, `--band`, `--tip-bg`, `--shade-recovery`,
`--shade-strained`) purely so the canvases can follow the theme; Chart.js cannot read CSS
variables, so `TH()` reads them at render time and the charts are redrawn on a flip.

### Status

Two status families, because they answer different questions.

**Load & sleep quality** — a graded scale where both ends are informative:
green `#7f9d78` · gold `#bd9a4f` · rose `#b3746e` · clay `#a5602a`.

**Load charts.** All three grade their dots by a ratio against chronic load, on the same three
zones: green 0.8–1.2 · orange `LOAD_ORANGE` `#c08552` under 0.8 or over 1.2 · red
`LOAD_RED` `#ab5a52` over 1.5 — the dashboard's existing orange and red, from HRV
Unbalanced and Low. 7-Day Acute EP and RQ score their own ratio and Garmin 7-Day Acute Load
scores Garmin's Load Ratio, but colours, dot size and wording are shared constants, so
the three read as one system. Green means "the state you want" on all, and warm colours
mean "attention":

| Role | Token | Colour |
|---|---|---|
| In range (0.8–1.2×) | `LOAD_IN` | green `#7f9d78` |
| Under 0.8× or over 1.2× | `LOAD_ORANGE` | orange `#c08552` |
| Over 1.5× | `LOAD_RED` | red `#ab5a52` |
| Reference line, band fill, not-scored dot | `LOAD_REF` | grey `#9d9488` |

The grey band is the same on all three: 0.8–1.2× chronic — exactly the green range — so
orange sits just outside it on either side and red further above it. (Until 2026-12 Garmin's
band ran 0.8–1.5×, so one grey band meant two things across the charts; it was matched once
the three were read side by side.) Orange above 1.2 and under 0.8 means opposite things — spike risk
and detraining. The tooltip names which, and the dot's
position against the band says it at a glance. Every dot in a view is one size
(`LOAD_DOT_R` 3, or 1.5 in the dense 1-year view);
green and orange share a lightness, so position against the band is what carries in / out
of range in greyscale and for colour-blind eyes. Keeping every reference line grey is what makes
it work: colour appears on the chart only where there is a reading to judge, never on the
rule doing the judging. The one exception is the **spike line**, a thin red dashed rule at
chronic × 1.5 (`LOAD_RED`, 1.25px, dash 5/4) on every load chart and the ratio chart:
with the band stopping at 1.2× nothing else marks where red begins, and it is dashed and
thin so it never reads as data.

**Training Load tiles.** A tile out of range takes a light tint of its zone colour
(orange 10%, red 12%), with its border at the same hue; the zone is also written out with
a glyph (✓ in range, ↑ over, ↓ under, ⚠ over 1.5×) in that colour, so the tint is never the
only signal. In-range tiles stay plain: only what needs attention is coloured.

> Grey doubles as "no data / not scored". On the load charts a grey *marker* means exactly
> that — a day with no chronic yet to score against — while grey as a continuous dashed
> rule or a band fill is the reference apparatus; the two never look alike.

All the load charts also shade Garmin's own **Recovery** `rgba(179,116,110,0.11)` and
**Strained** `rgba(143,63,56,0.16)` stretches as vertical washes behind the curves. They
sit far below the marker colours in weight deliberately: they are context for the reading,
not the reading. Strained is the darker of the two because it is the rarer and more serious
state — the same "darken rather than re-hue" move the recovery ramp makes for Poor.

**Recovery status** (HRV Status, Recovery Vitals) — a heat ramp where severity should read
before the legend does: green `#7f9d78` → orange `#c08552` → red `#ab5a52` → deep red
`#8f3f38`. Plus blue `#6f97a6` for "off baseline in the *better* direction" — noteworthy,
not a goal, and kept clearly distinct from green.

Grey `#9d9488` means "no data / not scored" in both families.

The two families share green: it always means "this is the state you want". The load
charts' out-of-band tiers now borrow the recovery ramp's orange and red as well, because
they are severity tiers too; gold, rose and clay remain the load/sleep quality scale's own.

## Encoding rules

**Colour is never the only carrier of meaning on the recovery charts.** Every status is
encoded twice — once in colour, once in marker shape — so the reading survives greyscale
and colour-blind vision. The two channels carry different things, and keeping them separate
is what makes the system work:

- **Shape = position on the metric's own scale.** ● top tier · ■ middle tier · ▲ bottom
  tier. Purely ordinal, no judgement.
- **Colour = desirability.** Green is always "the state you want"; the warm ramp is always
  "attention".

| | ● circle | ■ square | ▲ triangle |
|---|---|---|---|
| **HRV Status** | Balanced — green | Unbalanced — orange | Low / Poor — red |
| **Recovery Vitals** | Above baseline — blue | Within baseline — green | Off baseline — red |
| **RHR 7-day tracker** | Severe — deep red | Normal — green | Mild — orange · Moderate — red |

The tracker adds a **★** for 異常反彈. That is deliberate and narrow: a rebound is an *event*
— a jump off a low — not a position on the scale, so it cannot borrow an ordinal marker
without claiming to be one.

Note that green sits on ● in one chart and ■ in the other. That is not an inconsistency to
fix: HRV's scale is *balance-centric* (its top tier is the healthy one), while Vitals' is
*deviation-centric* (its middle tier is). Shape stays honest about scale position, colour
stays honest about desirability, and forcing either to bend would break the other.

The one place shape is *not* redundant is Recovery Vitals' "All (deviation)" mode, where
three metrics overlap: there colour identifies the metric and shape alone carries the
status.

On **HRV vs Resting HR** a fatigue-warning night is carried three ways: a vertical wash
(`--shade-fatigue`, a light rose like Garmin's Strained wash on the load charts — the only
one of the three keyed in the header), and both
nightly dots turning into the direction they moved — HRV ▼, RHR ▲ — at full colour and a
larger size. Ordinary nights are small translucent ● (HRV) and ■ (RHR), so the two series
also separate by shape, and their 7-day lines by solid vs dashed.

**Nightly series are dots, not lines.** A connecting line between nights implies a
continuity the data does not have. Lines are reserved for genuinely continuous or smoothed
series — 7-day averages, 30-day medians, EWMA curves.

*One scoped exception:* the **trail** on Sleep Duration → Score joins the last four nights
in date order. It is allowed because that chart's axes are duration and score — neither is
time — so the quality-band datasets scatter consecutive nights far apart and the recent
trajectory is otherwise unreadable. The line is the change; that is the whole point of it.
It stays honest by being strictly bounded: four nights, one chart, drawn behind the dots in
neutral grey, and faded oldest → newest (`segment.borderColor`) so direction reads without
an arrowhead. It is not a licence to connect nights anywhere else.

**Baseline bands are light warm grey** (`rgba(157,148,136,0.28)`), never coloured. The
band is context; the marks are the data. All three banded charts use the same fill so a
grey band always means "the range you are being judged against".

**Gaps are gaps.** Where a baseline cannot be computed, nothing is drawn
(`spanGaps:false`) — the chart never bridges a hole and never fabricates a band.

## Legends

Two idioms, kept visually consistent (both render as a coloured dot plus a label):

- **Chart.js legend** — used where series are real datasets and clicking to toggle them is
  useful (Sleep Duration → Score, the EP charts). Configured with `usePointStyle:true`.
- **HTML `.shape-key`** in the card header — used where the categories are per-point
  encodings inside a single dataset, which Chart.js cannot legend on its own: HRV Status,
  Recovery Vitals, Sleep Consistency. The three model charts deliberately have none: their
  dot zones and Garmin's washes live in the ⓘ panel and the tooltip, so the row above each
  plot holds only the HRV key while that overlay is on. The **ratio chart** is the
  exception the other way: Chart.js's point-style legend would draw its three lines as
  dots, so it has an HTML key with drawn line samples and no Chart.js legend.

Where two charts sit side by side, their legends must agree in **colour, label, and
order**. The sleep pair is the reference case: both use the shared quality scale in the
same Excellent → Good → Fair → Poor order.

## Layout

`main` is a vertical stack of `.chart-card`s. Pairs sit in a `.two-col` grid (`1fr 1fr`,
16px gap).

**Training tab** — Year-over-Year summary cards, then:
1. Cumulative EP | Monthly EP
2. Training Load *(full width)* — a tile per model, a verdict line, the ratio chart
3. Training Load detail *(full width)* — 7-Day Acute EP · Garmin 7-Day Acute Load ·
   RQ 7-Day Acute 訓練指數, one at a time by tab
4. Recent 8 Weeks — Load Summary *(full width)*
5. Distribution by Category | 專項訓練 Seasonality — EPH by season on the 劍 / 劍中劍 courses
6. 專項訓練 Long Runs | Course Heatmap, Slope % vs. EP — every >20 km 專項 session as a
   table, beside a static PNG of the route plan (not a canvas)

Row 6 is sized by the figure, not by a `.chart-box`: the square PNG sets the row height
and the Long Runs card stretches to match, its table scrolling inside a `.longrun-fill`
box that takes whatever height is left under the header. The Activity column absorbs the
width the other nine columns leave and ellipsizes the rest (full name on hover). At
1440px the table fits its half without scrolling sideways; narrower than that it scrolls
inside the card.

The three load models are three readings of the same thing — a ratio against your own
preparation — so rows 2–3 read them through that one number first. Row 2 answers "am I
overloaded?" without reading a chart: a tile per model (ratio, zone in words and a glyph,
acute and chronic, how fresh the source is), a verdict ("2 of 3 in range. ↑ Garmin over 1.2×
at 1.31×; no model past 1.5×."), then all three ratios on one axis — the only view where the
models can be compared, since their raw units (EP/wk, Garmin load, 訓練指數/wk) cannot.
Row 3 keeps each model's own chart in its own units, one at a time by tab, so the page
spends one chart's height on detail instead of three.

The two cards behave as one: one scope (`#load-scope-pills`) drives both, the two plots
share one height (`#ratio-box`, `#rolling-box`, `#garminload-box`, `#rq-box`: 300px, then
240px and 220px at the tablet and phone breakpoints), their left axes are one width
(`alignLoadAxis`), and their right edges are levelled after every draw (`alignLoadCharts`)
— so a date sits at the same x on both, including while a model chart shows its VO₂ axis.
Pointing at a day on either marks it on the other (dot, tooltip, dashed crosshair), matched
by date key. A model whose sheet is missing loses its tile, its ratio line and its tab;
the tiles reflow to two or one across.

**Recovery tab** — two paired rows:
1. Sleep Duration → Score | Sleep Consistency
2. 心率變異度 vs. 安靜心率 — HRV vs Resting HR | Body Composition. HRV vs Resting HR puts
   the two autonomic readings on one time axis, twin y-axes (HRV left, green, solid · RHR
   right, blue, dashed), fatigue-warning nights washed in `--shade-fatigue`. Body
   Composition (full width) — pick one or two metrics; two share the x-axis on twin
   y-axes, the second dashed with square points so the pair separates without colour

*Hidden:* HRV Status | Recovery Vitals. The row is still in the markup with
`display:none`, and its renderers still run (the Vitals daily grid also feeds HRV vs
Resting HR), so removing that one style brings both back as they were.

Rows are paired by kind: the two sleep charts together, the two
nightly-vs-baseline charts together.

### Card anatomy

```
.chart-card
  .chart-header      title (left) · shape key + note + scope pills (right, wraps)
  .metric-pills      optional — switches what the chart plots
  .bio-stat-grid     optional — 4 latest-value cards
  .chart-box#id      fixed height in CSS; the canvas fills it
```

Chart height lives on the **wrapper**, one CSS rule per id — a single source of truth, so
Chart.js manages only the bitmap and DPR. Paired cards get their heights tuned so the two
*plot areas* sit level, accounting for whatever else is stacked above them:

| id | Height | Note |
|---|---|---|
| `#perf-box`, `#raster-box` | 420px | row 1, matched |
| `#bio-box` | 330px | row 2 — taller, HRV has no metric-pill row |
| `#vitals-box` | 280px | row 2 — shorter, carries a metric-pill row |
| `#hrvrhr-box` | 320px | row 2 — taller, Body Composition stacks a metric-pill row under its scope pills |
| `#body-box` | 300px | row 2; both 260px tablet, 240px phone |

### Pills

- `.rpill` — **scope**. Changes the time window shown. Never changes what is computed:
  derived series are calculated over full history and sliced afterwards. The Training Load
  section has one set for both its cards, 4 wk · 8 wk · 13 wk · 1 year (28 / 56 / 91 / 365
  days); the Recovery charts
  keep 26 wk as their longest, and Body Composition offers 4 · 8 · 13 wk (default 8). Its
  stat cards stay on the latest reading whatever the scope; its note gives the change over
  the scope.
- `.mpill` — **metric**. Changes which series the chart plots.

On the three model charts the optional series — the chronic line (Chronic EP / Chronic Load / Chronic 訓練指數, grey
like every reference), VO₂ Max and HRV Status — are **Chart.js legend entries**, not pills:
the same show/hide as Acute and the Chronic band, hidden (struck through) by default, and
absent when their column has no data. The HRV key joins the shape-key row only while that
overlay is showing. Each chart keeps its own overlay state, and it survives tab switches.

- `.load-tab` — **model**. The tabs on the Training Load detail card pick which model's chart
  shows; only the shown one is drawn. Arrow keys move between them.

An **ⓘ** beside a chart title opens a glossary panel (`.info-btn` + `.info-pop`): hover on a
pointer device, tap or click to pin, Escape or a click elsewhere to close. It sits outside
`.section-title`, so PNG export still writes the bare title.

A pill row is for view state only. A parameter that defines what a metric *means* does not
get pills — Chronic EP's 28-day window is fixed for exactly this reason, and the section's
ⓘ names it so the constant stays visible. The Training Load section has one ⓘ for all
three models (`.info-pop-wide`, scrolls past 70vh): shared zones, band and spike line once,
then each model's own definition — the EP and Garmin ones in the owner's own words.

## Responsive

| Breakpoint | Behaviour |
|---|---|
| ≤ 1200px | stat grids **inside** a `.two-col` drop to 2×2 — 4 across in a half-width column crushes to ~110px per card; the Long Runs \| Course Heatmap row stacks, and the table goes back to a 440px cap |
| ≤ 900px | `.two-col` and `.grid-2x2` collapse to one column; all stat grids 2×2; chart heights reduced |
| ≤ 600px | `isPhone()` — smaller fonts, fewer axis ticks, legends move to the bottom, some point radii shrink; the Training Load tiles stack one per row and the model tabs wrap |

`isPhone()` is a JS-side breakpoint read at render time, not a media query, because it
changes Chart.js options rather than CSS. The resize handler only does a full re-render
when this breakpoint is actually crossed.

## Typography

System font stack throughout, including chart labels. 13px base. Section titles and stat
labels are 10px uppercase with `0.08em` letter-spacing in `--muted`. Stat figures are 22px
bold, summary figures 28px. Notes and axis ticks are 11px.

## Radii

Cards 14px · stat cards 8px · pills 20px · inputs 5px.
