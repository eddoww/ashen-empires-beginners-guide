#!/usr/bin/env python3
"""Shrink the guide's own screenshots, images/own/*.png, into docs/img the way tools/fetch_images.py does
the borrowed ones: a WebP of at most 1400 pixels across and a thumbnail of at most 240 high, as
docs/img/o-<name>.webp and docs/img/o-<name>.t.webp. A "::: pictures" line "own <name>.png | caption" shows one.

    tools/own_images.py

Nothing is downloaded and the manifest is not touched. Needs ImageMagick ("magick").
"""
import os, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "images", "own")
OUT = os.path.join(ROOT, "docs", "img")


def main():
    os.makedirs(OUT, exist_ok=True)
    done = 0
    for name in sorted(os.listdir(SRC)):
        stem, ending = os.path.splitext(name)
        if ending.lower() not in (".png", ".jpg", ".jpeg", ".webp"):
            continue
        raw = os.path.join(SRC, name)
        full, thumb = os.path.join(OUT, "o-%s.webp" % stem), os.path.join(OUT, "o-%s.t.webp" % stem)
        # Written again whenever the screenshot is newer, so that a re-annotated picture replaces the old one.
        for path, size, quality in ((full, "1400x1400>", "82"), (thumb, "360x240>", "78")):
            if not os.path.exists(path) or os.path.getmtime(path) < os.path.getmtime(raw):
                subprocess.run(["magick", raw + "[0]", "-resize", size, "-quality", quality, path], check=True)
        done += 1
    print(done, "screenshots of our own")


main()
