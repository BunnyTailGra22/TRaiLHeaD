#!/usr/bin/env python3
"""Goal time and training paces from a benchmark effort (step 1 of race-plan).

    python race_paces.py --race 5k --tt 3000 13:19             # time trial / recent race
    python race_paces.py --race 10k --cooper 2750              # 12-minute Cooper test distance (m)
    python race_paces.py --race 21.1k --tt 5000 22:53 --json paces.json

Method (estimates, say so to the user):
  * Riegel: T2 = T1 * (D2 / D1) ** 1.06 — race prediction, usually within ~1-3 %
    for races 3-4x the benchmark distance; less reliable further out.
  * Cooper VO2max = (d - 504.9) / 44.73 (Cooper 1968, young men; +-3 ml/kg/min).
  * Training paces are anchored on the 5K-equivalent pace P5:
        easy       P5 + 85..125 s/km      threshold (LT2 / MLSS)  P5 + 15..25 s/km
        VO2max     3K-equivalent pace + 2..7 s/km                  sharpening  P5 - 20..15 s/km
    These offsets reproduce Daniels-style zones closely enough for planning.
"""
import argparse
import json

DIST = {"1500": 1500, "1mile": 1609.344, "3k": 3000, "5k": 5000, "8k": 8000, "10k": 10000,
        "15k": 15000, "16.1k": 16093, "21.1k": 21097.5, "half": 21097.5, "42.2k": 42195, "marathon": 42195}


def dist(s):
    s = str(s).lower()
    if s in DIST:
        return DIST[s]
    return float(s[:-1]) * 1000 if s.endswith("k") else float(s)


def secs(t):
    v = 0.0
    for part in str(t).split(":"):
        v = v * 60 + float(part)
    return v


def hms(s, force_h=False):
    s = round(s)
    h, r = divmod(s, 3600)
    m, x = divmod(r, 60)
    return f"{h}:{m:02d}:{x:02d}" if (h or force_h) else f"{m}:{x:02d}"


def pace(sec_per_km):
    s = round(sec_per_km)
    return f"{s // 60}:{s % 60:02d}"


def riegel(t1, d1, d2, k=1.06):
    return t1 * (d2 / d1) ** k


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--race", required=True, help="race distance: 5k, 10k, 21.1k, 42.2k or metres")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--tt", nargs=2, metavar=("DIST", "TIME"), help="benchmark distance and time, e.g. 3000 13:19")
    g.add_argument("--cooper", type=float, metavar="METRES", help="distance covered in a 12-min Cooper test")
    p.add_argument("--json", help="also write the result to this JSON file")
    a = p.parse_args()

    race_d = dist(a.race)
    if a.cooper:
        bd, bt = a.cooper, 720.0
        vo2 = (a.cooper - 504.9) / 44.73
    else:
        bd, bt = dist(a.tt[0]), secs(a.tt[1])
        vo2 = None
    pred = riegel(bt, bd, race_d)
    rp = pred / (race_d / 1000)
    p5 = riegel(bt, bd, 5000) / 5
    p3 = riegel(bt, bd, 3000) / 3
    long_race = race_d > 21000

    zones = {
        "easy": (p5 + 85, p5 + 125),
        "long": (p5 + 85, p5 + 115),
        "threshold": (p5 + 15, p5 + 25),
        "vo2max": (p3 + 2, p3 + 7),
        "race_pace": (rp - 2, rp + 2),
        "sharpening": (p5 - 20, p5 - 15),
    }
    first_km_offset = 3 if race_d <= 10000 else 5
    res = {
        "benchmark": {"distance_m": bd, "time": hms(bt), "pace": pace(bt / (bd / 1000))},
        "race": {"distance_m": race_d, "predicted": hms(pred, long_race), "rp": pace(rp)},
        "goals": {"A": hms(pred * 0.995, long_race), "B": hms(pred, long_race),
                  "C_heat_or_off_day": hms(pred * 1.015, long_race)},
        "paces_per_km": {k: f"{pace(lo)}–{pace(hi)}" for k, (lo, hi) in zones.items()},
        "per_400m": {k: f"{hms(lo * 0.4)}–{hms(hi * 0.4)}" for k, (lo, hi) in zones.items()
                     if k in ("threshold", "vo2max", "race_pace", "sharpening")},
        "race_plan": {"first_km": pace(rp + first_km_offset), "middle": pace(rp),
                      "last_km": "all-out" if race_d <= 10000 else f"{pace(rp - 5)} or faster if strong"},
        "heat_adjust": "above 24 °C or very humid: add 5-10 s/km to every pace and use goal C",
    }
    if vo2 is not None:
        res["cooper_vo2max_estimate"] = round(vo2, 1)

    print(f"Benchmark {res['benchmark']['distance_m']:.0f} m in {res['benchmark']['time']} "
          f"({res['benchmark']['pace']}/km)")
    print(f"Predicted {a.race}: {res['race']['predicted']}  ->  race pace {res['race']['rp']}/km (Riegel, estimate)")
    print("Goals:", res["goals"])
    for k, v in res["paces_per_km"].items():
        extra = f"   400 m {res['per_400m'][k]}" if k in res["per_400m"] else ""
        print(f"  {k:<11} {v} /km{extra}")
    print("Race pacing:", res["race_plan"])
    if vo2 is not None:
        print(f"Cooper VO2max estimate: {vo2:.1f} ml/kg/min")
    if a.json:
        json.dump(res, open(a.json, "w"), ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
