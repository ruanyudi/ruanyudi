"""Rebuild the profile SVGs with Python 3. Use --refresh to query GitHub."""
import argparse
import json
from itertools import groupby
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

from stats import fetch_stats

ASSETS = Path(__file__).resolve().parents[1] / "assets"

BIO = [
    ("Name", "Yudi Ruan  /  阮宇迪"),
    ("University", "Chongqing Jiaotong University"),
    ("Major", "Artificial Intelligence"),
    ("Focus", "Vision-language models"),
    ("Stack", "Python, C, MATLAB, PyTorch"),
    ("Email", "yudi.ruan@mails.cqjtu.edu.cn"),
]
PROJECTS = [
    ("ECAFormer", "Low-light image enhancement"),
    ("KanSeg-Bi", "Bridge crack segmentation"),
    ("TERRA-Advanced", "Cooperative path planning"),
]
# Background and ink are the only swatches. Rules use a lower ink density.
THEMES = {"light": ("#fff", "#000"), "dark": ("#000", "#fff")}


# Weight the printed area of each character for small-screen contrast.
DENSITY = {char: n for n, group in enumerate((
    " .", ",:-~;!", "/|r+", "*cvx%JCYfti", "ouIwyaXZ", "m$E#b8&Q", "0NW@MB"
)) for char in group}


def shade(text):
    result = []
    for level, run in groupby(text, key=DENSITY.__getitem__):
        data = escape("".join(run))
        result.append(data if level == 5 else f'<tspan class="l{level}">{data}</tspan>')
    return "".join(result)


def portrait(theme):
    lines = (ASSETS / f"{theme}.txt").read_text().splitlines()
    rows = []
    for i, text in enumerate(lines):
        glyphs = text.lstrip()
        if glyphs:
            x = (len(text) - len(glyphs)) * 4.6
            rows.append(
                f'<text x="{x:.1f}" y="{i*6.75+6:.2f}" textLength="{len(glyphs)*4.6:.1f}" '
                f'lengthAdjust="spacingAndGlyphs">{shade(glyphs)}</text>'
            )
    return "\n".join(rows)


def info(stats, width):
    out = []

    def label(x, y, text, style=""):
        out.append(f'<text x="{x}" y="{y}" class="{style}">{escape(text)}</text>')

    def row(y, key, value, start=0, end=width):
        left = start + len(key)*11 + 14
        right = end - sum(11 if ord(ch) < 128 else 18 for ch in value) - 14
        label(start, y, key, "key")
        if right > left:
            out.append(f'<path class="lead" d="M{left} {y-4} H{right}"/>')
        label(end, y, value, "value")

    def section(y, name):
        label(0, y, name, "section")
        out.append(f'<path class="rule" d="M{len(name)*12+18} {y-6} H{width}"/>')

    label(0, 24, "ruanyudi@github", "prompt")
    for n, (key, value) in enumerate(BIO):
        row(68 + n*30, key, value)
    section(267, "Projects")
    for n, (key, value) in enumerate(PROJECTS):
        row(302 + n*30, key, value)
    section(410, "GitHub")
    row(445, "Public repos", f'{stats["repos"]:,}', end=width//2-21)
    row(445, "Stars", f'{stats["stars"]:,}', start=width//2+21)
    row(475, "Followers", f'{stats["followers"]:,}', end=width//2-21)
    row(475, "Joined", stats["since"], start=width//2+21)
    return "\n".join(out)


def card(theme, stats, mobile):
    bg, ink = THEMES[theme]
    if mobile:
        w, h = 610, 1000
        art_at = "translate(82 9) scale(.88)"
        info_at = "translate(28 482)"
    else:
        w, h = 1060, 550
        art_at = "translate(-21 24)"
        info_at = "translate(463 35)"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="title desc">
<title id="title">Yudi Ruan · @ruanyudi</title>
<desc id="desc">A monochrome ASCII portrait of Yudi Ruan, with research projects and public GitHub statistics.</desc>
<metadata>{json.dumps(stats, sort_keys=True)}</metadata>
<style>
  svg {{font:18px Menlo, Consolas, "Liberation Mono", monospace; fill:{ink}}}
  text {{white-space:pre; font-variant-ligatures:none}}
  .portrait {{font-size:7.65px; font-weight:bold; fill:{ink}; text-rendering:geometricPrecision}}
  .l0 {{opacity:.28}}
  .l1 {{opacity:.44}}
  .l2 {{opacity:.57}}
  .l3 {{opacity:.73}}
  .l4 {{opacity:.91}}
  .l6 {{stroke:{ink}; stroke-width:.4}}
  .prompt {{font-weight:bold; font-size:24px}}
  .section {{font-weight:bold; font-size:19px}}
  .key {{opacity:.83}}
  .value {{text-anchor:end}}
  .rule, .lead {{stroke:{ink}; stroke-opacity:.26; stroke-width:1}}
  .lead {{stroke-dasharray:.01 7; stroke-linecap:round; stroke-width:2.2}}
</style>
<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="16" fill="{bg}" stroke="{ink}" stroke-opacity=".17"/>
<g transform="{art_at}" class="portrait">
{portrait(theme)}
</g>
<g transform="{info_at}">
{info(stats, w-(56 if mobile else 500))}
</g>
</svg>
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="Get fresh stats from GitHub")
    args = parser.parse_args()
    if args.refresh:
        stats = fetch_stats()
    else:
        snapshot = ET.parse(ASSETS / "profile-light.svg").findtext("{*}metadata")
        stats = json.loads(snapshot)
    for theme in THEMES:
        for layout in ("", "-mobile"):
            svg = card(theme, stats, bool(layout))
            ET.fromstring(svg)
            (ASSETS / f"profile-{theme}{layout}.svg").write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
