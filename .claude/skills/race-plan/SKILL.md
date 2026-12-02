---
name: race-plan
description: Plan training for a target running race from the athlete's own Garmin data, render the day-by-day plan as a PNG, and push the workouts to Garmin Connect. Covers setting the race and goal pace from a benchmark (3K time trial, Cooper test, recent race FIT file), reading fitness and fatigue (weekly volume, session mix, VO2max/threshold gaps, load ratio, readiness, RHR/HRV vs baseline), periodising recovery → build → peak → taper, energy-system explanations, weekly plan-vs-actual reviews, and submitting structured workouts via garmin_google_sync. Use this whenever the user mentions an upcoming race (5K, 10K, half, marathon, trail), asks how to prepare or what to run this week, uploads a time-trial or race .fit file, wants paces or a training calendar/PNG, asks to review or refine the plan, or wants workouts on their Garmin watch — even if they don't say "plan".
---

# Race plan

Four steps, each ending at a checkpoint where the user confirms before you move on, then a weekly
loop. The athlete trains with a Garmin watch; their data lands in the TRaiLHEAD Google Sheet
(this repo's dashboard) via the `garmin_google_sync` job, which can also push workouts back.

```
1 Race & goal pace ─► 2 Strategy from fitness + fatigue ─► 3 Plan + PNG ─► 4 Push to Garmin
        ▲                                                                       │
        └────────── weekly: Garmin data → plan vs actual → adjust (2–4) ◄───────┘
```

**House style:** open with a 1–3 line conclusion; compare options in tables with one-line verdicts;
reply in the user's language (Traditional Chinese, Taiwan, with the English term in parentheses on
first use); label every personal number that isn't measured (HR zones, predicted paces, intensity
split) as an estimate and say how strong the evidence is; for safety topics give clear thresholds
and a backup option. Visuals follow the `2d-visual-design` skill — `render_plan_png.py` already does.

Scripts live in `scripts/` next to this file (run them from anywhere). First run in a fresh
container: `bash scripts/setup_fonts.sh` (CJK + mono fonts, matplotlib, garmin-fit-sdk).

## Step 1 — Set up the target race

1. Pin down race date, distance, course/heat, and the user's own goal if they have one. Count the
   weeks available; that decides how many build weeks fit (see `references/training_principles.md`).
2. Get a **benchmark**. Best: a recent all-out effort of 2–4× shorter than the race.
   - Uploaded activity `.fit` → copy it into its own new directory, then
     `python -I scripts/analyze_fit_activity.py <dir>/<file>.fit` (splits, HR, pacing errors).
   - No recent effort → schedule a **3K time trial** (or **12-min Cooper test** on a track) as the
     first fresh day after any recovery week; give a provisional pace range until then.
3. `python scripts/race_paces.py --race 5k --tt 3000 13:19` (or `--cooper 2750`, `--tt 10k 48:30`)
   → predicted time, race pace (RP), goals A/B/C, training paces per km and per 400 m, race pacing.
4. Note pacing lessons from the benchmark (e.g. a surge mid-way then a fade → cap the first km).

**Checkpoint 1:** goal time + RP + which benchmark (done or scheduled). Wait for agreement.

## Step 2 — Training strategy from fitness and fatigue

1. `python scripts/athlete_status.py` (auto-finds this repo; `--today` to pin the date) — habits,
   session mix by run name, VO2max vs threshold session counts, cross-training, recent big efforts,
   last 7 nights vs a 30-night baseline, Garmin load ratio / readiness / VO2max, fatigue flags.
   For deeper context read `docs/PROGRESSION.md` (personal 3–7 %/wk ramp band) and
   `docs/RECOVERY-PATTERN.md` (recovery cost of runs) in this repo.
2. Present a short **strategies table** (what they've been doing → evidence → what it means for
   this race), then **fitness** and **fatigue** status with flags.
3. Map gaps with the energy-system model (`references/energy_systems.md`): a strong aerobic base
   with few VO2max/strides sessions means the block should add intervals and strides, not volume.
4. Decide the phase sequence (recovery → benchmark → build/peak → taper) and weekly km targets.

**Checkpoint 2:** "Does this match how you see your training?" Wait before building the calendar.

## Step 3 — Workout & recovery plan + PNG

1. Write a plan spec JSON — copy `assets/plan_spec_example.json` (a complete real example) and
   edit: headline (the takeaway, with goal and RP), subtitle (update date, readiness, days to race),
   volume chart (actual weeks + planned weeks, `planned_from`), calendar days, energy-system table,
   stop/adjust rules, takeaway, source line.
   - Each day: `kind` = `base | lt2 | vo2 | strength | rest | race | past`, a short `tag`, up to two
     `detail` lines (~6 CJK characters each), `strides: true` for stride add-ons.
   - Each run day also gets a `garmin` block with structured steps (format in
     `references/garmin_push.md`) — this single spec drives both the PNG and the watch.
   - Respect the athlete's fixed rhythm and constraints (group runs, days without them, hikes).
2. `python scripts/render_plan_png.py plan_spec.json -o <scratchpad>/race_plan.png`, then **look at
   the PNG** (Read it) — nothing clipped, no overlapping labels, today highlighted — and send it
   with SendUserFile. A WARNING about content height means trim weeks, rows or rules.
3. When asked for details, give each quality session step by step in Garmin's layout (Warm Up /
   N Times · Skip Last Recovery / Run · target / Recover / Cool Down) with paces per km and per 400 m,
   HR expectations, RPE, success criteria and the heat/fatigue adjustments.
4. Explanations users have asked for before: energy systems per session, why threshold = MLSS pace,
   easy vs long run, Tempo vs Threshold naming — see `references/energy_systems.md`.

**Checkpoint 3:** iterate on the user's feedback (re-render each time) until they confirm.

## Step 4 — Submit workouts to Garmin Connect

Follow `references/garmin_push.md`. In short: export the spec's `garmin` blocks with
`scripts/export_garmin_plan.py` into `garmin_google_sync/workouts/plan.json` (add the repo with
`add_repo` if it isn't in the session), validate, commit on a branch, **dry-run against the real
account**, report the planned changes, and only after the user explicitly says go, open and merge
the PR (REST `gh api`). Merging triggers the apply run; report its counts and ask them to sync the
watch. If the log shows the expired-token warning, give them the token fix from that reference.

**Checkpoint 4:** explicit go-ahead for the PR/merge — every time, not once per conversation.

## Weekly loop

Each week (or when the user uploads a run): re-run `athlete_status.py`, compare plan vs actual per
day (done / skipped / harder / longer), check fatigue flags against the stop/adjust rules, then
update the spec (completed days → `"kind": "past"` with the actual in `detail`), re-render, and
re-push only the changed workouts (the push is idempotent; unchanged workouts are left alone).
If a key session lands on a flagged morning, swap it with the next easy day rather than dropping it.

## Things that went wrong before (avoid repeating)

- Judging a fuel cell by *share of energy* while the grid compares *per-minute rate* — pick one
  measure and say which (see `references/energy_systems.md`).
- Setting HR-zone targets on 20-second strides or on an all-out test — use No Target.
- Planning easy days with no HR cap: the athlete drifts to 145–150 bpm and doubles the duration.
- Forgetting that a long hike is load: no mountains / long hikes in the last ~10 days.
- Keeping deliverables only in the scratchpad — specs worth keeping go in the repo or to the user.
