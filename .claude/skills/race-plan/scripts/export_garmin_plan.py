#!/usr/bin/env python3
"""Export the structured workouts in a plan spec to garmin_google_sync's workouts/plan.json.

    python export_garmin_plan.py plan_spec.json > /path/to/garmin_google_sync/workouts/plan.json
    python export_garmin_plan.py plan_spec.json --from 2026-12-03 -o plan.json

Every calendar day that has a "garmin" block ({name, description, steps}) becomes
one workout entry. Step format (validated by garmin_google_sync's
`python push_workouts.py --validate-only`):

  {"type": "warmup|interval|recovery|rest|cooldown|other",
   one of "time": "m:ss" | "distance": "400m"/"1km" | "lap": true,
   optional "pace": ["5:00", "4:50"] (per km)  or  "hr": [110, 140],
   optional "note": "text shown on the watch"}
  repeats: {"repeat": n, "skip_last": true, "steps": [...]}
"""
import argparse
import json
import sys


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("spec")
    p.add_argument("--from", dest="since", help="only days on/after YYYY-MM-DD")
    p.add_argument("-o", "--output")
    a = p.parse_args()
    spec = json.load(open(a.spec, encoding="utf-8"))
    out = []
    for d in spec["calendar"]["days"]:
        g = d.get("garmin")
        if not g or (a.since and d["date"] < a.since):
            continue
        out.append({"date": d["date"], "name": g["name"], "description": g.get("description", ""),
                    "steps": g["steps"]})
    race = spec.get("race", {})
    plan = {"_comment": f"{race.get('name', 'Race')} on {race.get('date', '?')} — generated from a "
                        f"race-plan spec; edit the spec and re-export rather than editing by hand.",
            "workouts": out}
    text = json.dumps(plan, ensure_ascii=False, indent=2) + "\n"
    if a.output:
        open(a.output, "w", encoding="utf-8").write(text)
        print(f"{len(out)} workouts -> {a.output}", file=sys.stderr)
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
