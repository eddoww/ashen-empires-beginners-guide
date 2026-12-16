# Working on the Ashen Empires guide

This repo is a players' guide to the MMO Ashen Empires, for new players and for veterans who want to look
something up, published with GitHub Pages at
https://eddoww.github.io/ashen-empires-beginners-guide/. Pages publishes `docs/` from `main` about 30 seconds
after a push. There is no CI.

## Repository workflow

After completing requested changes, run the appropriate checks, commit all changes made for the task, and
push the current branch to its configured upstream automatically. The user has authorized this workflow for
every change; do not ask for confirmation before routine commits and pushes.

For guide content changes, edit `guide.md` and rebuild the site with `python3 tools/build.py` before committing.
Include the generated changes under `docs/` in the commit.

## How it fits together

- `guide.md` is the whole guide as one text, and the only file to write in. Never edit `docs/*.html` or
  `docs/quests.js` by hand: `tools/build.py` regenerates them.
- `tools/build.py` cuts `guide.md` into pages at its `## ` headings. `MENU` near the top of the script says which
  heading goes on which page, in which group of the menu and in what order; keep the chapters of `guide.md` in
  that order. A `## ` heading that no page claims stops the build. `MOVED` names pages that were merged away and
  where their old address now leads; `STEPS` says where "previous" and "next" at the foot of a page lead when
  that is not the menu's neighbour (the three towns are a choice of one).
- `docs/app.js` and `docs/style.css` are written by hand. When you add a page, add it in two places: an entry in
  `MENU`, and a card on the home page (the `<div class="cards">` blocks at the top of `guide.md`). Use the
  menu's name for the page on its card too.
- A Markdown table whose first column is headed `Quest` is special. Each row gets an anchor, a search entry,
  the quest's walkthrough links and its pictures, looked up by name in `images/manifest.json`. A column headed
  `Level` goes into the search too. Head other tables differently, or every row ends up in the search as a quest.
- A table whose first column is headed `Boss`, `Creature`, `Spell`, `Feat`, `Item`, `Totem`, `Tool`,
  `Container`, `Potion`, `Food`, `Drink`, `Dish`, `Fish`, `Tome`, `Bag`, `Build` or `Event` gets an anchor and a
  search entry per row as well (`FOUND` in the script), so the search box finds any of them by name. `For` heads
  the tables of what quests ask and is found as a quest. Head a table that only mentions such things differently
  ("Boss fight"), or its rows are found as bosses.
- The search also finds every heading, and the words in `ALSO` in the script: what players type that no heading
  says ("DTM", "raft", "Soulstone", "Cerberus"), each with the anchor of the section or of the row that answers
  it. Add to it when a common word finds nothing.
- On a phone, a table of four columns or more (or of three with long cells) is shown one block a row, each cell
  under its column's heading. So a column heading must make sense as a label, and a first cell as a title; a
  first column of numbers shows its heading too. Leave no first cell empty. A table that repeats its headings
  (`Key | Opens | Key | Does`) becomes rows of two.
- `::: jump` on a line of its own, under a `### ` heading, becomes a line of links to the `#### ` sections under
  that heading. `::: jump Boss` becomes a list of every boss in the page's tables, band by band.
- A section whose first line is `<!-- until 2027-02-14 -->` (a calendar of what is coming) is hidden in the
  reader's browser from the day after, and left out by the first build after it: so the same text builds
  differently once the day has passed. Never link to such a section from outside it; the build refuses.
- A page of one chapter is titled by that chapter, a page of several by its name in the menu. `DESCRIBED` in the
  script holds a page's line for search engines where its first paragraph would not do.
- The build writes nothing until every link has been checked, and removes any `docs/*.html` it did not write.
- A `::: pictures` block becomes a row of pictures; the README shows the format. A line is matched to its
  picture by the file it names, so blocks can be moved freely.
- A quotation that starts with a bold `Warning.`, `Tip.` or `Veterans.` becomes a coloured box:
  `> **Warning.** Do not kill him before his step.` Use `Veterans.` for something that changed and that a
  returning player would get wrong. A few per page at most.

## Build and check

```sh
python3 tools/build.py            # needs the Python package "markdown"
```

The script prints the number of pages, quest rows and pictures. It stops, and lists them, when an internal link
points at a page, an anchor or a picture file that does not exist.

Anchors are the heading text in lower case, with runs of other characters turned into `-`; an apostrophe simply
vanishes ("Talazar's Revenge: the north" is `#talazars-revenge-the-north`). Other pages link to headings by
anchor, so when you rename a heading, search `guide.md`, `images/pictures.json` and `ALSO` for the old anchor;
the build names any it still finds.

A row of a found table has an anchor too, and a link may point at it from any page: `#q-` and the quest's name
for a quest (`[Sting Operation](#q-sting-operation)`), `#b-` for a boss (`#b-lord-cerebus`), `#c-` creature,
`#s-` spell, `#i-` item. In a row's anchor every run of other characters is a `-`, apostrophes included
(`#q-pegi-s-picnic`). Link to the row when the text names the quest or the boss, to the heading when it names
the chapter.

To look at the site locally, run `python3 -m http.server 8000 -d docs` and open http://localhost:8000/.

## Pictures

Pictures come from AE Guides and the wiki. When a quest or a picture block is added:

```sh
python3 tools/collect_images.py <AE Guides pages> <wiki pages> data/wiki_pages.json
python3 tools/fetch_images.py     # needs ImageMagick; downloads and shrinks into docs/img
python3 tools/build.py
```

