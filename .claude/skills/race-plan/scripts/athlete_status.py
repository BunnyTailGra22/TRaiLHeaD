#!/usr/bin/env python3
"""Fitness & fatigue snapshot from the TRaiLHEAD Google Sheet (step 2 of race-plan).

    python athlete_status.py                       # auto-finds the TRaiLHeaD repo
    python athlete_status.py --weeks 16 --today 2026-11-24 --json status.json
    python athlete_status.py --cache /tmp/th-cache # reuse the raw sheet JSON

Reads the same sheet the dashboard reads through TRaiLHeaD's analysis/load_recovery.py
(public, referrer-restricted key). Prints a markdown report:
  1. Training habits — weekly km / run days / hours, session mix by run name
  2. Intensity split by each run's average HR (an estimate: averages hide intervals)
  3. Quality gaps — VO2max / race-pace sessions and strides in the window
  4. Recent big efforts (EP = km + climb/100) that still cost recovery
  5. Fatigue — last 7 nights vs a 30-night baseline (RHR, HRV, sleep), Garmin load
     ratio, readiness, VO2max — with flags at the plan's stop/adjust thresholds
"""
import argparse
import json
import os
import statistics as st
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta

CANDIDATES = [os.getcwd(), "/home/user/TRaiLHeaD", os.path.expanduser("~/Documents/Claude/Projects/TRaiLHEAD"),
              os.path.expanduser("~/TRaiLHeaD")]
# Run-name keywords. VO2max / race-pace work is what a short race needs most, so keep it apart.
VO2_KEYS = ("VO2", "INTERVAL", "ANAEROBIC", "X400", "X800", "X1K", "X 400", "X 1K", "TIME TRIAL", "測驗", "間歇")
THR_KEYS = ("THRESHOLD", "TEMPO", "PROGRESSIVE", "4-2-1", "CRUISE", "閾值", "節奏", "配速")


def find_repo(arg):
    for p in ([arg] if arg else []) + CANDIDATES:
        if p and os.path.exists(os.path.join(p, "analysis", "load_recovery.py")):
            return p
    sys.exit("TRaiLHeaD repo not found; pass --trailhead /path/to/TRaiLHeaD")


