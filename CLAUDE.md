# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Build commands

```bash
make all        # full build of both publications: Markdown → Pandoc → Typst → PDF
make handbook   # the handbook only (project.yaml)
make sheets     # the bimah sheets only (sheets.yaml)
make DRAFT=1    # build marked as a draft (same as `make draft`)
make sheets-draft  # the bimah sheets as a draft (same as `make sheets DRAFT=1`)
make clean      # remove build/ and the output PDFs
make check      # verify pandoc, typst, and pyyaml are installed
make watch      # rebuild on file changes (needs fswatch on macOS)
make deps       # pip install -r requirements.txt
make lint       # check content/, notes/ and sheets/: maqaf ־ between Hebrew words, divine name written ה׳, style-sheet spellings, Amen response marks
make previews   # build both publications, then render the pages in site/previews.yaml as PNG
make site       # build the website (Hugo) into build/site/
make site-serve # serve the website with live reload (localhost:1313/)
```

The build is driven by `scripts/build.py`, invoked as `python3 scripts/build.py [--draft] [project.yaml]`.
`--draft` overrides `publication.draft` for that build only. The Makefile
records the draft setting and build date in `build/.build-state` (and
`build/sheets/.build-state`) and rebuilds when either changes, even if no
source file did. `build.py` removes the file when it starts, so `make` also
rebuilds after a build that failed or was run without it.

## Publications

The repository builds two publications with the same pipeline, template and
filter; each has its own project file:

| Publication          | Project file   | Sources              | Build folder    | Output                    |
|----------------------|----------------|----------------------|-----------------|---------------------------|
| Ya'amod (the handbook) | `project.yaml` | `content/`, `notes/` | `build/`       | `Ya'amod.pdf`             |
| Ya'amod: Bimah Sheets | `sheets.yaml` | `sheets/`, `sheets/notes/` | `build/sheets/` | `Ya'amod - Bimah Sheets.pdf` |

The folders come from the optional `paths:` block of the project file
(`content`, `notes`, `build`, relative to the repository root; defaults
`content`, `notes`, `build`), applied by `configure_paths` in `build.py`.
Everything below about `project.yaml` and `content/` applies equally to
`sheets.yaml` and `sheets/`.  The bimah sheets are large-type reference
pages, two-sided and bound on the right (the handbook is bound on the left): each sheet is a level-1 heading (so it starts a new page and
is listed in the TOC).

**Prayer texts are shared, never copied.** A Hebrew prayer that both
publications print is one file in `content/`, which the handbook chapter (with
its sources) and the sheet both include; it takes no notes, since the two number
their notes separately.  The files are `content/half-kaddish-prayer.md`,
`content/torah-blessings/`, `content/el-malei-rachamim/`, `content/hashkavah/`,
`content/mishebairachs/` and the `*-prayer.md` files in `content/communal/`.
Where a chapter's file also holds an introduction or a note that the sheet
leaves out, the prayer is in its own file beside it (`soldier.md`,
`soldier-prayer.md`).  The same is done where the sheet needs a different
heading (`birth/boy.md`, `birth/boy-prayer.md`).  `content/mishebairachs/shared/` has the parts of the
*Mi Shebeirach* that recur, including the words for each day
(`honour-shabbat.md`, `ascend-one.md`, …): a sheet for one day includes only that
day's words.  `sheets/mi-shebeirach/shared/` has their transliterations, in files
of the same names; change the two together.  Two texts are exceptions: the calls
in `sheets/call-to-the-torah.md` are copied from `content/torah-reading.md`, so
keep them in step, and the Full, Rabbis' and Mourner's Kaddish
(`sheets/kaddishim/`) are only in the sheets, with their sources in
`sheets/notes/kaddishim.md`.  The first two are in the Kaddish section, with the
Half Kaddish, just before Mourning.  The Mourner's Kaddish is printed in the Mourning
sheet (`sheets/mourning.md`), which includes it.

**Sources of the prayer texts.** The *Mi Shebeirach* prayers follow *Siddur
Avodat HaLev* (RCA/Koren), pp. 534–544, and *The Gabbai's Handbook* (ArtScroll),
pp. 8–40, which also has *El Malei Rachamim* and the prayers for the government
and the State of Israel.  *The Koren Talpiot Shabbat Humash*, pp. 558–560, has the communal
prayers.  Where these differ, keep the wording already in the book if any of them
has it.  All outrank the eGabbai cards: use a card only for a prayer that none of
them has (groom, new resident, soldier, synagogue board).  The Chabad forms of
the oleh's *Mi Shebeirach* for Rosh Hashanah and Yom Kippur are not from these
books: they follow the Chabad machzorim (Kehot).

**Facing pages: the bimah sheets only.** The handbook does not use this layout,
by the author's decision: there the transliteration stays under its Hebrew, on
the same page. Do not convert its chapters to facing pages. In the bimah sheets,
every sheet is made of open spreads, in this order:

