# TRaiLHEAD — Design

The visual system covers the palette, how meaning is encoded, the chart grammar, layout and the responsive rules.

## System

**Visual Design Architecture (VDA) v1.2, data track 04A Color Blind** — from the
`2d-visual-design` skill. The palette has three roles, and every chart uses them the same
way:

| Role | Meaning | Light | Dark |
|---|---|---|---|
| **Data** | the reading: this year, the chosen model, the main metric | `#1170AA` | `#5FA2CE` |
| **Context** | what the reading is compared against: prior years, other models, references | `#57606C` · `#7B848F` | `#C8D0D9` · `#A3ACB9` |
| **Attention** | the one thing to notice: out of range, peak, warning | fill `#FC7D0B` · text `#C85200` | `#FC7D0B` |

Blue/orange is the pair that stays separable under every common colour-vision
deficiency. Grey does most of the work, so the blue and orange are what the eye lands on.
Orange appears only where something deserves attention; an in-range chart is blue and
grey.

Tokens live in `tokens/trailhead-tokens.json` and `tokens/trailhead-tokens.css`. These
files are **reference only**: neither is loaded at runtime. The live values are the CSS
custom properties in the `:root` block of `index.html`. If you change one, change both.

### Neutrals

| Token | Light | Dark | Use |
|---|---|---|---|
| `--text-primary` | `#2E333B` | `#E6E9ED` | headlines, body, values |
| `--text-secondary` | `#57606C` | `#A3ACB9` | every label, tick, note (`--muted`) |
| `--text-muted` | `#7B848F` | `#A3ACB9` | large text only: 3.8:1 on white fails for small text |
| `--text-faint` | `#A3ACB9` | `#A3ACB9` | disabled, decorative |
| `--border-grid` | `#C8D0D9` | `#57606C` | borders, gridlines, axis baseline |
| `--surface-page` | `#FFFFFF` | `#2E333B` | page and cards |
| `--surface-panel` | `#F4F6F8` | `#3A414B` | panels, tooltips, glossary |
| `--tile` | `#F4F6F8` | `#2E333B` + `--tile-border #57606C` | KPI and stat tiles |

Dark tiles sit on the page colour rather than the panel colour. On `#3A414B`, secondary
text measures 4.49:1, just under AA.

The component names the rest of the CSS uses (`--bg`, `--card`, `--card2`, `--border`,
`--text`, `--muted`, `--grid`, `--tip-bg`) are **aliases** of these tokens, so no
component holds a raw value. `--muted` maps to text-secondary, not text-muted, because it
labels small text everywhere.

### Dark theme

`html[data-theme="dark"]` redefines only the base tokens; every alias follows. The page
is charcoal `#2E333B`, never black. Data blue lifts to `#5FA2CE`, because `#1170AA` is
2.4:1 on charcoal. Orange text uses `#FC7D0B` directly, since it passes on dark. Context
greys invert so that strong context stays the lighter one. Ordinal ramps flip, so best
is darkest on light and lightest on dark.

Chart.js cannot read CSS variables. `TH()` reads them at render time,
`refreshPalette()` fills every colour table from them, and a theme flip re-runs the
renderers for the visible tab.

### Role assignments

| Where | Data (blue) | Context (grey) | Attention (orange) |
|---|---|---|---|
| Years (cumulative, seasonality, YoY) | latest year | previous `ctx-1` · older `ctx-2` | — |
| Monthly EP | trail | road `ctx-2` | peak month: outlined bar + orange total |
| Training Load ratio chart | EP, solid | Garmin `ctx-1` dashed · RQ `ctx-2` dotted | — |
| Load dots (all three models) | in range ● | not scored, band, chronic, references | under ▼ · over ▲ · past 1.5× ▲ with `--hi-text` edge |
| Load tiles / verdict | in-range value | — | out-of-range tile: orange border, value, glyph |
| HRV vs Resting HR | HRV 7-d mean, solid | RHR 7-d mean `ctx-1`, dashed | fatigue night: wash (+ HRV ▼ / RHR ▲ when the nightly dots are shown) |
| Body composition | first metric | second metric `ctx-1`, dashed | — |
| Weekly table | — | — | peak week: orange value + `peak` tag |

`yearColor(y)` keys colour to **recency**, not to a fixed year, so a new year needs no
edit.

### Status families

The old green/gold/rose/red families are gone. **Blue means "the state you want"** and
**orange means "attention"**, and severity grades by shape and by fill vs. text weight
(`--hi-fill` for marks, `--hi-text` for the stronger tier), not by adding more hues.