def classify(name, typ, mins, hr):
    u = (name or "").upper()
    if typ == "trail_running" or mins > 200:
        return "trail / mountain"
    if "劍" in (name or "") or "HILLY" in u or "HILL" in u:
        return "hilly"
    if any(k in u for k in VO2_KEYS):
        return "vo2max / race pace"
    if any(k in u for k in THR_KEYS):
        return "threshold / tempo"
    if "RECOVERY" in u or (hr and hr < 120):
        return "recovery"
    return "easy / base"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--trailhead")
    ap.add_argument("--weeks", type=int, default=16)
    ap.add_argument("--today", help="YYYY-MM-DD (default: today)")
    ap.add_argument("--easy-cap", type=int, default=140, help="easy HR cap in bpm (default 140)")
    ap.add_argument("--cache", help="directory to cache raw sheet JSON")
    ap.add_argument("--json", help="also write the numbers to this file")
    a = ap.parse_args()

    repo = find_repo(a.trailhead)
    sys.path.insert(0, os.path.join(repo, "analysis"))
    import load_recovery as L  # noqa: E402

    today = datetime.strptime(a.today, "%Y-%m-%d").date() if a.today else date.today()
    start = today - timedelta(days=7 * a.weeks)
    out = {"today": today.isoformat(), "window_start": start.isoformat()}

    # ---------------------------------------------------------------- activities
    idx, rows = L.table("Activities", a.cache)
    runs, cross, wk = [], Counter(), defaultdict(lambda: [0.0, 0, 0.0])
    for r in rows:
        dt = L.parse_date(r[idx["start time"]])
        if not dt or not (start <= dt.date() <= today):
            continue
        typ = r[idx["type"]] or ""
        mins = L.num(r[idx["duration (min)"]]) or 0
        if "run" not in typ:
            cross[typ] += 1
            continue
        km = L.num(r[idx["distance (km)"]]) or 0
        elev = L.num(r[idx["elevation gain (m)"]]) or 0
        hr = L.num(r[idx["avg hr"]])
        runs.append(dict(d=dt.date(), name=r[idx["name"]], typ=typ, km=km, mins=mins, hr=hr, elev=elev,
                         ep=km + elev / 100, pace=L.num(r[idx["pace (min/km)"]]),
                         cls=classify(r[idx["name"]], typ, mins, hr)))
        w = dt.date() - timedelta(days=dt.date().weekday())
        wk[w][0] += km; wk[w][1] += 1; wk[w][2] += mins / 60
    weeks = a.weeks
    tot_km = sum(x["km"] for x in runs)
    run_days = len({x["d"] for x in runs})
    mix = Counter(x["cls"] for x in runs)
    mix_km = defaultdict(float)
    for x in runs:
        mix_km[x["cls"]] += x["km"]
    timed = [(x["hr"], x["mins"]) for x in runs if x["hr"]]
    tmins = sum(m for _, m in timed) or 1
    easy_share = sum(m for h, m in timed if h < a.easy_cap) / tmins
    quality = [x for x in runs if x["cls"] in ("vo2max / race pace", "threshold / tempo")]
    vo2 = [x for x in runs if x["cls"] == "vo2max / race pace"]
    strides = [x for x in runs if "STRIDE" in (x["name"] or "").upper() or "加速跑" in (x["name"] or "")]
    recent = sorted([x for x in runs if x["d"] >= today - timedelta(days=21)], key=lambda x: -x["ep"])[:3]
    out["training"] = {
        "km_per_week": round(tot_km / weeks, 1), "run_days_per_week": round(run_days / weeks, 2),
        "last4_weeks": [{"week": k.isoformat(), "km": round(v[0], 1), "runs": v[1], "hours": round(v[2], 1)}
                        for k, v in sorted(wk.items())[-4:]],
        "mix": {k: {"runs": mix[k], "km": round(mix_km[k], 1)} for k in mix},
        "easy_time_share": round(easy_share, 2),
        "quality_sessions": [{"date": x["d"].isoformat(), "name": x["name"], "type": x["cls"]} for x in quality],
        "vo2max_sessions": len(vo2),
        "cross_training": dict(cross.most_common(6)),
        "recent_big_efforts": [{"date": x["d"].isoformat(), "name": x["name"], "km": x["km"], "climb_m": x["elev"],
                                "hours": round(x["mins"] / 60, 1)} for x in recent],
    }

    # ---------------------------------------------------------------- recovery
    si, sr = L.table("Sleep", a.cache)
    nights = []
    for r in sr:
        dt = L.parse_date((r[si["date"]] or "")[:10])
        if dt and dt.date() <= today:
            g = lambda k: L.num(r[si[k]]) if k in si else None  # noqa: E731
            nights.append(dict(d=dt.date(), rhr=g("resting hr (bpm)"), hrv=g("overnight hrv (ms)"),
                               score=g("sleep score"), mins=g("total (min)")))
    nights.sort(key=lambda n: n["d"], reverse=True)
    last7, base = nights[:7], nights[7:37]
    mean = lambda xs: round(st.mean(xs), 1) if xs else None  # noqa: E731
    bl = {k: mean([n[k] for n in base if n[k]]) for k in ("rhr", "hrv", "score", "mins")}
    out["recovery"] = {"baseline_30n": bl,
                       "last7": [{"date": n["d"].isoformat(), **{k: n[k] for k in ("rhr", "hrv", "score", "mins")}}
                                 for n in last7]}
    ti, tr = L.table("TrainingLoad", a.cache)
    load = []
    for r in tr:
        dt = L.parse_date(r[ti["date"]])
        if dt and dt.date() <= today:
            load.append(dict(d=dt.date(), acute=L.num(r[ti["acute load"]]), chronic=L.num(r[ti["chronic load"]]),
                             ratio=L.num(r[ti["load ratio"]]), status=r[ti["training status"]],
                             vo2=L.num(r[ti["vo₂ max"]]), ready=L.num(r[ti["training readiness"]])))
    load.sort(key=lambda x: x["d"], reverse=True)
    out["load"] = [{**x, "d": x["d"].isoformat()} for x in load[:7]]

    flags = []
    if load and load[0]["ratio"] and load[0]["ratio"] > 1.5:
        flags.append(f"Garmin load ratio {load[0]['ratio']} > 1.5 (spike)")
    if load and load[0]["ready"] is not None and load[0]["ready"] < 40:
        flags.append(f"training readiness {load[0]['ready']:.0f} < 40")
    if bl["rhr"] and last7 and last7[0]["rhr"] and last7[0]["rhr"] >= bl["rhr"] + 3:
        flags.append(f"resting HR {last7[0]['rhr']:.0f} >= baseline {bl['rhr']} + 3")
    if bl["hrv"] and last7 and last7[0]["hrv"] and last7[0]["hrv"] < bl["hrv"] * 0.85:
        flags.append(f"HRV {last7[0]['hrv']:.0f} < 85% of baseline {bl['hrv']}")
    if recent and recent[0]["ep"] > 30 and (today - recent[0]["d"]).days <= 10:
        flags.append(f"big effort {recent[0]['name']!r} {(today - recent[0]['d']).days} days ago "
                     f"({recent[0]['km']} km, +{recent[0]['elev']:.0f} m) — plan a recovery week first")
    out["fatigue_flags"] = flags

    # ---------------------------------------------------------------- report
    t = out["training"]
    print(f"# Athlete status {today} (last {weeks} weeks)\n")
    print(f"**Habits:** {t['km_per_week']} km/week on {t['run_days_per_week']} run days/week; "
          f"easy-HR (<{a.easy_cap}) share of run time ≈ {t['easy_time_share']:.0%} (estimate from average HR).")
    print("\n| Week | km | runs | h |\n|---|---|---|---|")
    for w in t["last4_weeks"]:
        print(f"| {w['week']} | {w['km']} | {w['runs']} | {w['hours']} |")
    print("\n| Session type (from run names) | runs | km |\n|---|---|---|")
    for k, v in sorted(t["mix"].items(), key=lambda kv: -kv[1]["km"]):
        print(f"| {k} | {v['runs']} | {v['km']} |")
    print(f"\n**Quality sessions:** {len(quality)} in {weeks} weeks, of which VO2max / race pace: {len(vo2)}"
          + (": " + "; ".join(f"{q['date']} {q['name']} ({q['type']})" for q in t["quality_sessions"][:8]) if quality else ""))
    print(f"**Strides logged by name:** {len(strides)}  ·  **Cross-training:** {t['cross_training']}")
    print("**Recent big efforts:** " + ("; ".join(f"{x['date']} {x['name']} {x['km']} km +{x['climb_m']:.0f} m "
                                                  f"{x['hours']} h" for x in t["recent_big_efforts"]) or "none"))
    print(f"\n**Recovery baseline (30 nights):** RHR {bl['rhr']} · HRV {bl['hrv']} · sleep score {bl['score']} · "
          f"{(bl['mins'] or 0) / 60:.1f} h")
    print("\n| Night | RHR | HRV | Score | Sleep h |\n|---|---|---|---|---|")
    for n in out["recovery"]["last7"]:
        print(f"| {n['date']} | {n['rhr']} | {n['hrv']} | {n['score']} | {(n['mins'] or 0) / 60:.1f} |")
    print("\n| Day | Acute | Chronic | Ratio | Status | VO2max | Readiness |\n|---|---|---|---|---|---|---|")
    for x in out["load"]:
        print(f"| {x['d']} | {x['acute']} | {x['chronic']} | {x['ratio']} | {x['status']} | {x['vo2']} | {x['ready']} |")
    print("\n**Fatigue flags:** " + ("; ".join(flags) if flags else "none"))
    if a.json:
        json.dump(out, open(a.json, "w"), ensure_ascii=False, indent=2, default=str)


if __name__ == "__main__":
    main()
