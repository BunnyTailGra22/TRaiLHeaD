# Training principles for race plans

Use these when building and adjusting the plan. Each has an evidence label; say it when you
cite the rule to the user, and label personal numbers (HR, paces) as estimates.

## Periodisation for a 3–8 week block

| Phase | When | What | Volume |
|---|---|---|---|
| Recovery | After a race / big mountain day (EP > 30 within ~10 days), or fatigue flags | Easy only + strides from day 5–7 | 50–60 % of recent weeks |
| Benchmark | First fresh day after recovery | 3K time trial or 12-min Cooper test | — |
| Build / peak | Middle weeks | 1 VO2max/race-specific + 1 threshold session per week, 1 long run, rest easy | Ramp 3–7 %/week toward ~recent average |
| Taper | Last 7–10 days | Keep intensity (short reps at RP or faster), cut volume | −40–60 % over the taper |
| Race week | Last 3 days | 20' easy + 4 strides, rest / 15' jog, race | — |

- **Ramp 3–7 %/week** — this athlete's own best-tolerated band (TRaiLHeaD `docs/PROGRESSION.md`:
  lowest watch-day rate and best RHR). Personal evidence, n = 1 episode; a planning target, not a dial.
- **Taper: cut volume 40–60 %, keep intensity** — strong (Bosquet et al. 2007 meta-analysis).
- **Mostly easy (~80 %)** — moderate (Seiler's intensity-distribution work).
- **Recovery after a hard run is mostly a one-night event for this athlete** (`docs/RECOVERY-PATTERN.md`),
  but that is single runs; back-to-back ultras need days, not nights. Start with a recovery week.
- **No mountains / long hikes in the last ~10 days** — long time on feet costs recovery even at low HR.

## Session menu (paces come from `race_paces.py`)

| Session | Typical main set | Energy system | Purpose |
|---|---|---|---|
| Easy | 30–60' HR < easy cap | Aerobic base | Mitochondria, capillaries, recovery |
| Long | 75–120' HR < easy cap | Aerobic base + durability | Glycogen storage, tendons, late-run durability |
| Threshold | 2×10', 3×8', 12×400 r30s, 20–25' continuous @ threshold | Aerobic ceiling (LT2 / MLSS) | Raise MLSS pace |
| VO2max | 5×1K r2', 6×800 r90" @ 3K pace | VO2max + glycolytic | Raise VO2max |
| Race pace | 3×1K r2' @ RP (taper), 3×1.6K | Race-specific | Rehearse rhythm |
| Sharpening | 8×400 r90" @ 1500 m pace | VO2max / neuromuscular | Turnover in the taper |
| Strides | 4–6 × 20" fast-relaxed / 60" jog after easy runs | ATP-PC + neuromuscular | Running economy |
| Strength | 30': split squat, single-leg RDL, calf raise, side plank, dead bug | — | 2×/week; last heavy session ≥ 7–10 days out |

Easy cap: start from the athlete's Garmin HRmax (profile) — ~80 % HRmax, cross-checked against
their usual easy runs' average HR. For this athlete: HRmax 176 → cap 140.

## Stop / adjust rules (put them on the PNG)

| Signal | Action |
|---|---|
| Chest pain, dizziness, unusual breathlessness | Stop immediately; seek medical care |
| Morning RHR ≥ baseline + 3 (this athlete: ≥ 50), HRV < ~85 % of baseline (< 40), or readiness < 40 | Easy or rest that day; move key session / test 1–2 days |
| Pain that changes the stride or worsens during the run | Stop; 2–3 days off running; point bone tenderness → doctor (stress fracture) |
| Fever, chest congestion, body aches ("below the neck") | No training; fever on race day → don't race |
| Above 24 °C or very humid | +5–10 s/km on every pace; use goal C |
| Missed > 5 days | Don't make up sessions; keep the taper; slow goal 5–10 s/km |

## Race-day essentials

- Warm-up 10–15' easy + drills + 3–4 strides, finish ~10' before the gun.
- Pace: even or slight negative split; first km ≤ 2–3 % faster than RP is the usual mistake —
  plan first km at RP + 3 s (5K/10K) or + 5 s (longer).
- Caffeine 3 mg/kg ~60' before, only if practised (ISSN position stand — strong).
- No carb-loading needed for ≤ 10K (strong); nothing new on race day.
- The most important sleep is two nights before.

## Weekly review checklist

1. Run `athlete_status.py` and compare each past day with the plan: done / skipped / harder / longer.
2. Easy days above the cap or much longer than planned → add a rule line, don't punish with less rest.
3. Fatigue flags on a key-session morning → swap with the next easy day.
4. Re-render the PNG with completed days as `"kind": "past"` and the actual in `detail`.
5. Re-export and push the Garmin plan only after the user confirms the changes.
