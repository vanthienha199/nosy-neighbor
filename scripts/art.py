#!/usr/bin/env python3
"""Draw the picture that shows up when somebody shares the link of this project: assets/social-preview.png.

    python3 scripts/art.py

It uses only tools every Mac has. The facts in the picture come from the made-up Mac of --demo.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from html import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1280, 640
NIGHT, WALL, LINE, LAMP, MINT, PAPER, SOFT = "#1B2A2C", "#25383A", "#55706F", "#FFD27A", "#8BE0C0", "#F6F1E7", "#A7B9B5"
FONT, MONO = "'Avenir Next', 'Helvetica Neue', sans-serif", "Menlo, monospace"


def text(x, y, s, px, fill=PAPER, weight=600, family=FONT, spacing=0):
    return f'<text x="{x}" y="{y}" font-family="{family}" font-size="{px}" font-weight="{weight}" fill="{fill}" letter-spacing="{spacing}">{escape(s)}</text>'


def eye(x, y):
    """One wide open eye that looks to the left, at the words."""
    return (f'<ellipse cx="{x}" cy="{y}" rx="37" ry="25" fill="{PAPER}"/><circle cx="{x-12}" cy="{y+1}" r="17" fill="#3B6E5D"/><circle cx="{x-13}" cy="{y+1}" r="9" fill="#101617"/>'
            f'<circle cx="{x-8}" cy="{y-6}" r="4" fill="{PAPER}"/>')


def window(x, y, w, h):
    """A lit window with blinds. Two fingers press one slat down, and the neighbor looks through the gap."""
    out = f'<rect x="{x-22}" y="{y-22}" width="{w+44}" height="{h+44}" rx="6" fill="{LINE}"/><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{LAMP}"/>'
    gap, slat = y + 148, 31
    out += f'<path d="M{x+92} {gap+74} q0 -84 {w/2-92} -84 q{w/2-92} 0 {w/2-92} 84 z" fill="#E9B98F"/>'
    out += eye(x + w / 2 - 58, gap + 29) + eye(x + w / 2 + 58, gap + 29)
    for i in range(12):
        top = y + 3 + i * 36
        if top + slat > y + h:
            break
        if gap - 20 < top + slat / 2 < gap + 62:
            continue
        out += f'<rect x="{x}" y="{top}" width="{w}" height="{slat}" fill="{WALL}"/><rect x="{x}" y="{top}" width="{w}" height="4" fill="{LINE}"/>'
    mid, low = x + w / 2, gap + 84
    out += f'<path d="M{x} {gap+56} Q{mid} {low+26} {x+w} {gap+56} v{slat} Q{mid} {low+26+slat} {x} {gap+56+slat} z" fill="{WALL}"/>'
    out += f'<path d="M{x} {gap+58} Q{mid} {low+28} {x+w} {gap+58}" fill="none" stroke="{LINE}" stroke-width="4"/>'
    for dx in (-17, 17):
        out += f'<rect x="{mid+dx-14}" y="{low-26}" width="28" height="62" rx="14" fill="#E9B98F"/><rect x="{mid+dx-8}" y="{low+17}" width="16" height="14" rx="7" fill="#F6D7BC"/>'
    return out


def note(x, y, label, value, turn):
    wide = 30 + 12.1 * max(len(label), len(value))
    return (f'<g transform="rotate({turn} {x} {y})"><rect x="{x}" y="{y}" width="{wide:.0f}" height="72" rx="5" fill="{PAPER}"/>'
            + text(x + 15, y + 29, label, 19, "#4F6663", 600) + text(x + 15, y + 57, value, 20, NIGHT, 700, MONO) + "</g>")


def social():
    out = f'<rect width="{W}" height="{H}" fill="{NIGHT}"/>' + text(70, 112, "nosy-neighbor", 33, LAMP, 700, MONO)
    for i, line in enumerate(("What can a program", "learn about you", "before macOS asks?")):
        out += text(70, 222 + 74 * i, line, 62, PAPER, 800, spacing=-2)
    out += text(70, 462, "It looks for 101 facts on your own Mac.", 29, SOFT)
    out += text(70, 502, "Names are masked. It sends nothing.", 29, SOFT)
    out += text(70, 570, "Plain Python. No packages, no network.", 25, LAMP)
    out += window(790, 96, 400, 380)
    return out + note(716, 430, "Serial number", "ZX••••••", -4) + note(934, 486, "Wi-Fi names remembered", "23", 2)


def main():
    tmp = tempfile.mkdtemp(prefix="nosy-art-")
    try:
        svg = os.path.join(tmp, "p.svg")
        with open(svg, "w", encoding="utf-8") as f:
            f.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{W}" viewBox="0 0 {W} {W}"><rect width="{W}" height="{W}" fill="{NIGHT}"/><g transform="translate(0 {(W-H)//2})">{social()}</g></svg>')
        subprocess.run(["/usr/bin/qlmanage", "-t", "-s", str(W), "-o", tmp, svg], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True, timeout=120)
        subprocess.run(["/usr/bin/sips", "--cropToHeightWidth", str(H), str(W), svg + ".png"], stdout=subprocess.DEVNULL, check=True)
        path = os.path.join(ROOT, "assets", "social-preview.png")
        shutil.move(svg + ".png", path)
        print("social-preview.png", os.path.getsize(path))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
