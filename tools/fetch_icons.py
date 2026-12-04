#!/usr/bin/env python3
"""Take the game's own pictures of what the guide names: spells, feats, items, creatures and the game's interface.

    tools/fetch_icons.py [--data <game>/Data] [--decoder <RE>/tools/ae_assets.py]

Reads the installed game (nothing is written there) through the RE decoder ae_assets.py and writes:

    docs/icons/<hash>.png     one file per distinct picture, named by its content
    images/icons.json         {"spells", "feats", "items", "creatures", "gui": {name: file},
                               "glow": [creatures drawn by particles, shown on a dark tile],
                               "quests": [quests the guide names, which never get a picture]}

What it takes:
- every spell, feat, item and creature whose name occurs in guide.md;
- every picture guide.md asks for by tag: {{gui:Name}}, {{portrait:Name|caption}}, {{banner:Name}} (an entry of
  the interface archive, Gui, by its name), {{item:Name}}, {{creature:Name}}, {{spell:Name}};
- the pictures images/pictures.json puts beside headings ({"headings": {anchor: "kind:Name"}}).

A creature that the game draws only with particles (a Marsh Light) is simulated the way the client does it
(tools/particles.py). tools/build.py places all of it. Needs Pillow.
"""
import argparse
import hashlib
import importlib.util
import io
import json
import re
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import particles  # noqa: E402

