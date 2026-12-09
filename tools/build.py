#!/usr/bin/env python3
"""Write the site under docs/ from guide.md and images/manifest.json.

    tools/build.py

guide.md is the whole guide as one text. It is cut into pages at its second-level headings (PAGES says which
heading goes on which page). Every row of a table headed "Quest" gets the links to that quest's walkthroughs
and, folded away under it, the pictures those walkthroughs show. A "::: pictures" block in the text becomes a
row of pictures. Needs the Python package "markdown".
"""
import html
import json
import os
import re

import markdown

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
                                                     "The patron: your main source of levels"]),
        ("patroncreatures", "Patron creatures", ["Where the patron creatures live"]),
        ("krog", "Krog", ["Krog and the Black Swamp"]),
        ("silvest", "Silvest", ["Silvest and the Silvest Valley"]),
        ("whisperdale", "Whisperdale", ["Whisperdale and the Darkwoods"]),
        ("gear", "What to wear", ["Worth a portal trip, whichever town you chose",
                                  "What to wear from level 8 to 25",
                                  "What to wear at any level: the Gear Optimizer"]),
        ("after", "Level 25 to 50", ["After your starting region"]),
        ("level40", "Level 40 and up", ["Level 40 on: the Trading Mercenary",
                                        "The Parian Warlords, from start to finish"]),
    ]),
    ("The world", [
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
# Pages that were merged into others: their old addresses lead to where the content went.
MOVED = {"howto": "basics", "veterans": "character"}
# Besides quests, the first cell of a table with one of these headings can be found by the search.
FOUND = {"Boss": "boss", "Creature": "creature", "Spell": "spell", "Feat": "feat"}

SOURCE = {"aeguides": "AE Guides", "wiki": "Ashen Empires Wiki"}


def strip(text):
    return html.unescape(re.sub(r"<[^>]+>", "", text)).strip()


def quest_key(cell):
    """The quest a table's first cell names: "War, the goblins" and "Honor in Battle, and five more" are one each."""
    return re.split(r", (?:and|first|the|last|to its)\b", strip(cell))[0].strip()


def figure(picture):
    caption = picture.get("caption") or ""
    credit = SOURCE[picture["from"]]
    if picture.get("by"):
        credit += ", uploaded by " + picture["by"] + ", CC BY-SA"
    return ('<a class="pic" href="img/%s.webp" data-credit="%s" data-page="%s" title="%s">'
            '<img loading="lazy" src="img/%s.t.webp" alt="%s"><span>%s</span><i>%s</i></a>') % (
        picture["key"], html.escape(credit, True), html.escape(picture["page"], True), html.escape(caption, True),
        picture["key"], html.escape(caption, True), html.escape(caption), SOURCE[picture["from"]].split(" ")[0]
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
            source, rest = line.strip().split(" ", 1)
            name, caption = [part.strip() for part in rest.split("|")][:2]
            picture = known.get((source, name.split("Images/", 1)[-1] if source == "aeguides" else name))
            if picture is None:
                raise SystemExit("no picture in the manifest for: %s (run tools/collect_images.py)" % line.strip())
            if not picture.get("missing"):
                row.append(figure(dict(picture, caption=caption)))
        return '\n<div class="pics prose">%s</div>\n' % "".join(row).replace(' loading="lazy"', "")

    return re.sub(r"^::: pictures\n([\s\S]*?)\n:::$", gallery, text, flags=re.M)


def quest_tables(body, page, quests, index):
    """Give each quest row its links and its pictures, and note it for the search."""

    def table(found):
        whole = found.group(0)
        heads = re.findall(r"<th[^>]*>([\s\S]*?)</th>", whole)
        if heads and strip(heads[0]) in FOUND:
            return '<div class="tw">%s</div>' % re.sub(r"<tr>([\s\S]*?)</tr>", named(FOUND[strip(heads[0])], heads), whole)
        if not heads or strip(heads[0]) != "Quest":
            return '<div class="tw">%s</div>' % whole
        level_at = next((i for i, h in enumerate(heads) if strip(h) == "Level"), None)

        def row(found_row):
            cells = re.findall(r"<td[^>]*>([\s\S]*?)</td>", found_row.group(1))
            if not cells:
                return found_row.group(0)
            name = quest_key(cells[0])
            anchor = "q-" + re.sub(r"[^a-z0-9]+", "-", strip(cells[0]).lower()).strip("-")
            while anchor in seen:
                anchor += "-"
            seen.add(anchor)
            index.append({"n": strip(cells[0]), "p": page, "a": anchor,
                          "l": strip(cells[level_at]) if level_at is not None else ""})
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
            return '<tr id="%s"><td>%s</td>%s</tr>%s' % (anchor, first, rest, pictures)

        return '<div class="tw">%s</div>' % re.sub(r"<tr>([\s\S]*?)</tr>", row, whole)

    def named(kind, heads):
        """A row of a table of bosses, creatures or spells: an anchor, and an entry in the search."""
        level_at = next((i for i, h in enumerate(heads) if strip(h) == "Level"), None)

        def row(found_row):
            cells = re.findall(r"<td[^>]*>([\s\S]*?)</td>", found_row.group(1))
            name = strip(cells[0]) if cells else ""
            if not name:
                return found_row.group(0)
            anchor = kind[0] + "-" + re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
            if anchor in seen:  # named a second time on the page: the first one is the one to find
                return found_row.group(0)
            seen.add(anchor)
            index.append({"n": name, "p": page, "a": anchor, "k": kind,
                          "l": strip(cells[level_at]) if level_at is not None and level_at < len(cells) else ""})
            return '<tr id="%s">%s</tr>' % (anchor, found_row.group(1))

        return row

    seen = set()
    return re.sub(r"<table>[\s\S]*?</table>", table, body)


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


def picture_tag(kind, name, found, caption=None):
    """The <img> of one picture asked for by kind and name ("" when the game has none)."""
    file = found.get(POOL.get(kind, ""), {}).get(name)
    if not file:
        return ""
    look = "glow" if kind == "creature" and name in found.get("glow", []) else kind
    img = '<img class="gi gi-%s" src="icons/%s" alt="" title="%s">' % (look, file, html.escape(name, True))
    if caption:
        return '<span class="gp">%s<small>%s</small></span>' % (img, html.escape(caption))
    return img


def picture_tags(text, found):
    """{{kind:Name}} and {{kind:Name|caption}} in the guide's text -> the game's picture."""
    return TAG.sub(lambda m: picture_tag(m.group(1), m.group(2).strip(), found, m.group(3)), text)


def heading_pictures(body, found, headings):
    """images/pictures.json: a picture before the heading of each anchor named there."""
    def put(m):
        spec = headings.get(m.group(2))
        if not spec:
            return m.group(0)
        kind, name = spec.split(":", 1)
        return m.group(0) + picture_tag(kind, name, found)
    return re.sub(r'<h([234]) id="([^"]+)">', put, body)


def with_icons(body, icons, quests):
    """Put the game's own picture before a name: a table cell that begins with it, or a bold name anywhere.
    A quest table's first column names quests, not things, and is left alone; so is a cell that begins with the
    name of a quest (several quests share their name with an item)."""
    if not icons:
        return body
    names = sorted(icons, key=len, reverse=True)
    starts = re.compile(r"(%s)(?=$|[,;:.]| \()" % "|".join(re.escape(n) for n in names))

    def img(name):
        kind, file = icons[name]
        return '<img class="gi gi-%s" src="icons/%s" alt="" title="%s">' % (kind, file, html.escape(name, True))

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

        def row(found_row):
            at = [0]

            def cell(found_cell):
                index, inner = at[0], found_cell.group(2)
                at[0] += 1
                if (skip_first and index == 0) or index in kinds or inner.startswith('<img class="gi'):
                    return found_cell.group(0)
                match = starts.match(strip(inner))
                if not match or (match.group(1) in quests and not (named_first and index == 0)):
                    return found_cell.group(0)
                return "%s%s%s</td>" % (found_cell.group(1), img(match.group(1)), inner)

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


def layout(page, title, body, sections, older, newer, credits_line):
    menu = []
    for group, pages in MENU:
        menu.append('<li class="group"><span>%s</span><ul>' % group)
        for name, label, _ in pages:
            here = name == page
            menu.append('<li%s><a href="%s.html">%s</a>' % (' class="here"' if here else "", name, label))
            if here and sections:
                menu.append("<ul>%s</ul>" % "".join('<li class="l%d"><a href="#%s">%s</a></li>' % s for s in sections))
            menu.append("</li>")
        menu.append("</ul></li>")
    step = ""
    if older:
        step += '<a class="older" href="%s.html">&larr; %s</a>' % older
    if newer:
        step += '<a class="newer" href="%s.html">%s &rarr;</a>' % newer
    home = page == "index"
    return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(head_title)s</title>
<meta name="description" content="%(about)s">
<link rel="stylesheet" href="style.css">
</head>
<body class="page-%(page)s">
<header>
<button id="menu" aria-label="Menu">&#9776;</button>
<a class="site" href="index.html">%(site)s</a>
<div class="find"><input id="find" type="search" placeholder="Find a quest, boss, creature, spell ..." autocomplete="off" aria-label="Search the guide"><ul id="found"></ul></div>
</header>
<div class="frame">
<nav id="nav"><ul>%(menu)s</ul></nav>
<main>
%(head)s%(body)s
<p class="step">%(step)s</p>
<footer>%(credits)s</footer>
</main>
</div>
<a id="top" href="#" aria-label="Back to the top">&uarr;</a>
<div id="box" hidden><button id="shut" aria-label="Close">&times;</button><button id="prev" aria-label="Previous">&lsaquo;</button><img alt=""><button id="next" aria-label="Next">&rsaquo;</button><p></p></div>
<script src="quests.js"></script>
<script src="app.js"></script>
</body>
</html>
""" % {"head_title": html.escape(TITLE if home else "%s - %s" % (title, TITLE)), "site": TITLE, "page": page,
       "about": html.escape(ABOUT, True), "menu": "".join(menu), "body": body, "step": step, "credits": credits_line,
       "head": "" if body.lstrip().startswith("<h2") else "<h1>%s</h1>\n" % html.escape(title)}


def moved(name, to):
    """A page that is gone: its address sends the reader on to where its content went."""
    return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>%(site)s</title>
<meta http-equiv="refresh" content="0; url=%(to)s.html">
<link rel="canonical" href="%(to)s.html">
</head>
<body><p>This page has moved: <a href="%(to)s.html">%(to)s.html</a>.</p></body>
</html>
""" % {"site": html.escape(TITLE), "to": to}


def broken_links():
    """Every link inside the site whose page or anchor does not exist, as (page, link)."""
    pages = {name + ".html": open(os.path.join(OUT, name + ".html"), encoding="utf-8").read() for name, _, _ in PAGES}
    ids = {name: set(re.findall(r'\bid="([^"]+)"', text)) for name, text in pages.items()}
    lost = []
    for name, text in pages.items():
        for target, anchor in re.findall(r'href="([^"#:]*\.html)?#([^"]*)"', text):
            if anchor and anchor not in ids.get(target or name, set()):
                lost.append((name, (target or "") + "#" + anchor))
        for target in re.findall(r'href="([^"#:/]+\.html)"', text):
            if target not in pages and target[:-5] not in MOVED:
                lost.append((name, target))
    return sorted(set(lost))


def main():
    manifest = json.load(open(os.path.join(ROOT, "images", "manifest.json"), encoding="utf-8"))
    text = open(os.path.join(ROOT, "guide.md"), encoding="utf-8").read()
    text = re.sub(r"^# .*\n", "", text, count=1)  # each page has its own title
    text = prose_galleries(text, manifest.get("extra", []))
    icons, found = load_icons()
    text = picture_tags(text, found)
    whole = markdown.markdown(text, extensions=["tables", "toc", "sane_lists"])
    whole = whole.replace("<li>[ ] ", '<li class="tick"><input type="checkbox"> ')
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
    tally = ("<p>These pages show %d pictures from AE Guides and %d from the wiki, the latter uploaded there by %s. "
             "Each opens with its source named and linked.</p>") % (count["aeguides"], count["wiki"], ", ".join(people))

    quest_names = set(manifest["quests"]) | set(found.get("quests", []))
    placed = json.load(open(os.path.join(ROOT, "images", "pictures.json"), encoding="utf-8")).get("headings", {})
    index = []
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
        body = callouts(body)
        sections = [(int(level), anchor, strip(title)) for level, anchor, title in
                    re.findall(r'<h([23]) id="([^"]+)">([\s\S]*?)</h\1>', body)]
        for level, anchor, title in sections:
            index.append({"n": title, "p": name, "a": anchor, "l": "", "h": 1})
        if body.lstrip().startswith("<h2") and len([s for s in sections if s[0] == 2]) == 1:
            sections = sections[1:]  # the page's one chapter is its title: the menu need not name it twice
        older = (PAGES[at - 1][0], PAGES[at - 1][1]) if at else None
        newer = (PAGES[at + 1][0], PAGES[at + 1][1]) if at + 1 < len(PAGES) else None
        page = layout(name, label if name != "index" else TITLE, body, sections, older, newer, credits_line)
        with open(os.path.join(OUT, name + ".html"), "w", encoding="utf-8") as file:
            file.write(page)
    with open(os.path.join(OUT, "quests.js"), "w", encoding="utf-8") as file:
        file.write("var QUESTS=%s;\n" % json.dumps(index, separators=(",", ":")))
    open(os.path.join(OUT, ".nojekyll"), "w").close()
    for name, to in MOVED.items():
        with open(os.path.join(OUT, name + ".html"), "w", encoding="utf-8") as file:
            file.write(moved(name, to))
    kept = {name + ".html" for name, _, _ in PAGES} | {name + ".html" for name in MOVED}
    for name in os.listdir(OUT):
        if name.endswith(".html") and name not in kept:
            os.remove(os.path.join(OUT, name))
    lost = broken_links()
    if lost:
        raise SystemExit("links to anchors that do not exist:\n" + "\n".join("  %s -> %s" % pair for pair in lost))
    used = {key for key in shown}
    stray = [f for f in os.listdir(os.path.join(OUT, "img")) if f.split(".")[0] not in used]
    for name in stray:
        os.remove(os.path.join(OUT, "img", name))
    print(len(PAGES), "pages,", len([i for i in index if not i.get("h") and not i.get("k")]), "quest rows,",
          len([i for i in index if i.get("k")]), "other named rows,", len(shown), "pictures,", len(stray),
          "stray files removed")


main()
