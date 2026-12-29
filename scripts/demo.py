#!/usr/bin/env python3
"""Record the real program with its made-up Mac into assets/demo.gif and assets/demo.mp4. Needs ffmpeg.

    python3 scripts/demo.py

The text is what ./nosy-neighbor --demo printed while this script ran. Only the pauses are made here, for reading.
"""
import os
import pty
import re
import shutil
import subprocess
import sys
import tempfile
from html import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
ROWS, W, H, SIZE, BIG, FPS = 25, 840, 660, 17, 2, 20
TITLE, COMMAND = "github.com/vanthienha199/nosy-neighbor  |  made-up Mac", "./nosy-neighbor --demo"
NIGHT, BAR, DOT, PAPER, SOFT, LAMP = "#20242B", "#2C323B", "#59626F", "#F6F1E7", "#A9B0BA", "#FFD27A"
TONES = {"1": LAMP, "2": SOFT}


def record():
    """Run it in a real terminal of 80 columns and return its lines with the colour codes."""
    pid, fd = pty.fork()
    if pid == 0:
        program = os.path.join(ROOT, "nosy-neighbor")
        os.execve(program, [program, "--demo"], {"HOME": os.path.realpath(tempfile.gettempdir()), "PATH": "/usr/bin:/bin", "TERM": "xterm-256color", "COLUMNS": "80"})
    data = b""
    while True:
        try:
            part = os.read(fd, 65536)
        except OSError:
            break
        if not part:
            break
        data += part
    os.waitpid(pid, 0)
    return data.decode().replace("\r", "").split("\n")


def picture(lines):
    """One screen as SVG. Every piece of text gets its own place, so the columns stay straight."""
    cell, row, top = SIZE * .602, SIZE * 1.36, 44 + SIZE * 1.75
    out = f'<rect width="{W}" height="{H}" fill="{NIGHT}"/><rect width="{W}" height="44" fill="{BAR}"/>'
    out += "".join(f'<circle cx="{26 + 24 * i}" cy="22" r="6.5" fill="{DOT}"/>' for i in range(3))
    out += f'<text x="{W - 18}" y="28" font-family="Menlo, monospace" font-size="14.5" fill="{SOFT}" text-anchor="end">{escape(TITLE)}</text>'
    for i, line in enumerate(lines):
        col, tone = 0, PAPER
        for part in re.split(r"(\033\[\d*m)", line):
            if part.startswith("\033"):
                tone = TONES.get(part[2:-1], PAPER)
            elif part:
                out += (f'<text xml:space="preserve" x="{12 + col * cell:.1f}" y="{top + row * i:.1f}" font-family="Menlo, monospace" font-size="{SIZE}" '
                        f'font-weight="{700 if tone == LAMP else 400}" fill="{tone}" textLength="{len(part) * cell:.1f}" lengthAdjust="spacingAndGlyphs">{escape(part)}</text>')
                col += len(part)
    return out


def draw(screens, folder):
    """SVG to PNG with Quick Look, which every Mac has. It draws squares, so the film cuts them to size."""
    side, files = max(W, H), []
    for i, body in enumerate(screens):
        files.append(os.path.join(folder, "p%04d.svg" % i))
        with open(files[-1], "w", encoding="utf-8") as f:
            f.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{side * BIG}" height="{side * BIG}" viewBox="0 0 {side} {side}"><rect width="{side}" height="{side}" fill="{NIGHT}"/>'
                    f'<g transform="translate({(side - W) // 2} {(side - H) // 2})">{body}</g></svg>')
    for i in range(0, len(files), 20):
        subprocess.run(["/usr/bin/qlmanage", "-t", "-s", str(side * BIG), "-o", folder] + files[i:i + 20], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True, timeout=180)
    return [name + ".png" for name in files]


def plan(lines):
    """[(lines on the screen, what kind of moment)]: typing, then one stop per group, then the end."""
    prompt = "\033[1m$\033[0m "
    frames = [([prompt + COMMAND[:i]], "type") for i in range(1, len(COMMAND) + 1, 2)] + [([prompt + COMMAND], "wait")]
    text = [prompt + COMMAND] + lines
    heads = [i for i, line in enumerate(text) if re.match(r"  \033\[1m[A-Z ]+\033", line)]
    end = next(i for i, line in enumerate(text) if "facts read" in line)
    at = 0
    for n, stop in enumerate([0] + [h - 1 for h in heads[1:]] + [end - 1]):
        for step in (.35, .75):
            if n:
                frames.append((text[at + int((stop - at) * step):][:ROWS], "move"))
        kind = "end" if stop == end - 1 else "top" if n == 0 else "group"
        frames.append((text[stop:][:ROWS], kind))
        at = stop
    return frames


def film(pngs, kinds, seconds, tmp, args, path):
    listing = os.path.join(tmp, "list.txt")
    with open(listing, "w") as f:
        for name, kind in list(zip(pngs, kinds)) + [(pngs[-1], "move")]:
            f.write("file '%s'\nduration %.3f\n" % (name, seconds[kind]))
    total = sum(seconds[k] for k in kinds)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-threads", "2", "-f", "concat", "-safe", "0", "-i", listing] + args + ["-t", "%.2f" % total, "-map_metadata", "-1", path], check=True, timeout=180)
    print(os.path.basename(path), os.path.getsize(path), "bytes, %.1f s" % total)


def main():
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg is needed for the film")
    os.makedirs(ASSETS, exist_ok=True)
    frames = plan(record())
    kinds = [k for _, k in frames]
    cut = "fps=%d,crop=%d:%d" % (FPS, W * BIG, H * BIG)
    tmp = tempfile.mkdtemp(prefix="nosy-film-")
    try:
        pngs = draw([picture(lines) for lines, _ in frames], tmp)
        film(pngs, kinds, {"type": .06, "wait": .3, "move": .05, "top": 2.6, "group": 1.9, "end": 4.0}, tmp,
             ["-vf", cut + ",scale=1050:-2:flags=lanczos,split[a][b];[a]palettegen=max_colors=32:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle", "-loop", "0"],
             os.path.join(ASSETS, "demo.gif"))
        film(pngs, kinds, {"type": .05, "wait": .25, "move": .05, "top": 1.8, "group": 1.35, "end": 3.2}, tmp,
             ["-vf", cut + ",format=yuv420p", "-c:v", "libx264", "-crf", "18", "-preset", "slow", "-movflags", "+faststart"], os.path.join(ASSETS, "demo.mp4"))
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
