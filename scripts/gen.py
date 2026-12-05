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
                  accent="#2B5A86", ref="#A2AAB3", yyfill="#2B5A86", yypaper="#FFFFFF", lit="#5D80A1", yyo="0.11"),
    "dark": dict(ink="#E6EDF3", muted="#9198A1", rule="#30363D", grid="#1C2128",
                 accent="#82AEDB", ref="#5C6570", yyfill="#5D8DBC", yypaper="#0D1117", lit="#698AAC", yyo="0.2"),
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
               f".tr{{stroke:{c['accent']}}}.ref{{stroke:{c['ref']}}}.refT{{fill:{c['ref']}}}",
               f".yyf{{fill:{c['yyfill']}}}.yyp{{fill:{c['yypaper']}}}.yyps{{stroke:{c['yypaper']}}}"
               f".yyr{{stroke:{c['yyfill']}}}.yyo{{opacity:{c['yyo']}}}",
               # motion: the mark draws itself once, traces draw once; the mark then turns slowly (SMIL)
               "@keyframes draw{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}"
               "@keyframes fade{from{opacity:0}to{opacity:1}}"
               ".draw{stroke-dasharray:1;stroke-dashoffset:1;animation:draw 1.8s .15s cubic-bezier(.35,0,.2,1) forwards}"
               ".draw2{stroke-dasharray:1;stroke-dashoffset:1;animation:draw 1.8s .5s cubic-bezier(.35,0,.2,1) forwards}"
               ".fadein{opacity:0;animation:fade 1.4s .7s ease-out forwards}"
               ".fadein2{opacity:0;animation:fade 1.2s .2s ease-out forwards}"
               "@media (prefers-reduced-motion:reduce){.draw,.draw2{stroke-dashoffset:0;animation:none}"
               ".fadein,.fadein2{opacity:1;animation:none}}"]
        body = "\n".join(self.parts).replace("{{LIT}}", c["lit"])
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{self.h}" '
                f'viewBox="0 0 {W} {self.h}" role="img" aria-label="{esc(self.title)}">\n'
                f'<title>{esc(self.title)}</title>\n<style>{"".join(css)}</style>\n{body}\n</svg>\n')


# ---------- panels ----------
YY = json.loads((Path(__file__).parent / "yinyang.json").read_text())


def yinyang(s, cx, cy, scale, uid):
    """The mark: the two halves start apart and come together, the dial's ticks fill in like a gauge,
    the ring closes, then the whole mark turns very slowly. GitHub shows SVG images without scripts,
    so this plays once when the image loads (SMIL), instead of following the scroll as on the site."""
    import math
    R = YY["R"]
    t0, dur = 0.4, 2.6          # assembly starts at t0 and takes dur seconds
    off = 26
    ease = 'calcMode="spline" keyTimes="0;1" keySplines="0.65 0 0.35 1" fill="freeze"'
    s.raw(f'<g transform="translate({cx},{cy}) scale({scale})">')
    ticks = []
    for i, (a, r1, r2) in enumerate(YY["ticks"]):
        x1, y1 = math.sin(math.radians(a)) * r1, -math.cos(math.radians(a)) * r1
        x2, y2 = math.sin(math.radians(a)) * r2, -math.cos(math.radians(a)) * r2
        begin = t0 + dur * i / len(YY["ticks"])
        ticks.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" class="rule" '
                     f'stroke-width="{1.1 if r2 > 121 else 0.8}"><animate attributeName="stroke" to="{{{{LIT}}}}" '
                     f'begin="{begin:.2f}s" dur="0.3s" fill="freeze"/></line>')
    s.raw('<g>' + "".join(ticks) + '</g>')
    s.raw(f'<defs><clipPath id="h{uid}"><path d="{YY["half"]}"/></clipPath>'
          f'<clipPath id="o{uid}"><path d="{YY["other"]}"/></clipPath></defs>')
    # slow turn, once the halves have met
    s.raw(f'<g><animateTransform attributeName="transform" type="rotate" from="0" to="360" '
          f'begin="{t0 + dur + 0.4:.1f}s" dur="160s" repeatCount="indefinite"/>')
    s.raw(f'<g transform="rotate(-150)"><animateTransform attributeName="transform" type="rotate" from="-150" to="0" '
          f'begin="{t0}s" dur="{dur}s" {ease}/>')
    bars = "".join(f'<rect x="{x}" y="{y}" width="{w}" height="{YY["barH"]}" rx="1.5"/>' for x, y, w in YY["bars"])
    traces = "".join(f'<path d="{p}"/>' for p in YY["traces"])
    vias = "".join(f'<circle cx="{x}" cy="{y}" r="1.8"/>' for x, y in YY["vias"])
    # the plain half, with lines of code
    s.raw(f'<g transform="translate({-off} {-off * 0.3:.1f})"><animateTransform attributeName="transform" '
          f'type="translate" from="{-off} {-off * 0.3:.1f}" to="0 0" begin="{t0}s" dur="{dur}s" {ease}/>'
          f'<path d="{YY["other"]}" class="yyp yyr" stroke-width="1.2"/>'
          f'<g clip-path="url(#o{uid})"><g class="yyf" opacity="0.2">{bars}</g></g>'
          f'<circle cx="{YY["dotDark"][0]}" cy="{YY["dotDark"][1]}" r="{YY["dotR"]}" class="yyf"/></g>')
    # the filled half, with circuit traces
    s.raw(f'<g transform="translate({off} {off * 0.3:.1f})"><animateTransform attributeName="transform" '
          f'type="translate" from="{off} {off * 0.3:.1f}" to="0 0" begin="{t0}s" dur="{dur}s" {ease}/>'
          f'<path d="{YY["half"]}" class="yyf"/>'
          f'<g clip-path="url(#h{uid})"><g class="yyps" stroke-opacity="0.3" stroke-width="0.9" fill="none">{traces}</g>'
          f'<g class="yyp" fill-opacity="0.45">{vias}</g></g>'
          f'<circle cx="{YY["dotLight"][0]}" cy="{YY["dotLight"][1]}" r="{YY["dotR"]}" class="yyp"/></g>')
    # the ring closes when they meet
    s.raw(f'<circle r="{R}" fill="none" class="yyr" stroke-width="1.3" opacity="0">'
          f'<animate attributeName="opacity" from="0" to="1" begin="{t0 + dur - 0.1:.1f}s" dur="0.8s" fill="freeze"/>'
          f'</circle>')
    s.raw('</g></g></g>')


