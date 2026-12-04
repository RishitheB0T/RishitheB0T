"""Builds the SVG panels for the GitHub profile README, in a light and a dark version.

Every panel embeds a subset of its two fonts (Newsreader for names, IBM Plex Sans for text),
so it renders the same on any machine. Run:  python3 gen.py <data.json> <out-dir> <fonts-dir>
"""
import base64
import io
import json
import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

FONTS = Path(sys.argv[3])
SERIF = FONTS / "newsreader/files/newsreader-latin-standard-normal.woff2"
SANS = FONTS / "ibm-plex-sans/files/ibm-plex-sans-latin-wght-normal.woff2"

THEMES = {
    "light": dict(ink="#1F2328", muted="#59636E", rule="#D1D9E0", grid="#EEF1F4",
                  accent="#2B5A86", ref="#A2AAB3"),
    "dark": dict(ink="#E6EDF3", muted="#9198A1", rule="#30363D", grid="#1C2128",
                 accent="#82AEDB", ref="#5C6570"),
}
W = 900

# ---------- text measurement (advance widths from the fonts, at the default instance) ----------
_metrics = {}


def _font_metrics(path):
    if path not in _metrics:
        f = TTFont(path)
        cmap = f.getBestCmap()
        hmtx = f["hmtx"]
        upm = f["head"].unitsPerEm
        _metrics[path] = (cmap, hmtx, upm)
    return _metrics[path]


def width(text, size, serif=False, weight=400):
    cmap, hmtx, upm = _font_metrics(SERIF if serif else SANS)
    w = 0
    for ch in text:
        g = cmap.get(ord(ch))
        w += hmtx[g][0] if g else upm * 0.5
    factor = 1 + (weight - 400) / 4000  # heavier weights run a little wider
    return w * size / upm * factor


def wrap(text, size, max_w, serif=False, weight=400):
    words, lines, cur = text.split(), [], ""
    for word in words:
        trial = f"{cur} {word}".strip()
        if width(trial, size, serif, weight) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ---------- font embedding ----------
def font_face(path, family, chars):
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga", "lnum", "tnum", "pnum"]
    opts.notdef_outline = True
    font = TTFont(path)
    sub = subset.Subsetter(opts)
    sub.populate(text="".join(sorted(set(chars))) + " ")
    sub.subset(font)
    buf = io.BytesIO()
    font.flavor = "woff2"
    font.save(buf)
    b64 = base64.b64encode(buf.getvalue()).decode()
    return (f"@font-face{{font-family:'{family}';src:url(data:font/woff2;base64,{b64}) format('woff2');"
            f"font-weight:100 900;}}")


class Svg:
    """Collects text runs so each panel embeds only the glyphs it uses."""

    def __init__(self, height, title):
        self.h = height
        self.title = title
        self.parts = []
        self.serif_chars = ""
        self.sans_chars = ""

    def text(self, x, y, s, size, cls, serif=False, weight=400, anchor="start", extra=""):
        if serif:
            self.serif_chars += s
        else:
            self.sans_chars += s
        fam = "s" if serif else "t"
        a = f' text-anchor="{anchor}"' if anchor != "start" else ""
        self.parts.append(
            f'<text x="{x:.1f}" y="{y:.1f}" class="{fam} {cls}" font-size="{size}" '
            f'font-weight="{weight}"{a}{extra}>{esc(s)}</text>')

    def raw(self, s):
        self.parts.append(s)

    def render(self, theme):
        c = THEMES[theme]
        css = [font_face(SERIF, "NR", self.serif_chars) if self.serif_chars else "",
               font_face(SANS, "PX", self.sans_chars) if self.sans_chars else "",
               ".s{font-family:'NR',Georgia,serif;font-optical-sizing:auto}",
               ".t{font-family:'PX','Helvetica Neue',Arial,sans-serif}",
               f".ink{{fill:{c['ink']}}}.mut{{fill:{c['muted']}}}.acc{{fill:{c['accent']}}}",
               f".rule{{stroke:{c['rule']}}}.grid{{stroke:{c['grid']}}}",
               f".tr{{stroke:{c['accent']}}}.ref{{stroke:{c['ref']}}}.refT{{fill:{c['ref']}}}"]
        body = "\n".join(self.parts)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{self.h}" '
                f'viewBox="0 0 {W} {self.h}" role="img" aria-label="{esc(self.title)}">\n'
                f'<title>{esc(self.title)}</title>\n<style>{"".join(css)}</style>\n{body}\n</svg>\n')


