# How the profile README is built

The panels in `assets/` are SVG files made by `gen.py` from `content.json`, in a light and a dark version.
The yin-yang in the header comes from `yinyang.json`, made by `yinyang.py` (the portfolio site uses the same file).
`make_readme.py` writes `README.md` with the same text as the panels' alt text.

From the repository root (Python 3 with `fonttools` and `brotli`, and the Newsreader and IBM Plex Sans
variable fonts from Fontsource, e.g. `npm i @fontsource-variable/newsreader @fontsource-variable/ibm-plex-sans`):

```bash
python3 scripts/yinyang.py scripts/yinyang.json
python3 scripts/gen.py scripts/content.json assets node_modules/@fontsource-variable
python3 scripts/make_readme.py scripts/content.json README.md
```

`step-test.json` is one step test from RL_PID (CS2, the process with dead time), computed with that
project's C code in `stm32/multi`.