def plot(s, px, py, pw, ph, series, labels=True):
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
    for v in (0.5, 1.5, 2.0):
        s.raw(f'<line x1="{px}" y1="{Y(v):.1f}" x2="{px + pw}" y2="{Y(v):.1f}" class="grid" stroke-width="1"/>')
    s.raw(f'<line x1="{px}" y1="{Y(1):.1f}" x2="{px + pw}" y2="{Y(1):.1f}" class="ref" stroke-width="1" '
          f'stroke-dasharray="3 4"/>')
    s.raw(f'<line x1="{px}" y1="{Y(0):.1f}" x2="{px + pw}" y2="{Y(0):.1f}" class="rule" stroke-width="1"/>')

    def path(vals):
        return "M" + " L".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(vals))

    s.raw(f'<path d="{path(series["fixed"])}" fill="none" class="ref draw" stroke-width="1.4" '
          f'stroke-linejoin="round" pathLength="1"/>')
    s.raw(f'<path d="{path(series["rl"])}" fill="none" class="tr draw2" stroke-width="2" '
          f'stroke-linejoin="round" stroke-linecap="round" pathLength="1"/>')
    if labels:
        for t in range(0, int(tmax) + 1, 4):
            xx = px + pw * t / tmax
            s.text(xx, py + ph + 18, f"{t} s", 11.5, "mut", anchor="middle" if t else "start")
        s.text(px - 8, Y(1) + 4, "1", 11.5, "mut", anchor="end")
        s.text(px - 8, Y(2) + 4, "2", 11.5, "mut", anchor="end")


def header(d, series):
    """Name and two lines, centred, with the mark faint behind them."""
    s = Svg(300, d["alt"])
    s.raw('<g class="yyo">')
    yinyang(s, W / 2, 150, 1.08, "hd")
    s.raw('</g>')
    s.text(W / 2, 112, d["name"], 52, "ink", serif=True, weight=430, anchor="middle")
    y = 158
    for line in wrap(d["lead"], 19, 700):
        s.text(W / 2, y, line, 19, "ink", anchor="middle")
        y += 29
    y += 4
    for line in wrap(d["sub"], 15.5, 600):
        s.text(W / 2, y, line, 15.5, "mut", anchor="middle")
        y += 24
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
    body_h = h
    if d.get("plot"):
        h += 196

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
    if d.get("plot"):
        s.raw(f'<line x1="{pad}" y1="{body_h - 8:.1f}" x2="{W - pad}" y2="{body_h - 8:.1f}" class="rule" '
              f'stroke-width="1"/>')
        plot(s, pad + 20, body_h + 14, W - pad * 2 - 20, 120, SERIES)
        s.text(pad, body_h + 172, d["plot"], 12.5, "mut")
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
    global SERIES
    SERIES = series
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