1. The Hebrew on the right-hand page, its transliteration on the left-hand page
   (`:::: transliteration-page`, which repeats the headings). No English
   translation — except in Mourning (`sheets/mourning.md`), where as a special
   case the English translations of *El Malei Rachamim* and the *Hashkavah* are
   printed in smaller type (`::: translation`, at `translation_size`) under the
   Hebrew on the right-hand page, and omitted from the handbook. Instructions
   (when or how a text is said: "Also on Rosh Chodesh …") go above the text, in
   `::: instruction` (centred italics), on the Hebrew page only: never repeat
   them on the transliteration page. Labels that say whose words or which call
   comes next ("The congregation:", "No Kohen present:") are in bold
   (`**The congregation:**`) on both pages, in the same English words; so are
   those that open a line of a transliteration ("Congregation and chazzan:").
   Change both pages together.  A label on a line of its own gets more space
   above it (`space_labels: true`, under `layout:` in `sheets.yaml`).
2. Longer explanations only after the prayer they comment on, never within it. A
   box of a few lines (`note`, `note-chabad`, `note-sephardic`) goes on the
   Hebrew page, under that prayer (Call to the Torah). The transliteration page
   holds only headings, labels and transliteration: never put a box or an
   instruction there. If the box makes the Hebrew page overflow, do not move it
   to the transliteration page: give each prayer its own spread, and repeat the
   box under each prayer it applies to, since either page may be opened directly
   (*El Malei Rachamim* in Mourning).
   Anything longer gets the next spread (the Kaddishim): "When It Is Said" and
   the Chabad box on the right, the Sephardic box on the left.

Titles are centred (`centre_headings: true`, under `layout:` in `sheets.yaml`) and
in one language (`facing_titles: true`): write a heading on a Hebrew page as
"English / Hebrew", of which the page prints the Hebrew and the table of contents
both, and a heading on a transliteration page in English only. The build stops at
a heading that breaks this. The Hebrew must make sense without the English
(מִי שֶׁבֵּרַךְ לְשַׁבָּת, not לְשַׁבָּת).

Do not put one heading directly under another, except under the sheet's title
(level 1): a heading that only names a group says nothing at the bimah, so merge
it into those below it ("Opening for Weekdays", not "Opening" over "Weekdays").
Use a level-3 heading only where text stands between it and the level-2 heading
(the *Hashkavah*).  A page that continues a prayer has a full title of its own,
since it may be opened directly.

**The Hebrew is always on a right-hand page.** The cover, PDF page 1,
stands alone, as in a printed book, so the spreads are PDF pages 2–3, 4–5, … and
right-hand pages are the even ones. `open_with_cover: true` asks PDF viewers to
open the file that way (`open_with_cover` in `build.py`). `chapters_start: right` starts each sheet on a
right-hand page, and the filter (`_spread_breaks`) does the same for every other
Hebrew page, adding a blank page where one is needed, e.g. after a table of
contents of one page. Never add a blank page by hand.

