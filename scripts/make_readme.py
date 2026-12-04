"""Writes README.md for the GitHub profile from content.json, so the alt texts match the panels."""
import json
import sys
from pathlib import Path

data = json.loads(Path(sys.argv[1]).read_text())
out = Path(sys.argv[2])
alts = {e["id"]: e["alt"] for e in data["entries"]}
sec = {s["id"]: f'{s["title"]}. {s["note"]}' for s in data["sections"]}

REPO = "https://github.com/RishitheB0T/"
links = {
    "placement-prep": REPO + "placement-prep",
    "product-catalog": REPO + "product-catalog-service",
    "hotel-rate-comparator": REPO + "hotel-rate-comparator",
    "olist": REPO + "olist-customer-experience-analytics",
    "rl-pid": REPO + "RL_PID",
    "kestrel": REPO + "kestrel-rtos",
    "edgemind": None,
}


def pic(name, alt, href=None):
    img = (f'<picture>\n    <source media="(prefers-color-scheme: dark)" srcset="./assets/{name}-dark.svg" />\n'
           f'    <img src="./assets/{name}-light.svg" width="100%" alt="{alt}" />\n  </picture>')
    if href:
        img = f'<a href="{href}">\n  {img}\n</a>'
    return img


parts = [
    pic("header", data["header"]["alt"]),
    "",
    '<p>\n  <a href="https://rishitheb0t.github.io/portfolio/">Portfolio</a>&nbsp;&nbsp;&nbsp;&nbsp;\n'
    '  <a href="https://www.linkedin.com/in/rishikesh-kallapally-b2683428a/">LinkedIn</a>&nbsp;&nbsp;&nbsp;&nbsp;\n'
    '  <a href="mailto:rishikeshkallapally@gmail.com">rishikeshkallapally@gmail.com</a>\n</p>',
    "",
    "<br />",
    "",
    pic("sec-software", sec["software"]),
    "",
]
for key in ["placement-prep", "product-catalog", "hotel-rate-comparator", "olist"]:
    parts += [pic(key, alts[key], links[key]), ""]

parts += [
    "<p>\n  Also on GitHub:\n"
    f'  <a href="{REPO}study-assistant">study-assistant</a>, a React app that makes flashcards and quizzes from notes\n'
    '  and checks every AI answer before showing it (<a href="https://study-assistant-rho-ten.vercel.app">live demo</a>),\n'
    f'  and <a href="{REPO}tiny-reasoner">tiny-reasoner</a>, a 4.3M-parameter language model written from scratch in PyTorch.\n</p>',
    "",
    "<br />",
    "",
    pic("sec-embedded", sec["embedded"]),
    "",
]
for key in ["rl-pid", "edgemind", "kestrel"]:
    parts += [pic(key, alts[key], links[key]), ""]

parts += [
    "<br />",
    "",
    pic("sec-toolkit", sec["toolkit"]),
    "",
    pic("toolkit", data["toolkit"]["alt"]),
    "",
    "<br />",
    "",
    "<p>Open to software engineering internships and full-time roles.</p>",
    "",
    '<p><sub><code>git commit -m "final_v2_FINAL"</code></sub></p>',
    "",
]
out.write_text("\n".join(parts))
print("ok")
