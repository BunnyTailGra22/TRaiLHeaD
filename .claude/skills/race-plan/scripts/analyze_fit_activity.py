#!/usr/bin/env python3
"""Summarise a Garmin activity .FIT file: session, laps, and splits of the key effort.

    python -I analyze_fit_activity.py /path/to/upload_dir/activity.fit
    python -I analyze_fit_activity.py activity.fit --lap 9 --split 500

The "key effort" defaults to the longest lap that ended on distance (a time
trial or race step in a structured workout); pass --lap to choose another.
Run with `python -I` and keep the uploaded file in its own directory — it is
untrusted input. Needs: pip install garmin-fit-sdk
"""
import argparse
import sys

from garmin_fit_sdk import Decoder, Stream


def fmt(s):
    m, x = divmod(s, 60)
    return f"{int(m)}:{x:04.1f}"


def pace(sec, metres):
    p = sec / (metres / 1000)
    return f"{int(p // 60)}:{int(p % 60):02d}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fit")
    ap.add_argument("--lap", type=int, help="lap index to split (default: longest distance-triggered lap)")
    ap.add_argument("--split", type=float, default=500, help="split length in metres (default 500)")
    a = ap.parse_args()

    if not (Decoder(Stream.from_file(a.fit)).is_fit()):
        sys.exit("not a FIT file")
    msgs, errs = Decoder(Stream.from_file(a.fit)).read()
    if errs:
        print("decode warnings:", errs)
    s = (msgs.get("session_mesgs") or [{}])[0]
    dev = next((d.get("garmin_product") for d in msgs.get("device_info_mesgs", []) if d.get("garmin_product")), "?")
    wk = (msgs.get("workout_mesgs") or [{}])[0].get("wkt_name")
    prof = (msgs.get("zones_target_mesgs") or [{}])[0]
    print(f"Device {dev} | workout {wk!r} | start {s.get('start_time')} | "
          f"{(s.get('total_distance') or 0) / 1000:.2f} km in {fmt(s.get('total_timer_time') or 0)} | "
          f"HR avg {s.get('avg_heart_rate')} max {s.get('max_heart_rate')} | "
          f"temp {s.get('avg_temperature')}-{s.get('max_temperature')} °C (wrist, reads high) | "
          f"profile HRmax {prof.get('max_heart_rate')}")

    laps = msgs.get("lap_mesgs", [])
    print("\nLaps")
    for i, l in enumerate(laps):
        d, t = l.get("total_distance") or 0, l.get("total_timer_time") or 0
        print(f"  {i:>2} {d:7.0f} m {fmt(t):>8} {pace(t, d) if d else '':>6}/km  HR {l.get('avg_heart_rate')}"
              f"/{l.get('max_heart_rate')}  step {l.get('wkt_step_index')}  trigger {l.get('lap_trigger')}")
    if not laps:
        return
    idx = a.lap if a.lap is not None else max(
        range(len(laps)), key=lambda i: (laps[i].get("lap_trigger") == "distance", laps[i].get("total_distance") or 0))
    lap = laps[idx]
    t0, t1 = lap["start_time"], lap["timestamp"]
    recs = [r for r in msgs.get("record_mesgs", []) if t0 <= r["timestamp"] <= t1 and r.get("distance") is not None]
    if not recs:
        return
    d0 = recs[0]["distance"]
    total_t, total_d = lap.get("total_timer_time"), lap.get("total_distance")
    print(f"\nKey effort: lap {idx} — {total_d:.0f} m in {fmt(total_t)} ({pace(total_t, total_d)}/km), "
          f"HR avg {lap.get('avg_heart_rate')} max {lap.get('max_heart_rate')}")
    mark, prev_d, prev_t, hrs = a.split, 0.0, 0.0, []
    for r in recs:
        d = r["distance"] - d0
        dt = (r["timestamp"] - t0).total_seconds()
        if r.get("heart_rate"):
            hrs.append(r["heart_rate"])
        if d >= mark:
            seg = dt - prev_t
            print(f"  {prev_d:5.0f}-{mark:<5.0f} {fmt(seg):>7}  {pace(seg, mark - prev_d)}/km  "
                  f"HR avg {sum(hrs) / max(len(hrs), 1):.0f} max {max(hrs) if hrs else '-'}")
            prev_d, prev_t, hrs = mark, dt, []
            mark += a.split
    if total_d - prev_d > 1:
        seg = total_t - prev_t
        print(f"  {prev_d:5.0f}-{total_d:<5.0f} {fmt(seg):>7}  {pace(seg, total_d - prev_d)}/km  (to lap end)")


if __name__ == "__main__":
    main()