| Family | ● top / good | ■ middle | ▲ bottom / attention | No data |
|---|---|---|---|---|
| **Load zones** | in 0.8–1.2× · `--data` | — | under ▼ / over ▲ · `--hi-fill`; past 1.5× · `--hi-text` edge | `ctx-2` |
| **HRV Status** | Balanced · `--data` | Unbalanced · `--hi-fill` | Low / Poor · `--hi-text` | `ctx-2` |
| **Recovery Vitals** | Above baseline · `--series-5` | Within · `--data` | Off baseline · `--hi-text` | `ctx-2` |
| **RHR 7-day tracker** | Normal · `--data` | Mild · `--hi-fill` | Moderate / Severe / 異常反彈 · `--hi-text` | `ctx-2` |
| **Fatigue signal** | Clear · `--data` | one-sided · `--text` | Warning · `--hi-text` | — |
| **Sleep quality** | Excellent `#0B3A57` · Good `#1170AA` · Fair `#5FA2CE` (sequential blue ramp) | | Poor · `#FC7D0B` ▲ | `ctx-2` |

Sleep quality is ordinal, so it is a single-hue ramp: lightness carries the rank, and it
reads in greyscale. Poor leaves the ramp for orange because it is the tier to notice. On
dark, the ramp flips to `#E3EEF7 · #A3CCE9 · #5FA2CE`.

Categories with no ranking (專項 courses in the box plot) take `--cat-1..5` in VDA
categorical order: `#1170AA #FC7D0B #A3ACB9 #57606C #5FA2CE`.

### Washes and bands

| Token | Light | Use |
|---|---|---|
| `--band` | `rgba(163,172,185,.24)` | every reference band: 0.8–1.2× chronic, baselines |
| `--shade-recovery` | `rgba(17,112,170,.08)` | Garmin Recovery days, a quiet blue |
| `--shade-strained` | `rgba(252,125,11,.14)` | Garmin Strained days |
| `--shade-fatigue` | `rgba(252,125,11,.10)` | HRV ↓ + RHR ↑ nights |

Bands are grey and never coloured: the band is the yardstick, and the marks are the
data. The one coloured reference is the **spike line**, a thin dashed rule in
`--hi-text` at chronic × 1.5 (1.25px, dash 5/4). Nothing else marks where the attention
tier begins, and because it is thin and dashed it never reads as data.

## Encoding rules

**Colour is never the only carrier.** Every status is encoded twice, in colour and in
shape, so the reading survives greyscale and colour-vision deficiency.

- **Shape = position on the metric's own scale.** ● in range / top tier · ■ middle tier
  · ▲ over / bottom tier · ▼ under. The ▲/▼ direction says which side of the band a load
  dot is on. Under 0.8× (detraining) and over 1.2× (spike risk) mean opposite things.
- **Colour = desirability.** Blue is the state you want; orange is attention.
- **Line style = identity**, wherever lines share an axis: solid is the reading, dashed
  and dotted are context. The ratio chart (EP / Garmin / RQ), HRV vs RHR, and two-metric
  Body composition all separate without colour.
- **Glyphs in text** for the load zones: ✓ in range, ↑ over, ↓ under, ⚠ past 1.5×. The
  tile and verdict never rely on the orange alone.

The tracker's **★** for 異常反彈 stays: a rebound is an event, not a position on the
scale.

On **HRV vs Resting HR** the nightly dots (HRV ● · RHR ■) are **hidden by default**: the
two 7-day means and the fatigue washes carry the reading, and 112 dots on one plot were
noise. They are Chart.js legend entries, struck through until clicked; the choice is kept
in `_hrvRhrNightly`, so it survives scope changes and theme flips.

**Nightly series are dots, not lines.** A connecting line implies continuity the data does
not have. Lines are for continuous or smoothed series such as 7-day means, 30-day
medians, and EWMA curves. *Scoped exception:* the trail on Sleep duration → score joins
the last four nights, drawn in grey and faded oldest → newest, because neither axis is
time.

**Gaps are gaps.** Where a baseline cannot be computed, nothing is drawn
(`spanGaps:false`).

## Chart grammar

Two global Chart.js plugins enforce the VDA chart rules, so an individual chart cannot
drift from them.

**`_vdaGrammar`** (`beforeInit`, registered globally) rewrites each chart's options before
its first layout:

- **Category / time axis.** No gridlines, a baseline in `--border-grid`, and no tick
  marks. Whichever axis carries categories follows `indexAxis`.
- **Value axis.** Gridlines in `--border-grid` behind the data, no spine, no tick marks.
- **Type.** Ticks, axis titles and legends are 1rem. Value ticks use Roboto Mono;
  category ticks use the text font (`ticks.vdaText: true` opts a linear axis into
  text). Phones, and charts flagged `vdaDense`, drop one step to the 0.8rem floor and
  never to an in-between size.
