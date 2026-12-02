#!/usr/bin/env python3
"""Render a race training plan as a 9:16 PNG (2160 x 3840) from a JSON spec.

    python render_plan_png.py plan_spec.json            # writes spec["output"]
    python render_plan_png.py plan_spec.json -o out.png

Layout (top to bottom): headline + subtitle, weekly-volume bar chart (actual vs
planned), day-by-day calendar coloured by energy system, energy-system key
table, stop/adjust rules, takeaway + source. See assets/plan_spec_example.json
for every field. Colours follow the 2d-visual-design tokens (Color Blind track,
proposed sequential blue ramp for intensity, one orange focus = race day).

Calendar day "kind": base | lt2 | vo2 | strength | rest | race | past
  base/lt2/vo2 = energy-system fill (light -> dark), strength/rest = white,
  race = orange, past = dashed outline (completed day, show the actual in detail).
  "strides": true adds a dark ATP-PC stripe on the right edge.
"""
import argparse
import json
import sys
from datetime import date, datetime, timedelta

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
from matplotlib import font_manager as fm

T = dict(text="#2E333B", text2="#57606C", muted="#7B848F", faint="#A3ACB9",
         grid="#C8D0D9", page="#FFFFFF", panel="#F4F6F8",
         focus_fill="#FC7D0B", focus_text="#C85200", white="#FFFFFF")
SYS = {
    "base": dict(fill="#E3EEF7", ink=T["text"], sub=T["text2"]),   # aerobic base (easy, long)
    "lt2":  dict(fill="#A3CCE9", ink=T["text"], sub=T["text"]),    # aerobic ceiling (threshold)
    "vo2":  dict(fill="#1170AA", ink=T["white"], sub=T["white"]),  # VO2max + glycolytic
    "pc":   dict(fill="#0B3A57", ink=T["white"], sub=T["white"]),  # ATP-PC / neuromuscular (strides)
}
FS = dict(headline=22, subtitle=15, title=14.4, label=12, source=9.6)
WEEKDAYS = {"zh": ["週一", "週二", "週三", "週四", "週五", "週六", "週日"],
            "en": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]}


def fonts():
    have = {f.name for f in fm.fontManager.ttflist}
    text = [f for f in ["Inter", "Noto Sans CJK TC"] if f in have] or ["DejaVu Sans"]
    mono = [f for f in ["Roboto Mono", "Noto Sans Mono CJK TC"] if f in have] or ["DejaVu Sans Mono"]
    if "Noto Sans CJK TC" not in have:
        print("WARNING: Noto Sans CJK TC missing; Chinese will render as boxes. Run scripts/setup_fonts.sh",
              file=sys.stderr)
    return text, mono


