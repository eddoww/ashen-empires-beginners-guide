#!/usr/bin/env python3
"""Write the site under docs/ from guide.md and images/manifest.json.

    tools/build.py

guide.md is the whole guide as one text. It is cut into pages at its second-level headings (PAGES says which
heading goes on which page). Every row of a table headed "Quest" gets the links to that quest's walkthroughs
and, folded away under it, the pictures those walkthroughs show. A "::: pictures" block in the text becomes a
row of pictures. Needs the Python package "markdown".
"""
import datetime
import html
import json
import os
import re
import struct

import markdown
from markdown.extensions.toc import slugify

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs")

# The site's name, and what a search engine shows under it.
TITLE = "The Ashen Empires guide"
ABOUT = ("A players' guide to Ashen Empires: the route from Valinor to level 50 quest by quest, every boss and "
         "where it is, gear, spells, trades, followers, events and how the game works.")

# The menu, group by group: (group, [(file name, name in the menu, the guide's second-level headings that go on
# the page; "" is what precedes the first)]).
MENU = [
    ("The route", [
        ("index", "Start here", ["", "The route in one page"]),
        ("character", "Your character", ["Your character: build and town"]),
        ("valinor", "Valinor, level 1 to 10", ["Valinor, level 1 to 10"]),
        ("mainland", "The mainland and the patron", ["Your first ten minutes on the mainland",
                                                     "The patron: your main source of levels",
                                                     "Worth a portal trip, whichever town you chose"]),
        ("krog", "Krog", ["Krog and the Black Swamp"]),
        ("silvest", "Silvest", ["Silvest and the Silvest Valley"]),
        ("whisperdale", "Whisperdale", ["Whisperdale and the Darkwoods"]),
        ("after", "Level 25 to 50", ["Level 25 to 50: after your starting region"]),
        ("level40", "Level 40 and up", ["Level 40 on: the Trading Mercenary",
                                        "The Parian Warlords, from start to finish"]),
    ]),
    ("Look it up", [
        ("gear", "What to wear", ["What to wear from level 8 to 25",
                                  "What to wear at any level: the Gear Optimizer"]),
        ("patroncreatures", "Patron creatures", ["Where the patron creatures live"]),
        ("bosses", "Bosses", ["Bosses"]),
        ("events", "Events through the year", ["Events through the year"]),
        ("expansions", "Expansions and VIP", ["The expansions: what each one opens"]),
        ("requirements", "What quests ask of you", ["What all the quests ask of you"]),
    ]),
    ("How things work", [
        ("basics", "How the game works", ["How the game works"]),
        ("followers", "Followers and taming", ["Followers: taming and Leadership"]),
        ("magic", "Magic: every spell", ["Magic: every spell, school by school"]),
    ]),
    ("Trades", [
        ("trades", "Trades and Taskmasters", ["Trades: how they work"]),
        ("tradesgear", "Making gear", ["Trades: making gear"]),
        ("tradesrest", "Potions, food and the rest", ["Trades: potions, food and the rest"]),
    ]),
    ("About", [
        ("about", "Credits", ["Credits"]),
    ]),
]
PAGES = [page for _, pages in MENU for page in pages]
# "Previous" and "next" at the foot of a page follow the menu, except where the reader's way does not: the three
# towns are a choice of one, so each leads on to what comes after all three.
TOWNS = ["krog", "silvest", "whisperdale"]
STEPS = {"mainland": (["valinor"], TOWNS), "krog": (["mainland"], ["after"]), "silvest": (["mainland"], ["after"]),
         "whisperdale": (["mainland"], ["after"]), "after": (TOWNS, ["level40"])}
# Pages that were merged into others: their old addresses lead to where the content went, (page, {a section
# that went to another page: that page}).
MOVED = {"howto": ("basics", {}),
         "veterans": ("character", {"the-parian-warlords-from-start-to-finish": "level40"})}
# Besides quests, the first cell of a table with one of these headings can be found by the search. "For" heads
# the tables of what quests ask: their rows name a quest, or several, and are found as quests.
FOUND = {"Boss": "boss", "Creature": "creature", "Spell": "spell", "Feat": "feat", "For": "quest",
         "Item": "item", "Totem": "item", "Tool": "item", "Container": "item", "Potion": "item", "Food": "item",
         "Drink": "item", "Tome": "item", "Bag": "item", "Dish": "item", "Fish": "item", "Build": "build",
         "Event": "event"}
# The first letter of a found row's anchor, kind by kind, and what the search calls a hit of that kind.
LETTER = {"boss": "b", "creature": "c", "spell": "s", "feat": "f", "quest": "q", "item": "i", "build": "u",
          "event": "e"}
KINDS = {"boss": "Boss", "creature": "Creature", "spell": "Spell", "feat": "Feat", "quest": "Quest", "item": "Item",
         "build": "Build", "event": "Event"}