- **Tooltip.** Panel fill, a 1px border, a 4px radius, `--text-primary` body, and
  numbers in mono.

The plugin edits chrome only. Anything that carries meaning — min/max, callbacks,
stacking — is left alone.

**`_endLabels`** (`afterDatasetsDraw`, global) gives each dataset with `endLabel` a
**direct label** at its last point, in the gutter right of the plot. The name is in the
text font and the value is in mono, both in the line's colour (`textSafe()`ed). Labels
nudge apart so they never overlap. Phones keep the name only. Wherever direct labels are
used, they replace the legend; on the cumulative and ratio charts there is no legend.
The ratio chart reserves its gutter (`ratioGutter()` → `$gutter`), and `alignLoadCharts`
levels the two load cards to that gutter rather than to 0.

**`_barTotals`** (per chart) writes each stacked bar's total above it in mono, with the
peak in `--hi-text`.

**`textSafe(c)`** swaps `#FC7D0B` for `--hi-text` wherever a mark colour becomes text.
Orange text is never `#FC7D0B` on white, because it measures 2.9:1.

### Takeaways

Every card leads with a **takeaway**, the conclusion written as a sentence (`.takeaway`,
1.2rem semibold). The old topic title drops beneath it as a 1rem secondary description.
Each tab opens with a **page headline** (1.833rem) and a subtitle (1.25rem) that are
built from the same numbers:

- **Training:** load zone across models, then latest-year EP vs. the previous year at
  the same date.
- **Recovery:** HRV vs. its 30-day median, then fatigue-warning nights in scope.

Takeaways are computed in their renderer (`setTakeaway(id, text)`). The headline
summary is collected in `_headline` and written by `renderHeadlines()`. An empty
takeaway hides itself (`:empty`), and the topic title then leads the card again, so a
chart with too little data never shows a false sentence.

| id | Sentence |
|---|---|
| `tk-cumul` | "2026 is 20% ahead of 2025 at this date — 2,332 vs 1,946 EP" |
| `tk-monthly` | trail share of the year, peak month |
| `tk-detail` | days in view outside 0.8–1.2× for the model shown, and how many past 1.5× |
| `tk-weeks` | biggest of the last 8 weeks |
| `tk-box` · `tk-season` | highest-median category · fastest season (needs ≥ 2 groups) |
| `tk-longrun` | count over 20 km, latest run |
| `tk-perf` | EP points per extra hour of sleep (only when \|r\| ≥ 0.2) |
| `tk-raster` | bedtime spread and median |
| `tk-hrvrhr` | fatigue-warning nights in scope |
| `tk-body` | change in the first metric over scope |

## Legends

Legends are a last resort, so the order of preference is:

1. **Direct labels** (`_endLabels`), used for the cumulative chart and the ratio chart.
2. **HTML `.shape-key`**, for per-point encodings that Chart.js cannot put in a legend:
   sleep consistency and the load key (band · spike line · Garmin washes).
3. **Chart.js legend**, only where a series toggle is useful: the model charts'
   optional overlays (chronic, VO₂ Max, HRV Status), Sleep duration → score, and HRV vs
   RHR (whose nightly dots start hidden). Its boxes are 8px with point style, in text-secondary.

Side-by-side legends must agree in colour, label and order. The sleep pair shares
Excellent → Good → Fair → Poor.

## Layout

`main` is a vertical stack of `.chart-card`s with **24px** gaps; pairs sit in a `.two-col`
grid (`1fr 1fr`, 24px). Each tab starts with a `.page-head` (headline + subtitle).

**Training tab.** Page head, Year-over-year summary tiles, then:
1. Cumulative EP | Monthly EP
2. Training load *(full width)*: a tile per model, the verdict line, and the ratio chart
3. Training load detail *(full width)*: 7-Day Acute EP · Garmin 7-Day Acute Load · RQ
   7-Day Acute 訓練指數, shown one at a time by tab
4. Recent 8 weeks, load summary *(full width)*: numbers in right-aligned mono, with the
   peak week tagged
5. Distribution by category | 專項訓練 seasonality
6. 專項訓練 long runs | Course heatmap (static PNG, light and dark renderings)

The two load cards behave as one. One scope (`#load-scope-pills`) drives both, and the
plots share one height (`#ratio-box`, `#rolling-box`, `#garminload-box`, `#rq-box`:
320px, then 280px at tablet and 240px at phone). Their left axes share one width
(`alignLoadAxis`), and their right edges are levelled to the ratio chart's label gutter
after every draw (`alignLoadCharts`). Pointing at a day on either chart marks it on the
other.