def render(spec, out):
    TEXT, MONO = fonts()
    plt.rcParams.update({
        "font.family": TEXT, "font.size": 12, "text.color": T["text"],
        "axes.labelcolor": T["text2"], "xtick.color": T["muted"], "ytick.color": T["muted"],
        "axes.edgecolor": T["grid"], "grid.color": T["grid"],
        "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
        "figure.facecolor": T["page"], "axes.facecolor": T["page"],
    })
    W, H, M = 9, 16, 0.35
    fig = plt.figure(figsize=(W, H), dpi=240)
    cv = fig.add_axes([0, 0, 1, 1]); cv.set_xlim(0, W); cv.set_ylim(0, H); cv.axis("off")
    Y = lambda t: H - t

    def card(x, top, w, h, fc=T["panel"], ec="none", lw=0, r=0.08, ls="-", z=1):
        cv.add_patch(FancyBboxPatch((x, Y(top + h)), w, h, boxstyle=f"round,pad=0,rounding_size={r}",
                                    fc=fc, ec=ec, lw=lw, ls=ls, zorder=z))

    def txt(x, top, s, size=12, color=None, weight="normal", fam=None, ha="left", va="top", z=4):
        return cv.text(x, Y(top), s, fontsize=size, color=color or T["text"], weight=weight,
                       family=fam or TEXT, ha=ha, va=va, zorder=z, linespacing=1.4)

    lang = spec.get("lang", "zh")[:2]

    # ------------------------------------------------------------ header
    txt(M, 0.42, spec["headline"], FS["headline"], weight="bold")
    txt(M, 0.98, spec.get("subtitle", ""), FS["subtitle"], T["text2"])

    # ------------------------------------------------------------ weekly volume
    vol = spec["volume"]
    ctop, ch = 1.52, 2.12
    card(M, ctop, W - 2 * M, ch)
    txt(M + 0.2, ctop + 0.18, vol["title"], FS["title"], weight="semibold")
    txt(M + 0.2, ctop + 0.5, vol.get("note", ""), 12, T["text2"])
    km, weeks, labels = vol["km"], vol["weeks"], vol["labels"]
    first_plan = vol["planned_from"]          # index of the first planned (not actual) week
    plan = [i >= first_plan for i in range(len(km))]
    top_y = max(km) * 1.42
    ax_l, ax_r, ax_t, ax_b = M + 0.62, W - M - 0.25, ctop + 0.86, ctop + ch - 0.58
    ax = fig.add_axes([ax_l / W, Y(ax_b) / H, (ax_r - ax_l) / W, (ax_b - ax_t) / H])
    ax.set_facecolor(T["panel"])
    ax.bar(range(len(km)), km, color=[T["text2"] if p else T["grid"] for p in plan], width=0.62, zorder=2)
    for i, v in enumerate(km):
        ax.text(i, v + top_y * 0.02, f"~{v:.0f}" if plan[i] else f"{v:.1f}", ha="center", va="bottom",
                fontsize=12, family=MONO, weight="medium", color=T["text"] if plan[i] else T["text2"])
    if 0 < first_plan < len(km):
        ax.axvline(first_plan - 0.5, color=T["text2"], lw=1, ls=(0, (3, 3)), zorder=1)
        ax.text(first_plan - 0.58, top_y * 0.99, vol.get("today_label", "今天" if lang == "zh" else "Today"),
                fontsize=12, color=T["text"], va="top", ha="right")
    step = 30 if top_y > 60 else (20 if top_y > 30 else 10)
    ax.set_ylim(0, top_y); ax.set_yticks(list(range(0, int(top_y), step)))
    ax.set_xticks(range(len(km)))
    ax.set_xticklabels([f"{w}\n{p}" for w, p in zip(weeks, labels)], linespacing=1.3)
    ax.grid(axis="y", lw=0.8, zorder=0); ax.set_axisbelow(True); ax.tick_params(length=0)
    ax.spines["bottom"].set_color(T["grid"])
    for t in ax.get_yticklabels():
        t.set_fontfamily(MONO)
    ax.set_ylabel("km", fontsize=12, color=T["text2"])
    for t, p in zip(ax.get_xticklabels(), plan):
        t.set_color(T["text2"] if p else T["muted"])

    # ------------------------------------------------------------ calendar
    cal = spec["calendar"]
    by_date = {d["date"]: d for d in cal["days"]}
    start = datetime.strptime(cal["start"], "%Y-%m-%d").date()
    start -= timedelta(days=start.weekday())                       # align to Monday
    last = max(datetime.strptime(d, "%Y-%m-%d").date() for d in by_date)
    n_weeks = (last - start).days // 7 + 1
    today = cal.get("today")
    ktop = ctop + ch + 0.13
    txt(M + 0.2, ktop + 0.18, cal["title"], FS["title"], weight="semibold")
    txt(M + 0.2, ktop + 0.5, cal.get("note", ""), 12, T["text2"])
    gx = 0.05; cw = (W - 2 * M - 0.3 - 6 * gx) / 7; x0 = M + 0.15
    hdr_top = ktop + 0.88
    rh, gy = 1.12, 0.05; r0 = hdr_top + 0.32
    kh = (r0 + n_weeks * (rh + gy) + 0.1) - ktop
    card(M, ktop, W - 2 * M, kh)
    for j, d in enumerate(WEEKDAYS.get(lang, WEEKDAYS["en"])):
        txt(x0 + j * (cw + gx) + cw / 2, hdr_top, d, 12, T["text2"], ha="center")
    after_label_done = False
    for k in range(n_weeks * 7):
        day = start + timedelta(days=k)
        i, j = divmod(k, 7)
        x = x0 + j * (cw + gx); top = r0 + i * (rh + gy)
        iso = day.isoformat()
        d = by_date.get(iso)
        if d is None:
            card(x, top, cw, rh, fc="none", ec=T["grid"], lw=0.8, r=0.04, ls=(0, (2, 2)), z=2)
            if day > last and not after_label_done and cal.get("after_race_label"):
                for n, line in enumerate(cal["after_race_label"].split("\n")):
                    txt(x + 0.1, top + 0.1 + n * 0.25, line, 12, T["text2"])
                after_label_done = True
            continue
        kind = d.get("kind", "rest")
        ec, lw, ls = "none", 0, "-"
        if kind in SYS:
            fc, ink, sub = SYS[kind]["fill"], SYS[kind]["ink"], SYS[kind]["sub"]
        elif kind == "race":
            fc, ink, sub = T["focus_fill"], T["text"], T["text"]
        elif kind == "past":
            fc, ink, sub, ec, lw, ls = "none", T["text2"], T["text2"], T["grid"], 0.8, (0, (2, 2))
        else:                                                      # rest / strength
            fc, ink, sub = T["page"], T["text2"], T["text2"]
        if iso == today:
            ec, lw, ls = T["text"], 2.0, "-"
        card(x, top, cw, rh, fc=fc, ec=ec, lw=lw, r=0.04, ls=ls, z=2)
        if d.get("strides"):
            cv.add_patch(Rectangle((x + cw - 0.09, Y(top + rh) + 0.06), 0.06, rh - 0.12,
                                   fc=SYS["pc"]["fill"], ec="none", zorder=3))
        colored = kind in SYS or kind == "race"
        txt(x + 0.1, top + 0.09, f"{day.month}/{day.day}", 12, sub if colored else T["text2"], fam=MONO)
        if iso == today:
            txt(x + cw - 0.07, top + 0.09, "今天" if lang == "zh" else "Today", 12, T["text"],
                weight="bold", ha="right")
        elif kind == "past":
            txt(x + cw - 0.07, top + 0.09, "實際" if lang == "zh" else "Done", 12, T["text2"], ha="right")
        txt(x + 0.1, top + 0.34, d.get("tag", ""), 12, ink, weight="bold")
        for n, line in enumerate((d.get("detail") or "").split("\n")[:2]):
            if line:
                txt(x + 0.1, top + 0.6 + n * 0.25, line, 12, sub if colored else T["text"])

    # ------------------------------------------------------------ energy-system key
    et = spec.get("energy_table")
    etop = ktop + kh + 0.13
    eh = 0
    if et:
        rows = et["rows"]
        cols = [0.0, 0.42, 2.0, 3.45, 4.3, 5.5, 7.0]
        heads = et.get("headers", ["", "能量系統", "課表", "心率*", "配速*", "練到什麼", "過去 16 週"])
        eh = 0.52 + 0.3 + len(rows) * 0.31 + (0.36 if et.get("footnote") else 0.12)
        card(M, etop, W - 2 * M, eh)
        txt(M + 0.2, etop + 0.18, et["title"], FS["title"], weight="semibold")
        ex = M + 0.2; hy = etop + 0.56
        for c, h in zip(cols, heads):
            if h:
                txt(ex + c, hy, h, 12, T["text2"])
        for i, r in enumerate(rows):
            ry = hy + 0.32 + i * 0.31
            card(ex, ry - 0.03, 0.3, 0.26, fc=SYS[r["key"]]["fill"],
                 ec=T["text2"] if r["key"] == "base" else "none", lw=0.6, r=0.03, z=2)
            txt(ex + cols[1], ry, r["name"], 12, T["text"], weight="bold")
            txt(ex + cols[2], ry, r["sessions"], 12, T["text"])
            txt(ex + cols[3], ry, r["hr"], 12, T["text"], fam=MONO if r["hr"][:1] in "<0123456789" else TEXT)
            txt(ex + cols[4], ry, r["pace"], 12, T["text"], fam=MONO if r["pace"][:1].isdigit() else TEXT)
            txt(ex + cols[5], ry, r["gain"], 12, T["text"])
            txt(ex + cols[6], ry, r.get("past", ""), 12, T["text"], weight="bold" if r.get("gap") else "normal")
        if et.get("footnote"):
            txt(ex, hy + 0.32 + len(rows) * 0.31 + 0.02, et["footnote"], 12, T["text2"])
        eh += 0.13

    # ------------------------------------------------------------ rules
    rules = spec.get("rules")
    st = etop + eh
    sh = 0
    if rules:
        items = rules["items"]
        sh = 0.52 + len(items) * 0.235 + 0.1
        card(M, st, W - 2 * M, sh)
        txt(M + 0.2, st + 0.16, rules["title"], FS["title"], weight="semibold")
        for i, (a, b) in enumerate(items):
            yy = Y(st + 0.7 + i * 0.235)
            cv.text(M + 0.2, yy, a, fontsize=12, color=T["text"], va="baseline", zorder=4, family=TEXT)
            cv.text(M + 4.3, yy, "→  " + b, fontsize=12, color=T["text2"], va="baseline", zorder=4, family=TEXT)

    # ------------------------------------------------------------ footer
    fy = st + sh + 0.08
    if spec.get("takeaway"):
        txt(M, fy, spec["takeaway"], 12, T["text2"])
    if spec.get("source"):
        txt(M, fy + 0.27, spec["source"], FS["source"], T["faint"])
    bottom = fy + 0.45
    if bottom > H - 0.1:
        print(f"WARNING: content ends at {bottom:.2f} in of {H} in; shorten the plan "
              f"(fewer weeks, energy table or rules) or it will be clipped.", file=sys.stderr)
    fig.savefig(out, dpi=240)
    print(out)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("spec")
    p.add_argument("-o", "--output")
    a = p.parse_args()
    spec = json.load(open(a.spec, encoding="utf-8"))
    render(spec, a.output or spec.get("output", "race_plan.png"))


if __name__ == "__main__":
    main()