# A page's own line for search engines, where its first paragraph does not say what the page is.
DESCRIBED = {
    "mainland": "What to do in your first ten minutes in Krog, Silvest or Whisperdale, how the patron's missions level "
                "you to 40, and the quests worth a portal trip.",
    "valinor": "Valinor, the island every character starts on, quest by quest from level 1 to 10: which trainer to "
               "take, the order, and what to carry to the mainland.",
    "gear": "What to wear from level 8 to 25, slot by slot, and the Gear Optimizer's ready builds for every other level.",
}
# Pages whose tables repeat what has its home elsewhere: their rows come last among the search's hits.
ASIDE = {"requirements"}
# Words players type that no heading or row is named by -> the anchor of the section, or of the row, that answers
# them.
ALSO = {
    "Cerberus (Lord Cerebus)": "b-lord-cerebus",
    "Calendar of events, New Year": "events-through-the-year",
    "Quest requirements": "what-all-the-quests-ask-of-you",
    "Night elf, human, orc": "race",
    "Hotbar, keyboard, shortcuts": "the-keys",
    "Party: how to form one": "talking-parties-and-guilds",
    "Selling and buying": "shops-the-bank-and-trading",
    "Backpack and inventory": "bags",
    "Meaty Roast, Pure Water": "summoned-bosses-what-to-bring",
    "Minotaur Island": "the-lair-of-minos",
    "Fishing, the trade": "fishing-or-fly-casting",
    "Knights of Talazar": "knight-of-talazar-every-month",
    "Pickaxe, fishing pole and other tools": "all-trades-in-one-view",
    "DTM (Dransik Trading Mercenary)": "level-40-on-the-trading-mercenary",
    "Mercenary missions": "level-40-on-the-trading-mercenary",
    "Roycroft, and how to get there": "getting-there-the-first-time",
    "Raft and boats": "tides-of-fate-boats",
    "Sailing": "tides-of-fate-boats",
    "Soulstone": "talazars-revenge-the-north",
    "Tokens and the store": "the-expansions-what-each-one-opens",
    "Subscription (VIP)": "vip-the-subscription",
    "PvP and the servers": "choosing-a-server",
    "Pets": "followers-taming-and-leadership",
    "Bind point, spawn gate": "death",
    "Respawn, grave": "death",
    "Align with a town": "which-town",
    "Alignment: good, neutral, evil": "lotor-talazar-or-neither",
    "Maroven (Meroven) and the evil towns": "lotor-talazar-or-neither",
    "Orb reset": "orbs",
    "Stats and attributes": "the-four-attributes",
    "XP, exp: the experience pool": "the-experience-pool",
    "Sextant and coordinates": "travel",
    "Portals": "travel",
    "Hot bars": "the-keys",
    "Controls": "the-keys",
    "Repair": "mending-your-gear",
    "Dispel, and stacking buffs": "buffs-which-strips-which",
    "Fresh Mead, Evil Galls and other offerings": "summoned-bosses-what-to-bring",
    "Beginner: the first hour": "valinor-level-1-to-10",
    "Runes": "casting-a-spell",
    "Hunter's Handbook": "knowing-what-you-face",
    "Bank": "shops-the-bank-and-trading",
    "Guilds and parties": "talking-parties-and-guilds",
    "Double experience": "power-hours-and-spawn-increase",
    "Strip a buff": "buffs-which-strips-which",
    "Spells": "magic-every-spell-school-by-school",
    "Totem of the Wolf Pup": "totems",
    "Nautical Knowhow: your first sail": "tides-of-fate-boats",
}

SOURCE = {"aeguides": "AE Guides", "wiki": "Ashen Empires Wiki"}


def strip(text):
    return html.unescape(re.sub(r"<[^>]+>", "", text)).strip()


def quest_key(cell):
    """The quest a table's first cell names: "War, the goblins" and "Honor in Battle, and five more" are one each."""
    return re.split(r", (?:and|first|the|last|to its)\b", strip(cell))[0].strip()


def figure(picture):
    caption = picture.get("caption") or ""
    if picture["from"] == "own":  # a screenshot of our own: no source to credit, no badge
        return ('<a class="pic" href="img/%s.webp" data-cap="%s"><img loading="lazy" src="img/%s.t.webp" alt="">'
                '<span>%s</span></a>') % (picture["key"], html.escape(caption, True), picture["key"],
                                          html.escape(caption))
    credit = SOURCE[picture["from"]]
    if picture.get("by"):
        credit += ", uploaded by " + picture["by"] + ", CC BY-SA"
    return ('<a class="pic" href="img/%s.webp" data-credit="%s" data-page="%s" data-cap="%s">'
            '<img loading="lazy" src="img/%s.t.webp" alt=""><span>%s</span><i>%s</i></a>') % (
        picture["key"], html.escape(credit, True), html.escape(picture["page"], True), html.escape(caption, True),
        picture["key"], html.escape(caption), SOURCE[picture["from"]].split(" ")[0]
        if picture["from"] == "aeguides" else "Wiki")