# ---------- panels ----------
def header(d, series):
    s = Svg(292, d["alt"])
    s.text(0, 64, d["name"], 50, "ink", serif=True, weight=430)
    y = 112
    for line in wrap(d["lead"], 19, 430):
        s.text(0, y, line, 19, "ink")
        y += 29
    y += 6
    for line in wrap(d["sub"], 15.5, 430):
        s.text(0, y, line, 15.5, "mut")
        y += 24

    # the plot: an unstable process with dead time, step at t = 0.1 s
    px, py, pw, ph = 516, 22, 384, 196
    ymax = 2.4
    n = len(series["rl"])
    tmax = (n - 1) * series["dt"]

    def X(i):
        return px + pw * (i * series["dt"]) / tmax

    def Y(v):
        return py + ph * (1 - v / ymax)

    for t in range(0, int(tmax) + 1, 2):
        xx = px + pw * t / tmax
        s.raw(f'<line x1="{xx:.1f}" y1="{py}" x2="{xx:.1f}" y2="{py + ph}" class="grid" stroke-width="1"/>')
    for v in (0, 0.5, 1.5, 2.0):
        s.raw(f'<line x1="{px}" y1="{Y(v):.1f}" x2="{px + pw}" y2="{Y(v):.1f}" class="grid" stroke-width="1"/>')
    s.raw(f'<line x1="{px}" y1="{Y(1):.1f}" x2="{px + pw}" y2="{Y(1):.1f}" class="ref" stroke-width="1" '
          f'stroke-dasharray="3 4"/>')
    s.raw(f'<line x1="{px}" y1="{Y(0):.1f}" x2="{px + pw}" y2="{Y(0):.1f}" class="rule" stroke-width="1"/>')

    def path(vals):
        pts = [f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(vals)]
        return "M" + " L".join(pts)

    s.raw(f'<path d="{path(series["fixed"])}" fill="none" class="ref" stroke-width="1.4" '
          f'stroke-linejoin="round"/>')
    s.raw(f'<path d="{path(series["rl"])}" fill="none" class="tr" stroke-width="2" '
          f'stroke-linejoin="round" stroke-linecap="round"/>')
    for t in (0, 4, 8, 12, 16):
        if t <= tmax:
            xx = px + pw * t / tmax
            s.text(xx, py + ph + 18, f"{t} s", 11.5, "mut", anchor="middle" if t else "start")
    s.text(px - 8, Y(1) + 4, "1", 11.5, "mut", anchor="end")
    s.text(px - 8, Y(2) + 4, "2", 11.5, "mut", anchor="end")
    cy = py + ph + 44
    for line in d["caption"]:
        s.text(px, cy, line, 12.5, "mut")
        cy += 18
    return s


def section(d):
    s = Svg(84, f'{d["title"]}. {d["note"]}')
    s.text(0, 42, d["title"], 30, "ink", serif=True, weight=430)
    s.text(0, 70, d["note"], 15.5, "mut")
    return s


def entry(d):
    pad, gap = 30, 32
    right_w = 360
    left_w = W - pad * 2 - gap - right_w
    rx = W - pad - right_w
    lines = wrap(d["what"], 16.5, left_w)
    stack = wrap(d["stack"], 14, left_w)
    left_h = 59 + 25 * len(lines) + 21 * len(stack) + (24 if d.get("meta") else 0)

    # spec rows: parameter on the left, value on the right of the right column
    pcol = 116
    rows = []
    for k, v in d["spec"]:
        vl = wrap(v, 14.5, right_w - pcol)
        rows.append((k, vl))
    right_h = sum(14 + 20 * len(vl) + 10 for _, vl in rows) - 14
    h = pad * 2 + max(left_h, right_h) + 2

    s = Svg(int(h), d["alt"])
    s.raw(f'<rect x="0.5" y="0.5" width="{W - 1}" height="{h - 1:.0f}" rx="10" fill="none" class="rule" '
          f'stroke-width="1"/>')
    y = pad + 30
    s.text(pad, y, d["name"], 29, "ink", serif=True, weight=450)
    if d.get("meta"):
        y += 24
        s.text(pad, y, d["meta"], 14, "mut")
    y += 34
    for line in lines:
        s.text(pad, y, line, 16.5, "ink")
        y += 25
    y += 10
    for line in stack:
        s.text(pad, y, line, 14, "mut")
        y += 21

    ry = pad - 4
    for i, (k, vl) in enumerate(rows):
        row_h = 14 + 20 * len(vl) + 10
        if i:
            s.raw(f'<line x1="{rx}" y1="{ry:.1f}" x2="{W - pad}" y2="{ry:.1f}" class="rule" stroke-width="1"/>')
        ty = ry + 26
        s.text(rx, ty, k, 13.5, "mut")
        for j, line in enumerate(vl):
            s.text(rx + pcol, ty + j * 20, line, 14.5, "ink", weight=500 if j == 0 and d.get("bold_values") else 400)
        ry += row_h
    return s


def table(d):
    pad = 30
    pcol = 150
    rows = [(k, wrap(v, 15, W - pad * 2 - pcol)) for k, v in d["rows"]]
    h = pad * 2 + sum(16 + 22 * len(vl) + 10 for _, vl in rows) - 8
    s = Svg(int(h), d["alt"])
    s.raw(f'<rect x="0.5" y="0.5" width="{W - 1}" height="{h - 1:.0f}" rx="10" fill="none" class="rule" '
          f'stroke-width="1"/>')
    ry = pad - 6
    for i, (k, vl) in enumerate(rows):
        row_h = 16 + 22 * len(vl) + 10
        if i:
            s.raw(f'<line x1="{pad}" y1="{ry:.1f}" x2="{W - pad}" y2="{ry:.1f}" class="rule" stroke-width="1"/>')
        ty = ry + 28
        s.text(pad, ty, k, 14, "mut")
        for j, line in enumerate(vl):
            s.text(pad + pcol, ty + j * 22, line, 15, "ink")
        ry += row_h
    return s


def main():
    data = json.loads(Path(sys.argv[1]).read_text())
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    series = json.loads(Path(data["series"]).read_text())
    panels = {"header": header(data["header"], series)}
    for sec in data["sections"]:
        panels[f'sec-{sec["id"]}'] = section(sec)
    for e in data["entries"]:
        panels[e["id"]] = entry(e)
    panels["toolkit"] = table(data["toolkit"])
    for name, svg in panels.items():
        for theme in THEMES:
            (out / f"{name}-{theme}.svg").write_text(svg.render(theme))
    print("wrote", len(panels) * 2, "files")


if __name__ == "__main__":
    main()
