"""Geometry for the yin-yang mark: software (lines of code) on one half, hardware (circuit traces) on the other.

Writes one JSON file used by the README panels (gen.py) and the portfolio site, so both draw the same mark.
Coordinates are centred on (0, 0) with radius R = 100.  Run:  python3 yinyang.py <out.json>
"""
import json
import random
import sys

R = 100
rng = random.Random(7)

# The filled half: right half of the circle, plus the lower small circle, minus the upper small circle.
half = f"M0,{-R} A{R},{R} 0 0,1 0,{R} A{R / 2},{R / 2} 0 0,1 0,0 A{R / 2},{R / 2} 0 0,0 0,{-R} Z"
# The other half: left half of the circle, plus the upper small circle, minus the lower one.
other = f"M0,{-R} A{R},{R} 0 0,0 0,{R} A{R / 2},{R / 2} 0 0,1 0,0 A{R / 2},{R / 2} 0 0,0 0,{-R} Z"

# Hardware: buses of three parallel traces with one 45-degree bend, each ending in a via.
traces, vias = [], []
pitch = 4.6
y = -104.0
while y < 104:
    x0 = rng.uniform(-70, 25)
    run1 = rng.uniform(18, 48)
    drop = rng.choice([-1, 1]) * rng.uniform(8, 15)
    run2 = rng.uniform(25, 90)
    for k in range(3):
        yy = y + k * pitch
        # parallel lines keep their spacing through the bend
        shift = k * pitch * (0.4142 if drop > 0 else -0.4142)
        xa = x0 + run1 + shift
        pts = [(x0, yy), (xa, yy), (xa + abs(drop), yy + drop), (xa + abs(drop) + run2 - shift, yy + drop)]
        traces.append("M" + " L".join(f"{px:.1f},{py:.1f}" for px, py in pts))
        vias.append([round(pts[-1][0], 1), round(pts[-1][1], 1)])
    y += rng.uniform(15, 20)

# Software: rows of rounded bars, indented like a source file.
bars = []
yy = -98.0
indent = 0
while yy < 98:
    if rng.random() < 0.12:  # a blank line now and then
        yy += 7.5
        indent = max(0, indent - 1)
        continue
    x = -104 + indent * 9
    for _ in range(rng.choice([2, 2, 3, 3, 4])):
        w = rng.uniform(7, 30)
        bars.append([round(x, 1), round(yy, 1), round(w, 1)])
        x += w + 4
    step = rng.random()
    indent = min(3, indent + 1) if step < 0.3 else (max(0, indent - 1) if step < 0.5 else indent)
    yy += 7.5

# Dial around the mark: 72 ticks, every sixth one longer.
ticks = []
for i in range(72):
    long = i % 6 == 0
    ticks.append([i * 5, 116, 124 if long else 120])

json.dump({"R": R, "half": half, "other": other, "dotLight": [0, R / 2], "dotDark": [0, -R / 2], "dotR": R / 7,
           "traces": traces, "vias": vias, "bars": bars, "barH": 3.0, "ticks": ticks},
          open(sys.argv[1], "w"), indent=1)
print(len(traces), "traces,", len(bars), "bars")