def prose_galleries(text, extra):
    """Each "::: pictures" block of the guide -> a row of pictures. A line names its picture the way
    tools/collect_images.py noted it in the manifest's extras: the wiki's file name, or the path in AE Guides."""
    known = {}
    for picture in extra:
        name = picture.get("file") or picture.get("url", "").split("/Images/", 1)[-1].replace("%20", " ")
        known.setdefault((picture["from"], name), picture)

    def gallery(block):
        row = []
        for line in block.group(1).strip().split("\n"):
            if not line.strip():
                continue
            source, _, rest = line.strip().partition(" ")
            if "|" not in rest:
                raise SystemExit('a "::: pictures" line needs "source name | caption": %s' % line.strip())
            name, caption = [part.strip() for part in rest.split("|")][:2]
            if source == "own":  # images/own/<name>, shrunk into docs/img by tools/own_images.py
                key = "o-" + os.path.splitext(name)[0]
                for ending in (".webp", ".t.webp"):
                    if not os.path.exists(os.path.join(ROOT, "docs", "img", key + ending)):
                        raise SystemExit("no picture docs/img/%s%s for: %s (run tools/own_images.py)"
                                         % (key, ending, line.strip()))
                row.append(figure({"from": "own", "key": key, "caption": caption}))
                continue
            picture = known.get((source, name.split("Images/", 1)[-1] if source == "aeguides" else name))
            if picture is None:
                raise SystemExit("no picture in the manifest for: %s (run tools/collect_images.py)" % line.strip())
            if not picture.get("missing"):
                row.append(figure(dict(picture, caption=caption)))
        return '\n<div class="pics prose">%s</div>\n' % "".join(row).replace(' loading="lazy"', "")

    return re.sub(r"^::: pictures\n([\s\S]*?)\n:::$", gallery, text, flags=re.M)


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def level_of(cell):
    """What the search shows as a row's level: the number or range a Level cell begins with, nothing otherwise."""
    found = re.match(r"(?:about )?(\d+(?: to \d+)?)", strip(cell), re.I)
    return found.group(1) if found else ""


def quest_tables(body, page, quests, index):
    """Give each quest row its links and its pictures, and note it for the search."""

    def table(found):
        whole = found.group(0)
        heads = re.findall(r"<th[^>]*>([\s\S]*?)</th>", whole)
        if heads and strip(heads[0]) in FOUND:
            return re.sub(r"<tr>([\s\S]*?)</tr>", named(FOUND[strip(heads[0])], heads), whole)
        if not heads or strip(heads[0]) != "Quest":
            return whole
        level_at = next((i for i, h in enumerate(heads) if strip(h) == "Level"), None)

        def row(found_row):
            cells = re.findall(r"<td[^>]*>([\s\S]*?)</td>", found_row.group(1))
            if not cells:
                return found_row.group(0)
            name = quest_key(cells[0])
            anchor, again = "q-" + slug(strip(cells[0])), 1
            while anchor in seen:  # the quest named a second time on the page
                again += 1
                anchor = "q-%s-%d" % (slug(strip(cells[0])), again)
            seen.add(anchor)
            entry = {"n": strip(cells[0]), "p": page, "a": anchor,
                     "l": level_of(cells[level_at]) if level_at is not None else ""}
            if page in ASIDE:
                entry["x"] = 1
            index.append(entry)
            quest = quests.get(name)
            links, pictures = "", ""
            if quest:
                where = [(quest.get("aeguides"), "AE Guides"), (quest.get("wiki"), "Wiki")]
                links = " · ".join('<a href="%s">%s</a>' % (html.escape(u, True), t) for u, t in where if u)
                shown = [p for p in quest["pictures"] if not p.get("missing")]
                if shown:
                    pictures = ('<tr class="pr"><td colspan="%d"><details><summary>%d pictures of %s</summary>'
                                '<div class="pics">%s</div></details></td></tr>') % (
                        len(cells), len(shown), html.escape(name), "".join(figure(p) for p in shown))
            first = cells[0] + ('<span class="src">%s</span>' % links if links else "")
            rest = "".join("<td>%s</td>" % c for c in cells[1:])
            return '<tr id="%s"%s><td>%s</td>%s</tr>%s' % (anchor, ' class="has-pr"' if pictures else "", first, rest,
                                                          pictures)

        return re.sub(r"<tr>([\s\S]*?)</tr>", row, whole)

    def named(kind, heads):
        """A row of a table of bosses, creatures, spells or things: an anchor, and an entry in the search."""
        level_at = next((i for i, h in enumerate(heads) if strip(h) == "Level"), None)

        def row(found_row):
            cells = re.findall(r"<td[^>]*>([\s\S]*?)</td>", found_row.group(1))
            name = strip(cells[0]) if cells else ""
            if not name:
                return found_row.group(0)
            anchor = LETTER[kind] + "-" + slug(name)
            if anchor in seen:  # named a second time on the page: the first one is the one to find
                return found_row.group(0)
            seen.add(anchor)
            entry = {"n": re.sub(r" \(.*$", "", name) if kind == "item" else name, "p": page, "a": anchor, "k": kind,
                     "l": level_of(cells[level_at]) if level_at is not None and level_at < len(cells) else ""}
            if page in ASIDE:
                entry["x"] = 1
            index.append(entry)
            return '<tr id="%s">%s</tr>' % (anchor, found_row.group(1))

        return row

    seen = set()
    return re.sub(r"<table>[\s\S]*?</table>", table, body)


