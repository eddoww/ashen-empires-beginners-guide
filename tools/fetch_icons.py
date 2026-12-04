#!/usr/bin/env python3
"""Take the game's own pictures of what the guide names: spells, feats, items and creatures.

    tools/fetch_icons.py [--data <game>/Data] [--decoder <RE>/tools/ae_assets.py]

Reads the installed game (nothing is written there) through the RE decoder ae_assets.py, keeps only the names
that occur in guide.md, and writes:

    docs/icons/<hash>.png     one file per distinct picture, named by its content
    images/icons.json         {"spells": {name: file}, "feats": {...}, "items": {...}, "creatures": {...},
                               "quests": [every quest the guide names, which a picture must not be put beside]}

tools/build.py puts the pictures beside the names. Run this again after a game patch or after naming new
things in the guide, then build. Needs Pillow.
"""
import argparse
import hashlib
import importlib.util
import io
import json
import os
import re
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "icons"
CARRIED = (3, 4, 5, 8, 9, 11)  # ammunition, weapons, armour, goods, coins, ship deeds (the catalog's list)
CREATURE = 2
LARGEST = 48  # px: a creature taller than this is scaled down, nearest neighbour


def load_decoder(path):
    spec = importlib.util.spec_from_file_location("ae_assets", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def carried(row):
    """What a player can hold: the carried classes, and the class-0 things that can be picked up."""
    family, flags = row.get("fam", 0), row.get("flags", 0)
    if family in CARRIED:
        return not (flags & 0x200 and not flags & 0x30 and not row.get("o_purp", 0))
    return family == 0 and bool(flags & 0x30) and not (flags & 0x201 == 0x201)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path,
                        default=Path.home() / ".local/share/Steam/steamapps/common/Ashen Empires/Data")
    parser.add_argument("--decoder", type=Path, default=Path.home() / "Development/RE/tools/ae_assets.py")
    args = parser.parse_args()
    assets = load_decoder(args.decoder)
    data = str(args.data)

    guide = open(ROOT / "guide.md", encoding="utf-8").read()

    def named(name):
        return bool(name) and re.search(r"(?<![\w'])%s(?![\w'])" % re.escape(name), guide) is not None

    _, types, _ = assets.table_rows(data, "Data07")
    _, shapes, _ = assets.table_rows(data, "Data09")
    _, spells, _ = assets.table_rows(data, "Data16")
    _, feats, _ = assets.table_rows(data, "Data28")
    _, quests, _ = assets.table_rows(data, "Data29")
    _names, ramps, _ = assets.read_ramps(args.data / "Data20")
    anims = {a["id"]: a for a in assets.read_anims(args.data / "Data19")[0]}
    art = assets.Archive(args.data, "Data10")

    OUT.mkdir(parents=True, exist_ok=True)
    pictures, written = {}, set()

    def picture(sprite_id, palette=0):
        """The sprite cropped to what it draws, as a file name under docs/icons, or None."""
        key = (sprite_id, palette)
        if key not in pictures:
            pictures[key] = None
            try:
                sprite = assets.Sprite(art.read(sprite_id))
                image = Image.frombytes("RGBA", (sprite.width, sprite.height), bytes(sprite.rgba(ramps[palette])))
            except Exception:  # a hole in the archive: the guide simply shows no picture
                return None
            box = image.getbbox()
            if box:
                image = image.crop(box)
                if max(image.size) > LARGEST:
                    image.thumbnail((LARGEST, LARGEST), Image.Resampling.NEAREST)
                buffer = io.BytesIO()
                image.save(buffer, format="PNG", optimize=True)
                blob = buffer.getvalue()
                name = hashlib.sha256(blob).hexdigest()[:16] + ".png"
                (OUT / name).write_bytes(blob)
                pictures[key] = name
        if pictures[key]:
            written.add(pictures[key])
        return pictures[key]

    def of_type(row):
        icon = row.get("icon", 0) or 0
        if icon <= 0:
            return None
        if row.get("anim", 0):
            sets = anims.get(icon, {}).get("sets", [])
            pick = next((s for s in sets if s["name"] == "Default" and s["sprites"]), None) or \
                next((s for s in sets if s["sprites"]), None)
            sprite = pick["sprites"][0] if pick else -1
        else:
            sprite = shapes[icon].get("shape", -1) if icon < len(shapes) else -1
        if sprite is None or sprite < 0:
            return None
        family = row.get("fam", 0)
        field = {4: "w_pal", 5: "ar_pal", 3: "a_pal"}.get(family)
        palette = row.get(field) if field and row.get(field) is not None else row.get("pal", 0)
        palette = palette if isinstance(palette, int) and 0 <= palette < len(ramps) else 0
        return picture(sprite, palette)

    found = {"spells": {}, "feats": {}, "items": {}, "creatures": {}}
    for row in spells:
        name = str(row.get("name") or "").strip()
        if row.get("use") == 1 and row.get("class") != 4 and named(name) and row.get("icon"):
            got = picture(row["icon"])
            if got:
                found["spells"][name] = got
    for row in feats:
        name = str(row.get("name") or "").strip()
        if row.get("kind") == "feat" and named(name) and row.get("icon"):
            got = picture(row["icon"])
            if got:
                found["feats"][name] = got
    for row in types:
        name = str(row.get("name") or "").strip()
        if not named(name):
            continue
        kind = "creatures" if row.get("fam") == CREATURE and (row.get("n_level") or 0) > 0 else \
            "items" if carried(row) else None
        if kind and name not in found[kind]:
            got = of_type(row)
            if got:
                found[kind][name] = got

    quest_names = sorted({str(q.get("name") or "").strip() for q in quests} - {""})
    for old in OUT.glob("*.png"):
        if old.name not in written:
            old.unlink()
    with open(ROOT / "images" / "icons.json", "w", encoding="utf-8") as file:
        out = {k: dict(sorted(v.items())) for k, v in found.items()}
        out["quests"] = [q for q in quest_names if named(q)]
        json.dump(out, file, indent=1, ensure_ascii=False)
        file.write("\n")
    size = sum((OUT / f).stat().st_size for f in written)
    print(", ".join("%d %s" % (len(v), k) for k, v in found.items()), "- %d pictures, %d KB" % (len(written), size // 1024))


if __name__ == "__main__":
    main()