Each page of a spread must fit on one page, since text that
runs over moves the facing page. `check_page_fit: true` (also under `layout:`)
makes `make sheets`, and so CI, fail when one does not, or when a page of a
spread is on the wrong side, naming the sheet, the
page and where it is in the PDF, which is still written so that you can look at
it. It covers everything between two page breaks (the Hebrew, the
transliteration, the explanations) and the footnotes: the filter
(`_page_marks`) marks where each page starts and ends, and `check_page_fit` in
`build.py` compares the marks with `typst query`. A `typst-page` or
`typst-page-unnumbered` block is checked as a page of its own, lists of endnotes
may run over, and the check rejects a page break inside another block (e.g.
`::: pagebreak` inside `transliteration-page`). Transliterate
from the sheet's own Hebrew, in the style of the Kaddish sheets: *ch* for ח and
כ, hyphenated prefixes (*ve-yitkadash*), *t'h* where ת and ה meet
(*ve-yit'hadar*).

## Website

`site/` is a Hugo site *about* the handbook, its companion the bimah sheets, and
their author (a marketing site),
published to GitHub Pages by `.github/workflows/site.yml` when a change is
merged into `main` (pull requests are built but not published). A merge that
changes only `README.md` does not republish it: the workflow checks that on pull
requests only, since the site does not use it. It is not an HTML edition of the book: show images
of the book's pages, and never copy the book's text (prayers, laws, notes)
into `site/`.

- `site/hugo.toml` mounts `../project.yaml` as `site.Data.project` (templates
  read `site.Data.project.publication.title`, `title_he`, `author`, …),
  `../sheets.yaml` as `site.Data.sheets` (the same for the bimah sheets),
  `../fonts` as `assets/fonts` (`layouts/partials/fonts.html` publishes only
  the files it lists; Shofar is licensed for web use) and `../build/previews`
  as `assets/images/pages`.
- `site/previews.yaml` lists the pages shown, by their position in the PDF
  (1 = the cover): `pages` for the handbook, `sheets` for the bimah sheets.
  `scripts/page_previews.py` renders them from `build/document.typ` and
  `build/sheets/document.typ` with `typst compile --format png --pages N`. Templates
  get one with `resources.Get "images/pages/<name>.png"`. When it is missing they
  show a stand-in under `hugo server` and stop a production build with
  `errorf` (see `layouts/partials/cover.html`).
- `site/previews.yaml` page numbers do not follow the text: when chapters or
  sheets grow or move, check that each still shows the page its caption (in
  `site/data/homepage.yaml`) names.
- The site is one page. Its text is in `site/data/homepage.yaml`, one block per
  section; `enable: false` hides a section and `menu` names it in the
  navigation bar. Never publish placeholder text: keep an unwritten section
  disabled. When chapters are added, removed or renamed, update the
  `chapters` block; when sheets are, update the `sheets` block.
- The `sheets` section shows open spreads of the bimah sheets
  (`book-spread.html`), the transliteration on the left and the Hebrew on the
  right. List both pages of a spread in `site/previews.yaml`.
- The design is the Influencer theme (MIT). `site/themes/influencer/` holds a
  trimmed copy of its styles; do not edit it. The site's colours, fonts and
  changes are in `site/assets/scss/`, its templates in `site/layouts/`. The site
  uses no JavaScript, web fonts or other files from third parties.

## Pipeline architecture

```
project.yaml  ──►  scripts/build.py
                        │
                        ├─ includes expanded ({.include} blocks)
                        ├─ scripts/preprocess.py  (image path rewriting)
                        │         │
                        │    content/*.md  (combined into build/combined.md;
                        │    notes/*.md    the notes the text cites are appended)
                        │
                        ├─ pandoc  --template templates/pandoc-template.typ
                        │         → build/document.typ
                        │
                        └─ typst compile
                                  → Ya'amod.pdf
```

**`project.yaml`** is the single source of truth for metadata (title, Hebrew title, subtitle, author, date, fonts, margins, paper size) and content ordering. The cover page, running footer (title; issue date in drafts) and PDF document properties (title/author) are all generated from it. `build.py` reads it, injects all values as YAML front matter into the combined markdown, and pandoc substitutes them into the template via `$variable$` tokens.

**`templates/pandoc-template.typ`** is a pandoc template (dollar-sign variable syntax), not a plain Typst file. Pandoc renders it into a complete `.typ` file. It imports `@preview/auto-bidi:0.1.0` for automatic per-paragraph RTL/LTR detection — no manual direction wrappers are needed in content.

**`scripts/check_maqaf.py`**, **`scripts/check_divine_name.py`** and **`scripts/check_style.py`** are content lints (`make lint`, run automatically by `make all`). The first two check the folders given on the command line (default `content/` and `notes/`; the Makefile also passes `sheets/`); the last checks `content/`, `notes/`, `sheets/`, `project.yaml`, `sheets.yaml`, `README.md` and `site/data/`, and flags a quotation in a note's short reference. The first flags Hebrew words joined with an ASCII hyphen instead of the maqaf; the second flags a spelled-out divine name or ה followed by an apostrophe instead of ה׳; the third flags spellings the style sheet below rules out.

**`notes/`** holds the text of every citation, one file per chapter
(`notes/torah-reading.md`, `notes/hashkavah.md`, …; one file for a whole folder), as
ordinary Markdown note definitions: `[^id]: *Shulchan Aruch*, *Orach Chayyim* 135:1.`
Content files only mark where a note goes, with `[^id]`. `build.py` loads all
of `notes/` (so which file a note is in does not affect the build) and appends
the definition of every note the text uses. It fails if a reference has no
definition, if an id is defined twice, or if a `[^id]:` definition is left in a
content file; it warns about notes nothing uses. A note can be cited from any
chapter.
The first paragraph of a note is its **short reference**: only the sources, with
no quotation or explanation. If there is more to say, add the **detailed note**
as a second paragraph, indented four spaces (more may follow). It must stand on
its own, so it gives the sources again in full:

```markdown
[^tr0g]: *Mishnah Berurah* 135:2.

    *Mishnah Berurah* 135:2 ("because of the loss of work to the people").
```

Every source in the short reference must also be in the detailed note; when one
changes, change the other. A note with nothing to add has no second paragraph.
A footnote's sources read as support for the text, so mark one that disagrees
with "but see" (or label the sides "For …:" and "Against:").  `make lint` flags
a quotation in a short reference.
HTML comments (`<!-- Editors: … -->`) in `notes/` are ignored: put editorial
remarks there, never in the note text, which prints. A note on a heading is not
reused by later citations (the heading is repeated in the table of contents).

The `notes:` block of `project.yaml` sets one style for the whole book; the
filter (`_notes` in `scripts/typst_filter.py`) does the layout:

- `style: split` (used by both publications; the bimah sheets put the endnotes
  in one list at the end of the book, `endnotes_placement: book`): the short reference is a footnote. If
  the note has a detailed part, that is an endnote with the same number, and the
  footnote ends "See note N, p. X", so the endnotes skip some numbers. A note
  cited again repeats its reference and points to the first endnote.
  `endnotes_placement` and the headings work as for `endnotes`, and numbering
  restarts in each chapter (with `book`, it runs through the book).
- In the other two styles a note prints once, in its detailed form if it has one.
- `style: footnotes` (default): Typst footnotes. A note cited again is not
  repeated; the later footnote reads "See note N" (`see_note` sets the words).
  Every chapter that cites a note ends with a horizontal rule.
- `style: endnotes`: superscript numbers linking to a numbered list.
  `endnotes_placement: chapter` puts the list on a new page at the end of each
  chapter (before the next level-1 heading), headed by `chapter_title`
  ("Notes for {chapter}", with the English part of the chapter's heading,
  i.e. the text before any " / "); numbering restarts and the heading is
  listed in the TOC under its chapter. `book` puts one chapter headed `title`
  ("Notes"), listed in the TOC, at the end of the book. A note cited twice
  keeps one number.

In every style, `footnote_size` (default 9pt) and `endnote_size` (default 10pt)
set the type size; the build fails unless both are smaller than `body_size`.

Pandoc does not keep note ids, so the filter treats notes with identical text
as the same note.

**`scripts/preprocess.py`** currently only rewrites image paths (`../images/` → `images/`). It runs per content file before pandoc.

## Pandoc filter: semantic layout classes

`scripts/typst_filter.py` is a pandoc JSON filter that runs between markdown
parsing and Typst output.  Markdown inside the divs/spans is still fully
processed by pandoc; only the wrapper changes.

**Block divs** — use a fenced div with the class:

The `cover-page` div is filled entirely from the `publication:` block of
`project.yaml` (`title_he`, `title`, `subtitle`, `author`, `date`,
`issue_date`); do not put title text in `content/00-cover.md`. For RTL
publications the Hebrew title is shown first; an empty or missing
`title_he` (empty in the handbook) leaves it out, on the cover and on the website. `issue_date` is a full date shown
under `date`; omit it or set it to `auto` to use the build date. Any paragraphs
inside the div are rendered centred below the dates.

Setting `publication.draft: true` marks the build as a draft: a DRAFT watermark
on the cover, and DRAFT (centre) and the issue date (right, in red) in the
footer of every page (including unnumbered ones, which otherwise have no
footer).  The running header is never marked, so long chapter titles fit.

```markdown
::: cover-page
:::

::: typst-centered
Any markdown here is centred.
:::

::: prayer-title
A centred title at level-2 heading size, with no contents entry.  Use it to
name a prayer whose text starts a new page, away from its heading.
:::

:::: transliteration-page
Starts on the next left-hand page, facing the Hebrew.  Repeat the headings of
the Hebrew page here: they look the same but are not in the contents.
::: transliteration
*Words* in italics, labels in roman, at `transliteration_size`.
:::
::::

::: instruction
When or how a text is said, in centred italics (Hebrew stays upright).  Used on
the Hebrew pages of the bimah sheets, above the text it applies to.
:::

::: translation
Smaller English translation printed under the Hebrew on a bimah sheet, at
`translation_size` (used as a special case in `sheets/mourning.md` so the
Hebrew and English fit on one page).
:::

:::: run-in
Around `::: prayer` or `::: transliteration` blocks: each is set as one running
paragraph, and the words for particular days get brackets.  Used in the bimah
sheets to fit a prayer made of several included parts on its page.
::::

::: typst-page-unnumbered
Content on a page with no page number.
:::

::: prayer
Bold text at `prayer_size` (16pt); Hebrew runs at `prayer_hebrew_size` (18pt).
:::

::: prayer-shabbat
Same as prayer, coloured red.
:::

::: prayer-chaggim
Same as prayer, coloured green.
:::

::: prayer-high-holidays
Same as prayer, coloured teal.
:::

::: bibliography
Entries of content/bibliography.md, one paragraph each, with a hanging indent.
:::

::: note
Boxed admonition with a "NOTE" label (ISO / AsciiDoc style).
Also: tip, important, warning, caution.
:::
```

A paragraph that starts with `NOTE:` (or `TIP:`, `IMPORTANT:`, `WARNING:`,
`CAUTION:`) is turned into the same admonition automatically; the prefix is
replaced by the label.  The box itself is the `admonition` function in
`templates/pandoc-template.typ`.

Every chapter (level-1 heading) starts on a new page: the filter
(`_chapter_breaks`) puts a weak page break before each one, so content files
need no `::: pagebreak` of their own (use it only for a break inside a chapter).

Page numbers run consecutively through the book: the counter is reset once,
at the end of the TOC, so the Introduction is page 1.  Pages created with
`numbering: none` (cover, TOC, `typst-page-unnumbered`) have no running header
or footer.  The running header has the page number on the outer side and the
current chapter's title (its level-1 heading) on the inner side, over a rule;
the footer has a rule over the book's title (centred; on the left in a draft).

A pipe table's columns are sized to their content, and the dashes in its
separator line are ignored.  Where that gives poor widths (several columns of
wrapping text come out about equal), put the table in `::: keep-widths`: the
columns then follow the relative numbers of dashes.  Use at least 72 dashes in
all, or the table is narrower than the page.

In every table, the template joins the Hebrew words of a phrase with no-break
spaces: a phrase that does not fit after the English moves whole to the next
line, so cells need no manual line breaks.  A phrase wider than its column does
not wrap but overflows it, so give that column more dashes in `::: keep-widths`.
Words separated by `/` or a bracket are not joined, and a line can still break
where formatting changes partway through a phrase.

**Inline spans** — add a class to bracketed text:

```markdown
[some text]{.typst-sc}   ← small caps
```

The prayer colour classes (`prayer-shabbat`, `prayer-chaggim`,
`prayer-high-holidays`, `prayer-shabbat-chaggim`) also work on a few words
inside a prayer line, and `nusach-chabad` (blue, like the Chabad boxes) marks
the Chabad wording and `nusach-israel` (dark orange) the wording used in Israel;
the main text is the one said outside Israel.  The span changes only the colour; the words keep the
prayer block's size and weight.  Use them where a day or nusach changes only
a few words, in the ArtScroll style: the other wording follows the words it
replaces, in brackets with a label (colours in `PRAYER_COLOURS` in the filter):

```markdown
עוֹשֶׂה שָׁלוֹם [(בעשי״ת: הַשָּׁלוֹם)]{.prayer-high-holidays} בִּמְרוֹמָיו
וְחַיִּים [(חב״ד: טוֹבִים)]{.nusach-chabad} עָלֵינוּ
פְּזוּרֵינוּ, וְתוֹלִיכֵנוּ [(בא״י: פְּזוּרֵיהֶם, וְתוֹלִיכֵם)]{.nusach-israel} מְהֵרָה
```

Mark where the congregation answers in the same way, after the words it answers:
`(קָהָל: אָמֵן)`, and `(Congregation: *Amen*)` in a transliteration.  The filter
(`_keep_responses`) keeps the mark on one line.  *Ve-tigaleh* and *Ve-ya'azor* have
no mark, since the congregation does not answer them.  `make lint`
(`scripts/check_amen.py`) flags any other *ve-nomar Amen* or *ve-imru Amen* in
`content/` or `sheets/` with no mark after it; a prayer that ends in other words
is not checked.

On a bimah sheet whose occasion makes a prayer variant certain, add the
matching `bare-prayer-*` class to its `run-in` div (for example,
`:::: {.run-in .bare-prayer-high-holidays}`). Mark the occasion label in shared
Hebrew with the matching `.occasion-label-*` class. In transliteration, give
the label both the prayer-colour and occasion-label classes, then colour the
words separately:

```markdown
[Rosh Hashanah and Yom Kippur:]{.prayer-high-holidays .occasion-label-high-holidays} [*ve-li-chvod yom ha-din*]{.prayer-high-holidays}
```

The filter then omits that label and its generated parentheses in that sheet
while preserving the variant's colour. Keep labels on sheets that show
multiple possible occasions; for example, keep the Shabbat wording labeled on
a Yom Tov sheet that also covers weekdays.

**Extending the filter** — open `scripts/typst_filter.py` and add to:
- `DIV_WRAPPERS` for a simple before/after Typst wrapper around block content
- `ADMONITIONS` for another NOTE-style box (label + colour)
- `DIV_HANDLERS` for a Python function with full control (like `cover-page`)
- `SPAN_STYLES` for an inline Typst template

**Native Typst pass-through** — for one-off Typst with no reusable class:
````markdown
```{=typst}
#pagebreak()
```
````

## Content authoring

- Markdown files live in `content/`, listed in order under the `content:` key in `project.yaml`.
- A `folder:` entry in `project.yaml` produces a level-1 chapter heading from its `title`; every heading in the folder's files is demoted one level at build time (`demote_headings` in `scripts/build.py`). Files inside a folder therefore still start with `#`, which becomes a sub-heading of the chapter.
- A folder's `files:` list can also hold `{file: name, level: 3}` to nest a file one level deeper (its `#` becomes `###`). Use this for the variants of one prayer (e.g. `mishebairachs/birth/boy.md` under `mishebairachs/birth.md`, which holds only the parent heading and any intro). Each variant lives in its own file so it can be edited or reused on its own; the build puts a rule (`---`) between consecutive variants of level 3 or deeper, so the files themselves have no separators (none goes before a variant that starts with `::: pagebreak`).
- Any content file can include another with a fenced code block of class `include`, one path per line, relative to the including file (the syntax of pandoc's include-files Lua filter):

  ````markdown
  ```{.include}
  haftarah-blessings/shabbat.md
  ```
  ````

  `expand_includes` in `scripts/build.py` replaces the block with the file's text before anything else reads it, so notes cited in an included file, heading demotion and the link check all work as if the text were written in place. Includes may nest; `{.include shift-heading-level-by=1}` demotes the included headings. A missing file, a file outside the repository, an include cycle or a malformed `include` block (unknown attribute, no braces) stops the build. An included file is not listed in `project.yaml`. Use this for a text that stands on its own, such as each blessing in `content/haftarah-blessings/` (included by `content/haftarah-blessings.md`). An include block inside another code block is left alone.
- Join Hebrew words with the maqaf `־` (U+05BE), never an ASCII hyphen `-`. `make lint` (`scripts/check_maqaf.py`) flags mistakes; `--fix` replaces them.
- Write Hebrew and English naturally in the same file; `auto-bidi` detects direction per paragraph from the first strong character.
- Images go in `images/` and are referenced as `![alt](images/foo.png)` or `![alt](../images/foo.png)` — preprocess normalises paths.
- Write the divine name as ה׳ (Hebrew letter he + geresh U+05F3); never spell it out (יהוה / יְהֹוָה) or use an ASCII apostrophe. `make lint` (`scripts/check_divine_name.py`) enforces this.
- Fonts go in `fonts/`; names used in `project.yaml` must match the font's internal name exactly.
- Keep `content/00-introduction.md` up to date. Its "How to Use This Handbook" section describes every chapter and annex (with a link to each chapter's anchor), the colour coding of prayer blocks, the Chabad/Sephardic note boxes and where the notes are printed. When a change adds, removes, renames or reorders a chapter or a major section, adds a prayer colour or box style, or changes the `notes:` style or placement in `project.yaml`, update the introduction in the same change.
- Keep practical chapters and the annexes separated ("each topic is covered in one place"):
  - Practical chapters (`content/torah-reading.md`, `content/torah-blessings.md`, `content/haftarah-blessings.md`, etc.) hold what is said and done at the bimah: prayer/blessing Hebrew text, transliterations, *nusach* notes that comment on that wording, and brief stage cues.
  - The law annexes (`content/aliyot-laws.md`, `content/special-situations.md` and `content/gabbai-laws.md`) hold the underlying *halachot*, detailed *minhagim* (including Chabad/Sephardic conduct variants), and edge cases — for example, how the oleh conducts himself belongs under `#oleh-conduct` in `aliyot-laws.md`; `torah-blessings.md` may give at most a one-line cue that links to it. `special-situations.md` (Annex B) holds the cases that do not come up at every reading (no Kohen or Levi, mourners, a defect in the scroll, no scroll or reader); the wording of the *bimkom* calls stays with the other calls in `torah-reading.md`.
  - Cross-reference between a practical chapter and its annex rather than duplicating rules or prayer texts in both places, and keep Chabad-only or Sephardic-only practices inside `::: note-chabad` or `::: note-sephardic` boxes rather than folding them into general Ashkenazic prose. When moving material between chapters, move its notes to the destination chapter's `notes/<chapter>.md`, re-id'd with that chapter's prefix, and keep any `::: note-chabad` / `::: note-sephardic` box with the text it comments on.
- `content/glossary.md` (Annex D) lists the transliterated terms, including everyday ones printed in roman type (not book titles or the opening words of a blessing) with the Hebrew and a one-line meaning, alphabetically by transliteration. It states no rulings: link to the section instead. When a chapter introduces a new term, add it there, with the same Hebrew.
- Citations: put `[^id]` in the text and `[^id]: …` in `notes/<chapter>.md`, never in the content file: the sources alone first, then any explanation as an indented second paragraph (see `notes/` above). Ids must be unique across the book; keep the chapter's prefix (`tr`, `al`, `ss`, `gb`, `hb`, `tgb`, `em`, `hk`, `ms`; `kd` and `mn` are used in `sheets/notes/`). `make lint` checks `notes/` too.
- Italicize every book title, in notes and in running text: *Shulchan Aruch*, *Shulchan Aruch HaRav*, *Aruch HaShulchan*, *Mishnah Berurah*, *Kitzur Shulchan Aruch*, *Tur*, *Kaf HaChaim*, *Sefer HaMinhagim*, siddurim (*The Metsudah Siddur*), and the section (*Orach Chayyim*) and tractate (*Megillah*) names.  Authors (Rambam, Rema) and the corpora Tanakh, Talmud, Mishnah and Gemara stay roman.  Spell titles as above (*Aruch HaShulchan*, not *Arukh*; *Kaf HaChaim*; *Orach Chayyim*).  Never italicize Hebrew script.

## Style sheet

One spelling per term, in `content/`, `notes/`, `sheets/`, `project.yaml`,
`sheets.yaml`, `README.md` and
the website's text. `make lint` (`scripts/check_style.py`) flags the clear-cut
misspellings; when a spelling here changes, change its rule there too.

| Write | Not |
|-------|-----|
| gabbai, gabbaim | Gabbi'im, gabbaei |
| Mi Shebeirach / מִי שֶׁבֵּרַךְ | Mi Sheberach, Mishebairach (only the folder name `mishebairachs/` keeps it) |
| *bimkom Kohen*, *bimkom Levi* | b'makom |
| Kohen, Kohanim, Levi, Leviim, Yisrael, Yisraelim | Cohen |
| *ya'amod* / יַעֲמֹד | Yaamod |
| *ha-Kohen*, *ha-Levi*, *ha-acharon*, *ha-maftir* (prefix *ha-* with a hyphen) | hacharon, hamaftir |
| Rema | Rama |
| *Orach Chayyim*, *Yoreh De'ah* | Orach Chaim, Yoreh Deah |
| Chol HaMoed | Chol Ha-Moed |
| HaChodesh (the Shabbat and its reading) | Ha-Chodesh |
| Ashkenazic, Sephardic (adjectives); Ashkenazim, Sephardim (people) | Ashkenazi, Sephardi |
| chazzan, ba'al korei, Mincha | chazan, Minchah |
| groom | bridegroom; chatan, except as a gloss or in the titles *Chatan Torah* and *Chatan Bereishit* |
| *ta'ut me'akevet* / טָעוּת מְעַכֶּבֶת | taut me'akev |
| Torah, Kaddish (always capitalised) | torah, kaddish |
| half-Kaddish in running text; Half Kaddish as a heading or prayer title | half-kaddish |

- **Hebrew day labels.** In prayer texts, label the words for particular days
  בְּשַׁבָּת (written out), ביו״ט, ביו״ט וחוה״מ, בר״ה, ביו״כ, בר״ה ויו״כ and
  בעשי״ת, without nikkud in the abbreviations. Write Yom Kippur יו״כ, not
  יוה״כ or יוהכ״פ, and use the gershayim ״ (U+05F4), never an ASCII or curly
  quote. `make lint` checks both. The introduction and the glossary explain
  the abbreviations; add any new one there.
  Use the prefix בְּ ("on") in every prayer, adding וְ to join two days
  (ויו״ט). Some siddurim write ל in the oleh's *Mi Shebeirach* (ליו״ט,
  לר״ה); keep ב there too, so that the prayers match, including when copying
  a text from one of them. `make lint` does not check the prefix.
  Label the wording used in Israel בא״י, or בא״י ויש מוסיפים for words added
  there and by some congregations elsewhere.
- **Honour and person.** *Hagbah* and *gelilah* are the honours; the *magbi'ah*
  and the *golel* are the people who do them. An *aliyah* is the honour, the
  *oleh* (plural *olim*) the person. The *maftir* is both the last aliyah and
  the person called for it; the *haftarah* is what he reads.
- **Italics for transliterated terms.** Italicize an everyday term (aliyah,
  oleh, maftir, haftarah, hagbah, gelilah, Kohen, Levi, bimah, tallit, minyan,
  yahrzeit, bar mitzvah, brit, ba'al korei, Kaddish, Shacharit, Mincha, Maariv,
  Musaf, chazzan, halacha, shiva) only where it is introduced or explained;
  elsewhere it is roman. Keep less familiar terms (*acharon*, *posek*,
  *gartel*, *siyum*), words the gabbai calls out (*ya'amod*, *bimkom Kohen*), and the names of prayers and passages
  (*Amidah*, *Vayechal*, *Mi Shebeirach*) in italics. Book titles are always
  italic and Hebrew script never is (see "Content authoring").
- **Hebrew beside transliterated terms.** Give the Hebrew, with nikkud, at the
  first use of each italic term in a chapter's text: `*bimkom Kohen* (בִּמְקוֹם כֹּהֵן)`;
  before a gloss, `*tikkun* (תִּקּוּן, a printed book …)`; for a term that is itself in
  parentheses, `(*mechilah*, מְחִילָה)`, or square brackets when it is one of several
  words there, `(belt or *gartel* [גאַרטל], mantle)`. If the first use is only in
  passing, put it where the term is explained. A folder counts as one chapter.
  Names of festivals and fasts (Pesach, Purim, Tisha B'Av …) get it too, though
  they are roman.
  Skip headings, book titles, full transliterations of a prayer, and terms whose
  Hebrew is already beside them (a prayer block or the chapter title). Check the
  nikkud against a vocalized source and use the same form as the glossary.
- **English.** British spelling: honour, colour, honoured. Use an en dash in
  number ranges (282:20–21), never a hyphen.
- **Note ids** are never printed (the build numbers the notes in order), so gaps
  and letter suffixes (`al5a`) are fine. Don't renumber them; give a new note
  any unused id with the chapter's prefix.
- **Exceptions.** Keep the original spelling in quoted titles, people's names,
  URLs, API references and file names. Put `<!-- style-ok -->` on a line the
  lint should skip. Full transliterations of a prayer follow the pronunciation
  described in `content/torah-blessings.md`.

## Researching and sourcing content

When adding or checking halachic content, prayer texts or citations, use these
references rather than relying on memory. Hebrew liturgical text in particular
must be copied from a reliable source, never reconstructed.

- **[Sefaria](https://www.sefaria.org/)**: the main source for primary texts:
  Tanakh, Talmud, *Mishnah Berurah*, *Shulchan Aruch*, *Kitzur Shulchan Aruch*,
  siddurim and commentaries, in Hebrew with English translations. Use it to
  check citations (e.g. `Shulchan Aruch, Orach Chayyim 135–149` for Torah reading
  laws) and to get exact Hebrew wording. Its public API returns text as JSON,
  e.g. `https://www.sefaria.org/api/v3/texts/Shulchan_Arukh,_Orach_Chayim.135`.
- **[Shulchan Aruch HaRav on Sefaria](https://www.sefaria.org/Shulchan_Arukh_HaRav?tab=contents)**:
  the Alter Rebbe's *Shulchan Aruch* in Hebrew, the primary source for the
  Chabad ruling. Use it to check any *Shulchan Aruch HaRav* citation and to
  read the ruling itself. The title in API references is `Shulchan Arukh HaRav`
  (note the spelling), e.g.
  `https://www.sefaria.org/api/texts/Shulchan_Arukh_HaRav,_Orach_Chayim.282.1?context=0&commentary=0`.
  Use the older `/api/texts/` endpoint; `/api/v3/texts/` did not return it.
  Coverage of *Orach Chayyim* is incomplete: there is no text for simanim 132–154
  (which include 134, 135–147 and 149, the Torah reading laws), and a siman
  with no text returns an empty list, not an error. Check
  `https://www.sefaria.org/api/shape/Shulchan_Arukh_HaRav,_Orach_Chayim`
  (a zero in `chapters` means no text) before concluding that the Alter Rebbe
  says nothing on a point. When Sefaria has no text, do not cite
  *Shulchan Aruch HaRav* for that siman; use the English summaries below to
  find the ruling and say in the PR that Sefaria could not confirm it.
- **[Chabad.org Knowledge Base](https://www.chabad.org/search/default_cdo/aid/67250/jewish/Knowledge-Base.htm)**:
  plain-language explanations of practice and custom (aliyot, Kaddish, Mi
  Sheberach, haftarah, holiday readings). Good for explanatory prose and for
  checking common practice. Note that it reflects Chabad custom, so mention
  where other communities differ.
- **[Chabadpedia](https://chabadpedia.com)**: a wiki of Chabad customs
  (minhagim), practice and Chabad literature. Use it to look up a specific
  Chabad custom and to find the primary source it rests on (e.g. the Alter
  Rebbe's *Shulchan Aruch* or the Rebbe's *Hayom Yom*). It is a wiki, so verify
  claims against the cited source before relying on them, and label the
  result as Chabad custom. Check its Terms of Use before copying any text;
  paraphrase by default.
- **[Shulchan Aruch HaRav](https://shulchanaruchharav.com/)**: Rabbi Yaakov
  Goldstein's English summaries of halacha according to the Alter Rebbe's
  *Shulchan Aruch*, with Chabad custom noted and sources in the footnotes. Use it
  to find the Chabad ruling and practice on a question and the source it rests
  on; cite that primary source (e.g. *Shulchan Aruch HaRav*, *Orach Chayyim*
  282:1), not the site. The content is copyrighted, so paraphrase it.
- **[Sefer HaMinhagim](https://www.chabad.org/library/article_cdo/aid/4125811/jewish/Sefer-HaMinhagim.htm)**:
  the standard compilation of Chabad customs, in English on Chabad.org,
  arranged by the order of the day and the year (prayer, Torah reading,
  Shabbat, festivals). Use it as the primary reference for a Chabad minhag and
  cite it by section (e.g. *Sefer HaMinhagim*, "Torah Reading"). Chabad.org
  content is copyrighted, so paraphrase it.
- **[OpenSiddur](https://opensiddur.org/)**: freely licensed siddur texts and
  translations. Its source repository
  ([github.com/opensiddur/opensiddur](https://github.com/opensiddur/opensiddur))
  holds the texts in machine-readable form. Use it for prayer passages when
  Sefaria's version isn't suitable, or to compare versions (nusach).

Guidelines:

- Cite the primary source (book, siman, se'if) where it helps the gabbai, as a
  note in `notes/` (see above). Don't cite a website as the authority.
  *Sefer HaMinhagim* has no siman or se'if, so cite it by title and section
  (`[^tr12]: *Sefer HaMinhagim*, "Torah Reading".`); cite *Shulchan Aruch HaRav*
  by siman and se'if (`[^al3]: *Shulchan Aruch HaRav*, *Orach Chayyim* 282:1.`).
- When sources disagree on a Chabad custom, prefer *Sefer HaMinhagim*, then
  *Shulchan Aruch HaRav*, and finally Chabadpedia (a wiki, so a last resort).
- Check the licence before copying a translation. Many Sefaria and OpenSiddur
  texts are CC-BY or CC-BY-SA and need attribution. Chabad.org content is
  copyrighted, so paraphrase it rather than copying it.
- When sources disagree on nusach (Ashkenaz, Sefard, Edot HaMizrach), say which
  one the text follows.

## Key variables passed through the template

Boolean `rtl` (derived from `direction: rtl` in `project.yaml`) controls title-page order (Hebrew title first vs. English first), the binding side and the outer side of the running header. The handbook is `ltr` (bound on the left), the bimah sheets `rtl` (bound on the right). `inner_margin` is the margin at the binding; with `two_sided: true` it changes sides on every page.

Heading sizes: H1–H3 must never *look* smaller than any running text (H4+ may). The template measures Hebrew vs. Latin glyph heights at render time and sizes H3 from `prayer_size` and `prayer_hebrew_size` (the Latin and Hebrew sizes in `::: prayer` blocks, which the filter uses as the Typst variables `prayer-size` and `prayer-hebrew-size`); `heading_scale` is the H1 : H3 ratio. The space above and below a heading is its size times `heading_above_scale` (default 1.1) and `heading_below_scale` (default 0.6), also under `typography:`. Headings and Hebrew prayer text request `stretch: 112.5%` because Shofar's bold face is registered as expanded, and plain `weight: "bold"` otherwise picks the regular face. In headings, the running header and the table of contents, `keep-hebrew` in the template boxes each Hebrew phrase so that it is never broken across lines: all of it moves to the next line when it does not fit, so write long titles normally, with no manual line breaks. A phrase runs across spaces, punctuation and matched brackets, up to Latin letters or digits. Don't put bold, italic or other formatting on only part of the Hebrew in a title, and don't nest brackets in it: either splits the phrase, and the parts can print in the wrong order. All other typography and layout values (`hebrew-font`, `latin-font`, `body-size`, `paper`, margins, etc.) flow directly from `project.yaml` → front matter → pandoc template substitution.

## Dependencies

- `pandoc` — Markdown → Typst conversion
- `typst` — Typst → PDF compilation (fetches `auto-bidi` from the package registry on first run)
- `python3` + `pyyaml`

## Fonts in use

| Role       | Family           | Files in `fonts/`         |
|------------|------------------|---------------------------|
| Hebrew     | Shofar           | `ShofarRegular.ttf`, etc. |
| Body/Latin | Source Sans 3    | `source-sans-3/`          |
| Code       | Source Code Pro  | `source-code-pro/`        |