def framed(body):
    """Every table in a box that can scroll sideways. The box says how many columns the table has, and the first
    cell of a row keeps its picture and its name together. A table of four columns or more, or of three with long
    cells, is marked "stack": each cell carries its column's heading, so that a narrow screen can show a row as a
    block of labelled lines, short cells side by side."""

    def table(found):
        whole = found.group(0)
        heads = [strip(h) for h in re.findall(r"<th[^>]*>([\s\S]*?)</th>", whole)]
        rows = [cells for cells in (re.findall(r"<td[^>]*>([\s\S]*?)</td>", one)
                                    for one in re.findall(r'<tr(?![^>]*class="pr")[^>]*>[\s\S]*?</tr>', whole)) if cells]
        longest = max((len(strip(cell)) for cells in rows for cell in cells[1:]), default=0)
        # Key, What, Key, What keeps its shape
        stack = len(set(heads)) == len(heads) and (len(heads) >= 4 or (len(heads) == 3 and longest > 90))
        # a first column of levels or counts needs its heading to make sense as a block's title
        numbered = stack and bool(rows) and all(re.match(r"\d", strip(cells[0])) for cells in rows)

        def row(found_row):
            if 'class="pr"' in found_row.group(1):
                return found_row.group(0)
            at = [0]

            def cell(found_cell):
                i, inner = at[0], found_cell.group(2)
                at[0] += 1
                more = ""
                if stack and (i > 0 or numbered) and i < len(heads) and heads[i]:
                    more = ' data-label="%s"' % html.escape(heads[i], True)
                    if i > 0 and len(strip(inner)) <= 14 and "<img" not in inner:
                        more += ' class="s"'
                if i == 0 and inner.startswith('<img class="gi'):
                    picture, _, rest = inner.partition(">")
                    inner = '<span class="nm">%s><span>%s</span></span>' % (picture, rest)
                return "<td%s%s>%s</td>" % (found_cell.group(1), more, inner)

            return "<tr%s>%s</tr>" % (found_row.group(1), re.sub(r"<td([^>]*)>([\s\S]*?)</td>", cell, found_row.group(2)))

        slim = " slim" if rows and max(len(strip(cells[0])) for cells in rows) <= 12 else ""  # numbers, single words
        whole = re.sub(r"<tr([^>]*)>([\s\S]*?)</tr>", row, whole)
        return '<div class="tw c%d%s%s">%s</div>' % (min(len(heads), 7), " stack" if stack else "", slim, whole)

    return re.sub(r"<table>[\s\S]*?</table>", table, body)


def jumps(body, page, index):
    """A "::: jump" line of the guide -> links to the sections under the heading it stands under; "::: jump Boss"
    -> every boss of the page's tables, band by band, each a link to its row."""

    def links(found):
        at, kind = found.start(), found.group(1)
        if kind:
            if kind not in FOUND:
                raise SystemExit('"::: jump %s": no table is headed "%s" (see FOUND in tools/build.py)' % (kind, kind))
            named = {entry["a"]: entry for entry in index if entry["p"] == page and entry.get("k") == FOUND[kind]}
            bands, band = [], None
            for mark in re.finditer(r'<h3 id="([^"]+)">([\s\S]*?)</h3>|<tr id="(%s-[^"]+)"' % LETTER[FOUND[kind]], body):
                if mark.group(1):
                    band = (mark.group(1), strip(mark.group(2)), [])
                    bands.append(band)
                elif mark.group(3) in named:
                    if band is None:
                        raise SystemExit('"::: jump %s": the table of %s stands before the first "### " heading'
                                         % (kind, named[mark.group(3)]["n"]))
                    band[2].append('<a href="#%s">%s <small>%s</small></a>' % (
                        mark.group(3), html.escape(named[mark.group(3)]["n"]), html.escape(named[mark.group(3)]["l"])))
            return '<div class="jump by">%s</div>' % "".join(
                '<p><b><a href="#%s">%s</a></b> %s</p>' % (anchor, html.escape(title), " ".join(rows))
                for anchor, title, rows in bands if rows)
        end = re.search(r"<h[23] ", body[at:])
        part = body[at:at + end.start()] if end else body[at:]
        under = re.findall(r'<h4 id="([^"]+)">([\s\S]*?)</h4>', part)
        if not under:
            raise SystemExit('a "::: jump" line on the page "%s" has no "#### " sections under it to link to' % page)
        return '<p class="jump">%s</p>' % " ".join('<a href="#%s">%s</a>' % (anchor, html.escape(strip(title)))
                                                   for anchor, title in under)

    return re.sub(r'<div class="jump" data-of="([^"]*)"></div>', links, body)


def callouts(body):
    """A quotation that begins with a bold word ("Warning.", "Tip.", "Veterans.") is a box of that kind."""
    def box(found):
        kind = re.sub(r"[^a-z]", "", found.group(1).lower())
        return '<blockquote class="note note-%s">\n<p><strong>' % kind + found.group(1)
    return re.sub(r"<blockquote>\s*<p><strong>(Warning|Tip|Veterans)", box, body)


# Names too general to take the game's picture of the same name: a patron's "Ring" is not the plain Ring.
NOT_PICTURED = {"Amulet", "Ash", "Boots", "Cape", "Cloak", "Cloth", "Crystal", "Gem", "Helm", "Leather", "Mortar",
                "Necklace", "Pants", "Pendant", "Plank", "Pole", "Ring", "Rose", "Shield", "Staff", "String", "Tunic",
                "Blacksmith", "Guard", "King", "Mage", "Man"}


def load_icons():
    """images/icons.json (tools/fetch_icons.py) -> ({name: (kind, file)} for names found in the text, where a
    spell wins over a feat, an item, a creature; the whole file as read)."""
    path = os.path.join(ROOT, "images", "icons.json")
    if not os.path.exists(path):
        return {}, {}
    found = json.load(open(path, encoding="utf-8"))
    glowing = set(found.get("glow", []))
    icons = {}
    for kind in ("creatures", "items", "feats", "spells"):
        for name, file in found.get(kind, {}).items():
            if name not in NOT_PICTURED:
                icons[name] = ("glow" if name in glowing else kind, file)
    return icons, found


