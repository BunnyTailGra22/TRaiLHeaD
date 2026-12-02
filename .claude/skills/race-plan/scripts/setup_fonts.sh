#!/usr/bin/env bash
# Fonts for render_plan_png.py: Noto Sans CJK TC (Traditional Chinese) + Roboto Mono (numbers),
# plus matplotlib, fonttools and garmin-fit-sdk. Idempotent; safe to re-run.
set -euo pipefail
pip install -q --break-system-packages matplotlib fonttools brotli garmin-fit-sdk 2>/dev/null \
  || pip install -q matplotlib fonttools brotli garmin-fit-sdk

if ! fc-list | grep -q "Noto Sans CJK TC"; then
  (apt-get install -y -q fonts-noto-cjk >/dev/null 2>&1 || (apt-get update -q >/dev/null 2>&1 && apt-get install -y -q fonts-noto-cjk >/dev/null 2>&1)) || true
fi
WORK=$(mktemp -d)
python3 - "$WORK" <<'EOF'
import os, sys, subprocess, glob
from fontTools.ttLib import TTFont, TTCollection
work = sys.argv[1]
d = os.path.expanduser("~/.fonts"); os.makedirs(d, exist_ok=True)
# Matplotlib loads only face 0 of a .ttc (the JP face), so extract the TC faces.
for sub in ("Regular", "Bold"):
    for p in glob.glob(f"/usr/share/fonts/opentype/noto/NotoSansCJK-{sub}.ttc"):
        for f in TTCollection(p).fonts:
            fam = f["name"].getDebugName(1)
            if "TC" in fam and "Mono" not in fam:
                f.save(f"{d}/NotoSansCJKTC-{sub}.otf")
# Roboto Mono from npm (Google Fonts downloads are often blocked); rename so Medium is weight 500.
if not glob.glob(f"{d}/RobotoMono-*.ttf"):
    subprocess.run("npm pack @fontsource/roboto-mono >/dev/null 2>&1 && tar xzf fontsource-roboto-mono-*.tgz",
                   shell=True, cwd=work, check=False)
    for w, sub in (("400", "Regular"), ("500", "Medium"), ("700", "Bold")):
        src = f"{work}/package/files/roboto-mono-latin-{w}-normal.woff"
        if not os.path.exists(src):
            continue
        f = TTFont(src); f.flavor = None
        for r in list(f["name"].names):
            if r.nameID in (1, 16): f["name"].setName("Roboto Mono", r.nameID, r.platformID, r.platEncID, r.langID)
            if r.nameID in (2, 17): f["name"].setName(sub, r.nameID, r.platformID, r.platEncID, r.langID)
        f["OS/2"].usWeightClass = int(w)
        f.save(f"{d}/RobotoMono-{sub}.ttf")
EOF
rm -rf "$WORK"
fc-cache -f >/dev/null; rm -f ~/.cache/matplotlib/fontlist*.json
python3 -c "from matplotlib import font_manager as fm; n={f.name for f in fm.fontManager.ttflist}; print('Noto Sans CJK TC:', 'Noto Sans CJK TC' in n, '| Roboto Mono:', 'Roboto Mono' in n, '| Inter:', 'Inter' in n)"