**Recovery tab.** Page head, then two paired rows:
1. Sleep duration → score | Sleep consistency
2. 心率變異度 vs. 安靜心率 (HRV vs resting HR) | Body composition

*Hidden:* HRV Status | Recovery Vitals stay in the markup with `display:none`. Their
renderers still run, because the Vitals grid feeds HRV vs RHR.

### Card anatomy

```
.chart-card            8px radius, 1px --border-grid, 24px padding
  .takeaway            the conclusion, 1.2rem / 600  (hidden when empty)
  .chart-header        topic title (1rem secondary under a takeaway) · key · note · pills
  .metric-pills        optional — switches what the chart plots
  .bio-stat-grid       optional — latest-value tiles
  .chart-box#id        fixed height in CSS; the canvas fills it
```

The chart height lives on the **wrapper**, with one CSS rule per id:

| id | Height (desktop) |
|---|---|
| `#cumul-box`, `#monthly-box`, `#box-box`, `#focus-box` | 320px |
| `#ratio-box`, `#rolling-box`, `#garminload-box`, `#rq-box` | 320px |
| `#perf-box`, `#raster-box` | 420px |
| `#hrvrhr-box` | 340px |
| `#body-box` | 320px |

### Controls

All chips are 4px-radius outlines in text-secondary. The **active** chip is a `--data`
fill with `--on-data` text, and it carries `aria-pressed` / `aria-selected` to match its
role.

- `.rpill` — **scope**: the time window shown. It never changes what is computed.
- `.mpill` — **metric**: which series the chart plots.
- `.pill` — year (Monthly EP) and metric on the cumulative chart.
- `.load-tab` — **model**, on the Training load detail card; arrow keys move between
  them.

An **ⓘ** beside a title opens the glossary panel (`.info-btn` + `.info-pop`). The load
glossary describes zones by shape (● ▲ ▼) and lines by style (solid, dashed, dotted),
not by colour name.

## Responsive

| Breakpoint | Behaviour |
|---|---|
| ≤ 1200px | stat grids inside a `.two-col` drop to 2×2; Long runs \| Course heatmap stacks |
| ≤ 900px | `.two-col` and `.grid-2x2` collapse to one column; all stat grids 2×2; summary tiles 2 across; chart heights reduced |
| ≤ 600px | `isPhone()`: chart type drops to the 0.8rem floor, end labels keep the name only, bar totals hide, load tiles stack, headline 1.5rem |

The summary grid's column count is set from JS as `--cols` (years + 1, at most 4) rather
than as an inline `grid-template-columns`, so the breakpoints can still override it.

## Typography

| Role | Size | Font |
|---|---|---|
| Page headline | 1.833rem / 700 | text |
| Page subtitle | 1.25rem | text, secondary |
| Card takeaway / panel title | 1.2rem / 600 | text |
| KPI value | 3rem / 700 (2.25rem phone) | mono |
| Stat value | 2.25rem / 700 | mono |
| Labels, ticks, legends, table, chips | 1rem | text; numbers mono |
| Source, data labels, floor | 0.8rem | text / mono |

Text uses the stack `"Segoe UI", Inter, "Noto Sans TC", system-ui`, and numbers use
`"Roboto Mono"`: KPIs, value ticks, tooltips, data labels and table figures
(`font-variant-numeric: tabular-nums`). Inter, Roboto Mono and Noto Sans TC load from
Google Fonts and fall back cleanly offline. Nothing is set below 0.8rem, and there is no
uppercase letter-spaced label style.

## Radii and spacing

Cards and tiles 8px · chips, buttons, inputs and tooltips 4px · swatches 2px. Spacing is
on a 4px grid: 4 / 8 / 12 / 16 / 24.

## Deviations from VDA

- **Sleep-quality ramp and status mapping** are proposals. VDA defines the roles, but not
  a mapping for a four-tier sleep score or the HRV/Vitals families.
- **`#5FA2CE` as a mark on white** (Vitals "above", the sleep Fair tier) measures 2.8:1.
  It is used only for filled marks that also carry a shape, never for text.
- **Course heatmap** is a static PNG made outside this system. Its viridis-style ramp is
  left as authored.

## Sample data

**Load sample data** (Config) fills every card except Garmin and RQ load, which are
never faked. Nights carry bed and wake times (bed ~22:00–23:40, later on Fri/Sat) and a
sleep score that rises with sleep length. A weekly weigh-in feeds Body composition, with
about one week in six skipped.