TAG = re.compile(r"\{\{(\w+):([^}|]+)(?:\|([^}]*))?\}\}")
POOL = {"gui": "gui", "portrait": "gui", "banner": "gui", "item": "items", "creature": "creatures",
        "spell": "spells", "feat": "feats"}
SIZES = {}


def size(file):
    """Width and height of one of the game's pictures, read from the head of its PNG file."""
    if file not in SIZES:
        try:
            with open(os.path.join(OUT, "icons", file), "rb") as png:
                SIZES[file] = struct.unpack(">II", png.read(24)[16:24])
        except (OSError, struct.error):
            SIZES[file] = (0, 0)
    return SIZES[file]


def game_picture(look, file, name="", grow=1):
    """The <img> of one of the game's pictures. Its size is written out, so that the page does not jump while
    the pictures load; a name is given only where it tells the reader something (an item, a creature, a spell)."""
    wide, high = size(file)
    sized = ' width="%d" height="%d"' % (wide * grow, high * grow) if wide else ""
    if grow > 1:
        sized += ' style="height:%dpx;max-height:none"' % (high * grow)
    title = ' title="%s"' % html.escape(name, True) if name else ""
    return '<img class="gi gi-%s" src="icons/%s" alt=""%s%s>' % (look, file, sized, title)


def picture_tag(kind, name, found, caption=None, heading=False):
    """The picture asked for by kind and name ("" when the game has none)."""
    file = found.get(POOL.get(kind, ""), {}).get(name)
    if not file:
        return ""
    look = "glow" if kind == "creature" and name in found.get("glow", []) else kind
    if kind == "gui" and name.startswith(("Plr_", "Race_")):
        look = "gui gi-person"
    tall = size(file)[1]
    img = game_picture(look, file, name if POOL[kind] != "gui" else "", 2 if heading and 0 < tall < 20 else 1)
    if caption:
        return '<span class="gp">%s<small>%s</small></span>' % (img, html.escape(caption))
    return img


def picture_tags(text, found):
    """{{kind:Name}} and {{kind:Name|caption}} in the guide's text -> the game's picture."""
    return TAG.sub(lambda m: picture_tag(m.group(1), m.group(2).strip(), found, m.group(3)), text)


def heading_pictures(body, found, headings):
    """images/pictures.json: a picture before the heading of each anchor named there. One too wide to stand in
    a line of text (a logo with its own lettering) goes under the heading instead."""
    def put(m):
        spec = headings.get(m.group(2))
        if not spec:
            return m.group(0)
        kind, name = spec.split(":", 1)
        file = found.get(POOL.get(kind, ""), {}).get(name)
        picture = picture_tag(kind, name, found, heading=True)
        if file and kind == "gui" and size(file)[0] > 64:
            return '<h%s id="%s">%s</h%s>\n<p class="under">%s</p>' % (m.group(1), m.group(2), m.group(3), m.group(1),
                                                                    picture_tag(kind, name, found))
        return '<h%s id="%s">%s%s</h%s>' % (m.group(1), m.group(2), picture, m.group(3), m.group(1))
    return re.sub(r'<h([234]) id="([^"]+)">([\s\S]*?)</h\1>', put, body)


def with_icons(body, icons, quests):
    """Put the game's own picture before a name: a bold name anywhere, and a table cell that begins with one.
    A column takes pictures as a whole or not at all: the first column always (unless it names quests), another
    one when at least half of its cells begin with a name. A cell that begins with the name of a quest is left
    alone (several quests share their name with an item)."""
    if not icons:
        return body
    names = sorted(icons, key=len, reverse=True)
    starts = re.compile(r"(%s)(?=$|[,;:.]| \()" % "|".join(re.escape(n) for n in names))

    def img(name):
        kind, file = icons[name]
        return game_picture(kind, file, name)

    def bold(found):
        name = strip(found.group(1))
        return (img(name) if name in icons else "") + found.group(0)

    body = re.sub(r"<strong>([\s\S]*?)</strong>", bold, body)

    def table(found):
        whole = found.group(0)
        heads = [strip(h) for h in re.findall(r"<th[^>]*>([\s\S]*?)</th>", whole)]
        skip_first = bool(heads) and heads[0] == "Quest"
        named_first = bool(heads) and heads[0] in FOUND  # a boss or a creature, even when a quest bears its name
        kinds = {i for i, h in enumerate(heads) if h.startswith("Kind")}  # "Goblin" there is a kind, not a creature

        def wanted(index, inner):
            if (skip_first and index == 0) or index in kinds or inner.startswith('<img class="gi'):
                return None
            match = starts.match(strip(inner))
            if not match or (match.group(1) in quests and not (named_first and index == 0)):
                return None
            return match.group(1)

        filled, hits = {}, {}
        for one in re.findall(r"<tr>[\s\S]*?</tr>", whole):
            for index, inner in enumerate(re.findall(r"<td[^>]*>([\s\S]*?)</td>", one)):
                if strip(inner):
                    filled[index] = filled.get(index, 0) + 1
                    if wanted(index, inner):
                        hits[index] = hits.get(index, 0) + 1
        columns = {i for i in hits if i == 0 or hits[i] * 2 >= filled[i]}

        def row(found_row):
            at = [0]

            def cell(found_cell):
                index, inner = at[0], found_cell.group(2)
                at[0] += 1
                name = wanted(index, inner) if index in columns else None
                if not name:
                    return found_cell.group(0)
                return "%s%s%s</td>" % (found_cell.group(1), img(name), inner)

            return re.sub(r"(<td[^>]*>)([\s\S]*?)</td>", cell, found_row.group(0))

        return re.sub(r"<tr>[\s\S]*?</tr>", row, whole)

    return re.sub(r"<table>[\s\S]*?</table>", table, body)