OUT = ROOT / "docs" / "icons"
CARRIED = (3, 4, 5, 8, 9, 11)  # ammunition, weapons, armour, goods, coins, ship deeds (the catalog's list)
CREATURE = 2
LARGEST = 48  # px: a creature taller than this is scaled down, nearest neighbour
TAG = re.compile(r"\{\{(\w+):([^}|]+)(?:\|[^}]*)?\}\}")
GUI_KINDS = ("gui", "portrait", "banner")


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
    asked = {}  # kind -> names asked for by tag or heading
    for kind, name in TAG.findall(guide):
        asked.setdefault(kind, set()).add(name.strip())
    placed = json.load(open(ROOT / "images" / "pictures.json", encoding="utf-8"))
    for spec in placed.get("headings", {}).values():
        kind, name = spec.split(":", 1)
        asked.setdefault(kind, set()).add(name)

    def named(name, kind=None):
        if not name:
            return False
        if kind and name in asked.get(kind, ()):
            return True
        return re.search(r"(?<![\w'])%s(?![\w'])" % re.escape(name), TAG.sub("", guide)) is not None

    _, types, _ = assets.table_rows(data, "Data07")
    _, shapes, _ = assets.table_rows(data, "Data09")
    _, spells, _ = assets.table_rows(data, "Data16")
    _, feats, _ = assets.table_rows(data, "Data28")
    _, quests, _ = assets.table_rows(data, "Data29")
    _, emitters, _ = assets.table_rows(data, "Data15")
    _names, ramps, _ = assets.read_ramps(args.data / "Data20")
    anims = {a["id"]: a for a in assets.read_anims(args.data / "Data19")[0]}
    art = assets.Archive(args.data, "Data10")
    gui = assets.Archive(args.data, "Data05")

    OUT.mkdir(parents=True, exist_ok=True)
    pictures, written = {}, set()

    def save(image, shrink=True):
        box = image.getbbox()
        if not box:
            return None
        image = image.crop(box)
        if shrink and max(image.size) > LARGEST:
            image.thumbnail((LARGEST, LARGEST), Image.Resampling.NEAREST)
        buffer = io.BytesIO()
        image.save(buffer, format="PNG", optimize=True)
        blob = buffer.getvalue()
        name = hashlib.sha256(blob).hexdigest()[:16] + ".png"
        (OUT / name).write_bytes(blob)
        written.add(name)
        return name

    def sprite_image(archive, sprite_id, palette=0):
        sprite = assets.Sprite(archive.read(sprite_id))
        return Image.frombytes("RGBA", (sprite.width, sprite.height), bytes(sprite.rgba(ramps[palette])))

    def picture(sprite_id, palette=0):
        """A Shapes sprite cropped to what it draws, as a file name under docs/icons, or None."""
        key = ("shape", sprite_id, palette)
        if key not in pictures:
            try:
                pictures[key] = save(sprite_image(art, sprite_id, palette))
            except Exception:  # a hole in the archive: the guide simply shows no picture
                pictures[key] = None
        if pictures[key]:
            written.add(pictures[key])
        return pictures[key]

    def glow(emitter_id):
        """A creature that is only particles: the emitter simulated as the client runs it."""
        key = ("particles", emitter_id)
        if key not in pictures:
            pictures[key] = None
            if 0 < emitter_id < len(emitters) and emitters[emitter_id].get("img"):
                definition = emitters[emitter_id]
                try:
                    image = particles.frame(definition, sprite_image(art, definition["img"]))
                    pictures[key] = save(image, shrink=False)
                except Exception:
                    pass
        if pictures[key]:
            written.add(pictures[key])
        return pictures[key]

    def of_type(row):
        """-> (file, drawn by particles)"""
        icon = row.get("icon", 0) or 0
        if icon <= 0:
            return None, False
        if row.get("anim", 0):
            animation = anims.get(icon, {})
            sets = animation.get("sets", [])
            pick = next((s for s in sets if s["name"] == "Default" and any(s["sprites"])), None) or \
                next((s for s in sets if any(s["sprites"])), None)
            if pick is None:
                return glow(animation.get("particle", 0)), True
            sprite = next(s for s in pick["sprites"] if s)
        else:
            sprite = shapes[icon].get("shape", -1) if icon < len(shapes) else -1
        if sprite is None or sprite < 0:
            return None, False
        family = row.get("fam", 0)
        field = {4: "w_pal", 5: "ar_pal", 3: "a_pal"}.get(family)
        palette = row.get(field) if field and row.get(field) is not None else row.get("pal", 0)
        palette = palette if isinstance(palette, int) and 0 <= palette < len(ramps) else 0
        return picture(sprite, palette), False

    found = {"spells": {}, "feats": {}, "items": {}, "creatures": {}, "gui": {}}
    glowing = set()
    for row in spells:
        name = str(row.get("name") or "").strip()
        if row.get("use") == 1 and row.get("class") != 4 and named(name, "spell") and row.get("icon"):
            got = picture(row["icon"])
            if got:
                found["spells"][name] = got
    for row in feats:
        name = str(row.get("name") or "").strip()
        if row.get("kind") == "feat" and named(name, "feat") and row.get("icon"):
            got = picture(row["icon"])
            if got:
                found["feats"][name] = got
    for row in types:
        name = str(row.get("name") or "").strip()
        if row.get("fam") == CREATURE and (row.get("n_level") or 0) > 0:
            kind = "creatures"
        elif carried(row) or name in asked.get("item", ()):  # asked for by name: a ship, a deed, a table
            kind = "items"
        else:
            continue
        if name in found[kind] or not named(name, kind[:-1]):
            continue
        got, lit = of_type(row)
        if got:
            found[kind][name] = got
            if lit:
                glowing.add(name)
    for kind in GUI_KINDS:
        for name in sorted(asked.get(kind, ())):
            if name in found["gui"]:
                continue
            try:
                image = sprite_image(gui, gui.by_name(name))
            except Exception as error:
                print("no interface picture %r: %s" % (name, error))
                continue
            got = save(image, shrink=False)
            if got:
                found["gui"][name] = got

    for kind, names in asked.items():
        pool = found["gui"] if kind in GUI_KINDS else found.get(kind + "s", {})
        for name in sorted(names - set(pool)):
            print("asked for but not found: %s:%s" % (kind, name))

    quest_names = sorted({str(q.get("name") or "").strip() for q in quests} - {""})
    for old in OUT.glob("*.png"):
        if old.name not in written:
            old.unlink()
    with open(ROOT / "images" / "icons.json", "w", encoding="utf-8") as file:
        out = {k: dict(sorted(v.items())) for k, v in found.items()}
        out["glow"] = sorted(glowing)
        out["quests"] = [q for q in quest_names if named(q)]
        json.dump(out, file, indent=1, ensure_ascii=False)
        file.write("\n")
    size = sum((OUT / f).stat().st_size for f in written)
    print(", ".join("%d %s" % (len(v), k) for k, v in found.items()),
          "(%d drawn from particles) - %d pictures, %d KB" % (len(glowing), len(written), size // 1024))


if __name__ == "__main__":
    main()
