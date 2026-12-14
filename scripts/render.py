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
# background, border, rule, text, keys, accent, portrait
THEMES = {
    "light": ("#f8fafc", "#d8e0e9", "#bac8d4", "#1d3047", "#126664", "#087c75", "#0b2439"),
    "dark": ("#101820", "#303e4b", "#465665", "#e0eaf4", "#81d7ca", "#61dec2", "#d5e8fa"),
}

MOTION = """
.rest {opacity:1}
.middle, .closed {opacity:0}
@media (prefers-reduced-motion:no-preference) {
  .rest {animation:rest 9s steps(1) infinite}
  .middle {animation:middle 9s steps(1) infinite}
  .closed {animation:closed 9s steps(1) infinite}
  .glint {animation:glint 9s ease-in-out infinite}
  .cursor {animation:cursor 1.2s steps(1) infinite}
}
@keyframes rest   {0%,29%,76% {opacity:1} 26%,73% {opacity:0}}
@keyframes middle {0%,26.7%,29%,73.7%,76% {opacity:0} 26%,28%,73%,75% {opacity:1}}
@keyframes closed {0%,28%,75% {opacity:0} 26.7%,73.7% {opacity:1}}
@keyframes glint {
  0%,38% {transform:translateX(-56px); opacity:0}
  42% {opacity:.6}
  49%,100% {transform:translateX(66px); opacity:0}
}
@keyframes cursor {0% {opacity:1} 58% {opacity:0}}
"""


# Weight the printed area of each character for small-screen contrast.
DENSITY = {char: n for n, group in enumerate((
    " .", ",:-~;!", "/|r+", "*cvx%JCYfti", "ouIwyaXZ", "m$E#b8&Q", "0NW@MB"
)) for char in group}


def shade(text):
    result = []
    for level, run in groupby(text, key=DENSITY.__getitem__):
        data = escape("".join(run))
        result.append(f'<tspan class="l{level}">{data}</tspan>')
    return "".join(result)


def portrait(theme):
    lines = (ASSETS / f"{theme}.txt").read_text().splitlines()
    frames = json.loads((ASSETS / f"{theme}-blink.json").read_text())
    changing = {int(row) for frame in frames.values() for row in frame}
    groups = {"still": [], "rest": [], "middle": [], "closed": []}

    def line(i, text):
        glyphs = text.lstrip()
        x = (len(text) - len(glyphs)) * 4.6
        return (f'<text x="{x:.1f}" y="{i*6.75+6:.2f}" textLength="{len(glyphs)*4.6:.1f}" '
                f'lengthAdjust="spacingAndGlyphs">{shade(glyphs)}</text>')

    for i, text in enumerate(lines):
        if not text:
            continue
        if i in changing:
            groups["rest"].append(line(i, text))
            for phase, frame in frames.items():
                groups[phase].append(line(i, frame.get(str(i), text)))
        else:
            groups["still"].append(line(i, text))
    return "\n".join(
        f'<g class="{phase}">\n' + "\n".join(content) + "\n</g>"
        for phase, content in groups.items()
    )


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

    out += [
        '<text y="24" class="prompt"><tspan class="accent">ruanyudi</tspan>@github</text>',
        '<rect x="230" y="6" width="12" height="21" class="accent cursor"/>',
    ]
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
    bg, edge, rule, fg, keys, accent, ink = THEMES[theme]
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
<desc id="desc">An animated ASCII portrait of Yudi Ruan, with research projects and public GitHub statistics.</desc>
<metadata>{json.dumps(stats, sort_keys=True)}</metadata>
<style>
  svg {{font:18px Menlo, Consolas, "Liberation Mono", monospace; fill:{fg}}}
  text {{white-space:pre; font-variant-ligatures:none}}
  .portrait {{font-size:7.65px; font-weight:bold; fill:{ink}; text-rendering:geometricPrecision}}
  .l0 {{opacity:.28}}
  .l1 {{opacity:.51}}
  .l2 {{opacity:.64}}
  .l3 {{opacity:.73}}
  .l4 {{opacity:.95}}
  .l5 {{stroke:{ink}; stroke-width:.21}}
  .l6 {{stroke:{ink}; stroke-width:.59}}
  .glint {{opacity:0}}
  .prompt {{font-weight:bold; font-size:24px}}
  .section {{font-weight:bold; font-size:19px}}
  .key {{fill:{keys}}}
  .accent {{fill:{accent}}}
  .value {{text-anchor:end}}
  .rule, .lead {{stroke:{rule}; stroke-width:1}}
  .lead {{stroke-dasharray:.01 7; stroke-linecap:round; stroke-width:2.2}}
{MOTION}</style>
<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="16" fill="{bg}" stroke="{edge}"/>
<g transform="{art_at}" class="portrait">
{portrait(theme)}
<clipPath id="lenses">
  <rect x="151" y="222" width="82" height="73" rx="32" transform="rotate(-6 192 259)"/>
  <rect x="265" y="211" width="81" height="70" rx="31" transform="rotate(-6 305 246)"/>
</clipPath>
<g clip-path="url(#lenses)">
  <g class="glint" fill="{accent}">
    <path d="M206 217h10l-37 83h-10z M320 206h10l-37 83h-10z" opacity=".42"/>
    <path d="M222 217h3l-37 83h-3z M336 206h3l-37 83h-3z" opacity=".75"/>
  </g>
</g>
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
        snapshot = ET.parse(ASSETS / "light.svg").findtext("{*}metadata")
        stats = json.loads(snapshot)
    for theme in THEMES:
        for layout in ("", "-mobile"):
            svg = card(theme, stats, bool(layout))
            ET.fromstring(svg)
            (ASSETS / f"{theme}{layout}.svg").write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