def cut(whole):
    """The guide's HTML as {second-level heading: its part}, "" being what comes before the first."""
    parts, marks = {}, list(re.finditer(r'<h2 id="([^"]+)">([\s\S]*?)</h2>', whole))
    parts[""] = whole[:marks[0].start()] if marks else whole
    for at, mark in enumerate(marks):
        parts[strip(mark.group(2))] = whole[mark.start():marks[at + 1].start() if at + 1 < len(marks) else len(whole)]
    return parts


ICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect x='7' y='7' "
        "width='18' height='18' rx='3' fill='%238a4b12' transform='rotate(45 16 16)'/%3E%3C/svg%3E")


def layout(page, title, body, sections, older, newer, credits_line):
    """One page. A page of one chapter is titled by that chapter; a page of several by its name in the menu."""
    menu = []
    for group, pages in MENU:
        menu.append('<li class="group"><span>%s</span><ul>' % group)
        for name, label, _ in pages:
            here = name == page
            menu.append('<li%s><a href="%s.html"%s>%s</a>' % (' class="here"' if here else "", name,
                                                             ' aria-current="page"' if here else "", label))
            if here and sections:
                menu.append("<ul>%s</ul>" % "".join('<li class="l%d"><a href="#%s">%s</a></li>' % s for s in sections))
            menu.append("</li>")
        menu.append("</ul></li>")
    step = "".join('<a class="older" href="%s.html">&larr; %s</a>' % one for one in older)
    step += '<span class="newer">%s</span>' % "".join('<a href="%s.html">%s &rarr;</a>' % one for one in newer)
    home = page == "index"
    if body.lstrip().startswith("<h2") and len(re.findall(r"<h2 ", body)) == 1:
        body = re.sub(r'<h2 id="([^"]+)">([\s\S]*?)</h2>', r'<h1 id="\1">\2</h1>', body, count=1)
        head = ""
    else:
        head = "<h1>%s</h1>\n" % html.escape(title)
    first = re.search(r"<p(?: class=\"lead\")?>([\s\S]*?)</p>", body)
    about = ABOUT if home or not first else re.sub(r"\s+", " ", strip(first.group(1)))
    about = DESCRIBED.get(page, about)
    if len(about) > 158:
        about = about[:156].rsplit(" ", 1)[0].rstrip(",;:") + " ..."
    head_title = TITLE if home else "%s - %s" % (title, TITLE)
    return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>%(head_title)s</title>
<meta name="description" content="%(about)s">
<meta property="og:title" content="%(head_title)s">
<meta property="og:description" content="%(about)s">
<meta property="og:type" content="article">
<link rel="icon" href="%(icon)s">
<link rel="stylesheet" href="style.css">
<noscript><style>#menu, .find, #top { display: none } header .site { display: block } nav { display: block; position: static; width: auto; max-height: none; box-shadow: none; border: 0 } @media (max-width: 1200px) { .frame { flex-direction: column } nav { order: 2; flex: none; align-self: stretch; padding: 1rem; border-top: 1px solid var(--line) } }</style></noscript>
</head>
<body class="page-%(page)s">
<a class="skip" href="#main">Skip to the text</a>
<header>
<button id="menu" aria-label="Menu" aria-expanded="false" aria-controls="nav">&#9776;</button>
<a class="site" href="index.html">%(site)s</a>
<div class="find"><input id="find" type="search" role="combobox" aria-autocomplete="list" aria-expanded="false" placeholder="Find a quest, boss, creature, spell, item ..." autocomplete="off" aria-label="Search the guide" aria-controls="found"><ul id="found" role="listbox" aria-label="Search results"></ul></div>
</header>
<div class="frame">
<nav id="nav" aria-label="The guide's pages"><ul>%(menu)s</ul></nav>
<main id="main">
%(head)s%(body)s
<p class="step">%(step)s</p>
<footer>%(credits)s</footer>
</main>
</div>
<a id="top" href="#" aria-label="Back to the top">&uarr;</a>
<div id="box" role="dialog" aria-modal="true" aria-label="Picture" hidden><button id="shut" aria-label="Close">&times;</button><button id="prev" aria-label="Previous">&lsaquo;</button><img alt=""><button id="next" aria-label="Next">&rsaquo;</button><p></p></div>
<script src="quests.js"></script>
<script src="app.js"></script>
</body>
</html>
""" % {"head_title": html.escape(head_title, True), "site": TITLE, "page": page, "icon": ICON,
       "about": html.escape(about, True), "menu": "".join(menu), "body": body, "step": step, "credits": credits_line,
       "head": head}


def moved(to, parts):
    """A page that is gone: its address sends the reader on to where its content went, section and all."""
    return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(site)s</title>
<script>location.replace((%(parts)s[location.hash.slice(1)] || "%(to)s") + ".html" + location.hash);</script>
<meta http-equiv="refresh" content="0; url=%(to)s.html">
<link rel="canonical" href="%(to)s.html">
</head>
<body><p>This page has moved: <a href="%(to)s.html">%(to)s.html</a>.</p></body>
</html>
""" % {"site": html.escape(TITLE), "to": to, "parts": json.dumps(parts)}