A screenshot of our own (a plant to forage, a place) goes in `images/own/` as a PNG, already marked up (a circle,
an arrow), and in a block as `own <file>.png | caption`, with no third column and no credit. Shrink it into
`docs/img` with `python3 tools/own_images.py`, which needs no network, then `tools/build.py`.

The two source folders already exist locally in `../ae-sources-archive/`: `aeguides/repo/` and `wiki/pages/`
(`<Title>.wiki`). Quests with no entry in the manifest still work; their row simply has no links or pictures. To
link such a quest anyway, write its name as a Markdown link to its wiki page.

## The game's own pictures

Spells, feats, items and creatures named in the guide get the game's own picture beside them: wherever the name
is in bold, in the first cell of a row that begins with the name, and in another column when at least half of its
cells begin with a name (a column takes pictures as a whole or not at all). `tools/fetch_icons.py` takes them from the installed game
(through `~/Development/RE/tools/ae_assets.py`, needs Pillow) into `docs/icons/` and `images/icons.json`, keeping
only names that occur in `guide.md`. Run it after naming new things, then `tools/build.py`:

```sh
nice -n 19 python3 tools/fetch_icons.py
python3 tools/build.py
```

Beyond names found in the text, two ways to ask for a picture:

- **In `guide.md`**, a tag: `{{item:Name}}`, `{{creature:Name}}`, `{{spell:Name}}`, `{{gui:Name}}` (an entry of
  the game's interface archive, Gui, by its name, such as `Follower Stay` or `Talazar_Expansion_Small`), and
  `{{portrait:Name|caption}}` / `{{banner:Name|caption}}` for a large one with a caption; put several in
  `<p class="gamerow">` for a row. Never put a tag in a heading: it would change the heading's anchor.
- **Beside a heading**: `images/pictures.json` maps a heading's anchor to `kind:Name`. A logo wider than 64
  pixels is put under the heading instead of in it.

A creature the game draws only with particles (Marsh Light, Firefly Swarm, Baneshine) is simulated the way the
client runs its emitter (`tools/particles.py`, after the RE notes on the particle system) and shown on a dark tile.
`fetch_icons.py` prints every picture asked for that the game does not have.

A quest's name never gets a picture (several quests share a name with an item), nor do the general words in
`NOT_PICTURED` in `tools/build.py` ("Ring", "Cloak", "Guard" ...), whose plain picture would mislead.

## Sources

`../ae-sources-archive/` (outside this repo) is a local copy of every source the guide was written from: the
wiki's 384 articles and patch notes, AE Guides, AE Database with its bestiary, the Dragoneers' site, and the
community map. Its README says what each folder holds. Search it before you search the web. **Never copy it into
this repo.** Only the wiki is licensed for republishing (CC BY-SA). The others are credited and linked from the
guide, not copied, and the Dragoneers ask that their pictures not be taken.

Fandom answers scripts with 403 on article pages. Use the API instead, for example
`https://ashenempires.fandom.com/api.php?action=parse&page=<Title>&prop=wikitext&format=json`.

## Writing for the guide

The guide is a reference. It says how the game works and what to do, plainly and with confidence.

- **State facts.** Lead with the answer, in plain sentences, to a reader who may never have played. Give advice
  as advice: "Take the cap."
- **Never talk about sources, or about the guide, on the page.** No "by the wiki", "AE Database says", "the
  patch notes say", "a veteran says", "our reading", "we found", "we could not find out", "no source says",
  "unknown", "the sources disagree". The reader wants the fact, not its history.
- **Settle disagreements before you write, and print only the winner.** Trust the sources in this order: the
  game's own data (`~/Development/RE/docs/data/*.tsv`), the newest patch note, AE Database, the wiki, AE Guides,
  Dragoneer's Den. A value read off the game's data is the guide's value.
- **What cannot be established is left out.** No lists of open questions, no "not recorded" in a table cell
  (leave the cell empty). Confidence never licenses invention: do not make up a number, a name, a place, a
  price or a rule that no source gives.
- **Say each thing once.** Every topic has one home (the patron set, VIP, Power Hours, death, travel, the
  experience pool, Taskmasters ...). Elsewhere, a sentence and a link.
- **Link to what helps the reader**: a quest's walkthrough, an item's page, a tool, the map. Never link to
  prove a statement.
- **Something that changed** and that a returning player would get wrong gets one clause or a `Veterans.` box
  with today's rule. No history beyond that.
- Give a place as sextant coordinates, `x,y`. Give a level for a quest as the level to do it at. Experience
  figures are for comparing quests, and the home page says so once.
- New sources go into "Credits".

When adding gameplay tips, research the relevant sources and make the advice actionable. For quests, verify
the names, prerequisites, NPCs, objectives, locations and rewards, recommend a useful order, and explain the
steps a player must follow. Resolve misleading item names and source disagreements before publishing. For
bosses, take level and health from the game's data, the place and the way it appears from AE Database, and
what it takes to get in from the wiki's quest pages.

## Git

- Pull before you start: `main` also gets commits from elsewhere. If a rebase conflicts in `docs/`, do not
  merge the HTML. Take either side, run `tools/build.py`, and commit the result, since `docs/` is generated from
  the merged `guide.md`.
- Commit `guide.md` together with the rebuilt `docs/`, so that what Pages serves always matches the text.
- Commit messages in this repo are a plain sentence saying what a reader gains, not a conventional-commit
  prefix.
