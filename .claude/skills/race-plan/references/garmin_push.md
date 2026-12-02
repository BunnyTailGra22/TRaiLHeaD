# Submitting workouts to Garmin Connect (step 4)

The push lives in the **garmin_google_sync** repo (`BunnyTailGra22/garmin_google_sync`):

| File | Role |
|---|---|
| `workouts/plan.json` | The workouts to push — generate it with `scripts/export_garmin_plan.py` |
| `push_workouts.py` | `--validate-only` · dry run (default) · `--apply` · `--prune` |
| `garmin/workouts.py` | Plan → Garmin workout JSON; idempotent create / replace / schedule / prune |
| `.github/workflows/push_workouts.yml` | Push to `main` touching the plan → `--apply --prune`; manual dispatch → dry run unless *apply* |

## Procedure

1. Export: `python scripts/export_garmin_plan.py plan_spec.json --from <today> -o <sync>/workouts/plan.json`
2. Validate locally: `cd <sync> && python push_workouts.py --validate-only`
3. Commit on a new branch and push it.
4. **Dry run against the real account before merging:**
   `gh api -X POST repos/BunnyTailGra22/garmin_google_sync/actions/workflows/push_workouts.yml/dispatches -f ref=<branch> -F 'inputs[apply]=false' -F 'inputs[prune]=true'`
   then read the run log (`gh api .../actions/runs?branch=<branch>` → jobs → logs) and report the
   planned `created / replaced / unchanged / scheduled / deleted` counts and any surprises.
5. **Ask the user to confirm**, naming what will change in their Garmin calendar. Opening and merging
   the PR is outward-facing; an approval for an earlier PR does not carry over. GitHub GraphQL is
   refused in this environment, so use REST: `gh api -X POST repos/<o>/<r>/pulls ...` and
   `gh api -X PUT repos/<o>/<r>/pulls/<n>/merge -f merge_method=merge`.
6. Merging triggers the apply run. Wait for it (background poll of `actions/runs?head_sha=<merge sha>`)
   and report the final counts. Ask the user to sync the watch and spot-check one workout.

## Plan step format

```json
{"date": "2026-12-05", "name": "Threshold 2x10", "description": "WU 15' + 4 strides; 2x10' @4:50-5:00; CD 10'",
 "steps": [
   {"type": "warmup", "time": "15:00", "hr": [110, 140]},
   {"repeat": 4, "skip_last": false, "steps": [
      {"type": "interval", "time": "0:20", "note": "Stride: fast but relaxed"},
      {"type": "recovery", "time": "1:00"}]},
   {"repeat": 2, "skip_last": true, "steps": [
      {"type": "interval", "time": "10:00", "pace": ["5:00", "4:50"]},
      {"type": "recovery", "time": "2:00"}]},
   {"type": "cooldown", "time": "10:00"}]}
```

- End each step with exactly one of `time` ("m:ss"), `distance` ("400m", "1km") or `"lap": true`.
- Targets: `pace` range per km (any order) for tempo/threshold/VO2/RP reps; `hr` range for easy and
  warm-ups; **no target** for strides (HR can't respond in 20 s) and for all-out tests or the last km.
- Race: warm-up, strides, a `rest` step with `"lap": true` ("press LAP at the gun"), then km-split
  steps with pace ranges, last km no target, cool-down on lap.
- Names stay plain (e.g. `Threshold 2x10`); the date goes into a hidden
  `[trailhead-plan <date> <hash>]` marker. Workouts are matched on (date, name), so the same name can
  be used on several dates. Unmarked (hand-made) workouts and past dates are never touched.

## Known issue: expired GARMIN_TOKEN

If the run log says `Cached Garmin token invalid/expired (Failed to retrieve social profile).
Falling back to password login`, the `GARMIN_TOKEN` secret predates garminconnect 0.3.x (old garth
format is no longer accepted). Logins still work via the password secrets but get rate-limited (429).
Fix on the user's Mac — they type the password in their own terminal, never in chat:

```bash
cd ~/Documents/garmin_google_sync && git pull && pip install -U "garminconnect>=0.3.2" && rm -rf ~/.garminconnect
python -c "import getpass; from auth.garmin_auth import get_garmin_client; get_garmin_client('$HOME/.garminconnect', input('Garmin email: '), getpass.getpass('Password: '))"
base64 -i ~/.garminconnect/garmin_tokens.json | gh secret set GARMIN_TOKEN --repo BunnyTailGra22/garmin_google_sync
```

Verify with a dry-run dispatch: the log should say `Garmin login successful using cached token`.

## Fallbacks when the push isn't available

- **FIT files over USB:** build workout `.fit` files with `fit-tool` and copy them to the watch's
  `GARMIN/NewFiles` folder (watch only, not the Connect calendar).
- **Manual entry:** write each workout in Garmin's step layout (Warm Up / N Times with Skip Last
  Recovery / Run / Recover / Cool Down) for the user to build in the Connect workout editor.
- Garmin Connect has **no native workout import** on the web (only activities and courses).