def once(index):
    """The search's entries without doubles: a quest, a boss or a spell named in several tables is found where
    the menu has it first, and a table that only repeats it (ASIDE) never takes its place."""
    seen, kept = set(), []
    for entry in sorted(index, key=lambda e: e.get("x", 0)):  # stable: the menu's order within each
        key = (entry.get("k") or "quest", entry["n"].lower())
        if not entry.get("h"):
            if key in seen:
                continue
            seen.add(key)
        kept.append(entry)
    return kept


def broken_links(pages):
    """Every link inside the site ({file name: its HTML}) whose page, anchor or picture file does not exist, as
    (page, link)."""
    ids = {name: set(re.findall(r'\bid="([^"]+)"', text)) for name, text in pages.items()}
    lost = []
    for name, text in pages.items():
        for target, anchor in re.findall(r'href="([^"#:]*\.html)?#([^"]*)"', text):
            if anchor and anchor not in ids.get(target or name, set()):
                lost.append((name, (target or "") + "#" + anchor))
        for target in re.findall(r'href="([^"#:/]+\.html)"', text):
            if target not in pages and target[:-5] not in MOVED:
                lost.append((name, target))
        for file in set(re.findall(r'(?:src|href)="((?:img|icons)/[^"]+)"', text)):
            if not os.path.exists(os.path.join(OUT, file)):
                lost.append((name, file))
    return sorted(set(lost))


UNTIL = {}  # the anchor of a dated section -> its last day


def dated(text):
    """A section whose first line is "<!-- until 2027-02-14 -->" is left out once that day has passed; until
    then the page carries the date, and the reader's browser hides the section from that day on. Nothing outside
    the section may link to it."""
    mark = re.compile(r"^(#{2,4}) (.*)\n\n<!-- until (\d{4}-\d\d-\d\d) -->\n", re.M)
    while True:
        found = mark.search(text)
        if not found:
            break
        level, title, day = len(found.group(1)), found.group(2).strip(), found.group(3)
        after = re.compile(r"^#{2,%d} " % level, re.M).search(text, found.end())  # the next heading of its rank or above
        end = after.start() if after else len(text)
        anchor = slugify(title, "-")
        if "(#%s)" % anchor in text[:found.start()] + text[end:]:
            raise SystemExit('guide.md links to "%s", a section that is gone after %s: link to something that stays'
                             % (title, day))
        if datetime.date.fromisoformat(day) < datetime.date.today():
            print("left out, its last day has passed:", title)
            text = text[:found.start()] + text[end:]
        else:
            UNTIL[anchor] = day
            text = (text[:found.start()] + "%s %s\n\n" % (found.group(1), title) +
                    '<div class="until" data-until="%s"></div>\n' % day + text[found.end():])
    if "<!-- until" in text:
        raise SystemExit('a "<!-- until YYYY-MM-DD -->" line must be the first line under a heading, after one empty line')
    return text


def main():
    manifest = json.load(open(os.path.join(ROOT, "images", "manifest.json"), encoding="utf-8"))
    text = open(os.path.join(ROOT, "guide.md"), encoding="utf-8").read()
    text = re.sub(r"^# .*\n", "", text, count=1)  # each page has its own title
    text = dated(text)
    text = re.sub(r"^::: jump ?(\w*)$", r'<div class="jump" data-of="\1"></div>', text, flags=re.M)
    text = prose_galleries(text, manifest.get("extra", []))
    icons, found = load_icons()
    text = picture_tags(text, found)
    whole = markdown.markdown(text, extensions=["tables", "toc", "sane_lists"])
    whole = re.sub(r"<li>\[ \] ([\s\S]*?)</li>", r'<li class="tick"><label><input type="checkbox"> \1</label></li>', whole)
    whole = re.sub(r"<ul>\s*(?=<li class=\"tick\">)", '<ul class="ticks">', whole)
    parts = cut(whole)

    unplaced = set(parts) - {h for _, _, heads in PAGES for h in heads}
    if unplaced:
        raise SystemExit("no page takes: %s" % sorted(unplaced))
    home = {}  # heading id -> the page it is on
    for name, _, heads in PAGES:
        for head in heads:
            for anchor in re.findall(r'<h[2-4] id="([^"]+)"', parts[head]):
                home[anchor] = name

    pictures = [p for q in manifest["quests"].values() for p in q["pictures"]] + manifest.get("extra", [])
    shown = {p["key"]: p for p in pictures if not p.get("missing")}
    count = {s: len([p for p in shown.values() if p["from"] == s]) for s in SOURCE}
    people = sorted({p["by"] for p in shown.values() if p.get("by")})
    credits_line = ('Ashen Empires is the work of Iron Will Games. Pictures: <a href="https://bofur24.github.io/AEGuides">'
                    'AE Guides</a> and the <a href="https://ashenempires.fandom.com">Ashen Empires Wiki</a> (CC BY-SA); '
                    'icons and creatures from the game itself. '
                    '<a href="about.html#credits">Credits</a>.')
    tally = "<p>These pages show %d pictures from AE Guides and %d from the wiki, the latter uploaded there by %s.</p>" % (
        count["aeguides"], count["wiki"], ", ".join(people))

    quest_names = set(manifest["quests"]) | set(found.get("quests", []))
    placed = json.load(open(os.path.join(ROOT, "images", "pictures.json"), encoding="utf-8")).get("headings", {})
    lost = sorted(set(placed) - set(home))
    if lost:
        raise SystemExit("images/pictures.json names headings that do not exist: %s" % ", ".join(lost))
    labels = {name: label for name, label, _ in PAGES}
    index, built = [], []
    for at, (name, label, heads) in enumerate(PAGES):
        body = "".join(parts[h] for h in heads)
        if name == "about":
            body += tally
        body = re.sub(r'href="#([^"]+)"',
                      lambda m: 'href="%s#%s"' % ("" if home.get(m.group(1), name) == name else home[m.group(1)] + ".html",
                                                  m.group(1)), body)
        body = with_icons(body, icons, quest_names)
        body = heading_pictures(body, found, placed)
        body = quest_tables(body, name, manifest["quests"], index)
        body = jumps(framed(body), name, index)
        body = callouts(body)
        sections, chapters = [], []
        for level, anchor, title in re.findall(r'<h([234]) id="([^"]+)">([\s\S]*?)</h\1>', body):
            entry = {"n": strip(title), "p": name, "a": anchor, "l": "", "h": int(level)}
            if anchor in UNTIL:
                entry["u"] = UNTIL[anchor]
            index.append(entry)
            if level == "2":
                chapters.append(entry)
            if level != "4":  # what stands before the first chapter is a part of the page, not of a chapter
                sections.append((int(level) if chapters else 2, anchor, strip(title)))
        if len(chapters) == 1 and body.lstrip().startswith("<h2"):
            if not slug(chapters[0]["n"]).startswith(slug(label)):
                chapters[0]["m"] = label  # found by the menu's name for the page as well
            sections = sections[1:]  # the page's one chapter is its title: the menu need not name it twice
        else:
            index.append({"n": label, "p": name, "a": "", "l": "", "h": 1})
        before, after = STEPS.get(name, ([PAGES[at - 1][0]] if at else [], [PAGES[at + 1][0]] if at + 1 < len(PAGES) else []))
        built.append((name, label, body, sections, before, after))
    rows = {}  # the anchor of a quest's, a boss's or another found row -> the first page that has it
    for entry in index:
        if not entry.get("h"):
            rows.setdefault(entry["a"], entry["p"])
    written = {}  # file name -> what goes into it; nothing is written before the links have been checked
    for name, label, body, sections, before, after in built:
        own = set(re.findall(r'\bid="([^"]+)"', body))
        body = re.sub(r'href="#([^"]+)"',  # a link to a row that another page has
                      lambda m: 'href="%s#%s"' % ("" if m.group(1) in own or m.group(1) not in rows
                                                  else rows[m.group(1)] + ".html", m.group(1)), body)
        written[name + ".html"] = layout(name, label if name != "index" else TITLE, body, sections,
                                         [(n, labels[n]) for n in before], [(n, labels[n]) for n in after], credits_line)
    lost = sorted(anchor for anchor in ALSO.values() if anchor not in home and anchor not in rows)
    if lost:
        raise SystemExit("ALSO names sections or rows that do not exist: %s" % ", ".join(lost))
    for words, anchor in ALSO.items():
        index.append({"n": words, "p": home.get(anchor) or rows[anchor], "a": anchor, "l": "", "h": 3, "w": 1})
    index = once(index)
    lost = broken_links(written)
    if lost:
        raise SystemExit("links to pages, sections or pictures that do not exist:\n" +
                         "\n".join("  %s -> %s" % pair for pair in lost))
    written["quests.js"] = "var PAGES=%s;\nvar KINDS=%s;\nvar QUESTS=%s;\n" % (
        json.dumps(labels, separators=(",", ":")), json.dumps(KINDS, separators=(",", ":")),
        json.dumps(index, separators=(",", ":")))
    for name, (to, elsewhere) in MOVED.items():
        written[name + ".html"] = moved(to, elsewhere)
    for name, content in written.items():
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as file:
            file.write(content)
    open(os.path.join(OUT, ".nojekyll"), "w").close()
    for name in os.listdir(OUT):  # pages of an earlier build that no longer exist
        if name.endswith(".html") and name not in written:
            os.remove(os.path.join(OUT, name))
    used = {key for key in shown}
    own = os.path.join(ROOT, "images", "own")  # our own screenshots, shrunk by tools/own_images.py
    used |= {"o-" + os.path.splitext(name)[0] for name in (os.listdir(own) if os.path.isdir(own) else [])}
    stray = [f for f in os.listdir(os.path.join(OUT, "img")) if f.split(".")[0] not in used]
    for name in stray:
        os.remove(os.path.join(OUT, "img", name))
    print(len(PAGES), "pages,", len([i for i in index if not i.get("h") and not i.get("k")]), "quest rows,",
          len([i for i in index if i.get("k")]), "other named rows,", len(shown), "pictures,", len(stray),
          "stray files removed")


main()
