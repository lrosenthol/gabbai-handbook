# Gabbai Handbook / מַדְרִיךְ לְגַּבַּאי

*The Gabbai's Handbook: A How-To Manual for Gabbi'im* — a bilingual
Hebrew–English handbook for synagogue officers (gabbaim), built with a
Markdown → Pandoc → Typst → PDF pipeline.

## What's in the book

- **Introduction** and table of contents
- **Torah Reading** — the number of aliyot, adding aliyot, calling an oleh,
  and what to do when no Kohen or Levi is present
- **Torah and Gomel Blessings**
- **Haftarah Blessings**
- **Mi Shebeirach** — for aliyot, hagbah and gelilah, family, the sick (one
  or many; male, female or mixed), births (a boy, a girl, or several children,
  grandparents), bar mitzvah, chatan, new members, soldiers and the va'ad
- **Communal Prayers** — for the government (US, UK, other countries), the
  State of Israel, the IDF and captives
- **Kaddishim** — Mourner's, Full, Rabbis' and Half Kaddish
- **El Malei Rachamim**
- **Simchat Torah**
- **Annex A: Laws of Aliyot** and **Annex B: Laws of the Gabbai**

## Gabbai Bimah Sheets

A second publication, *Gabbai Bimah Sheets*, is built by the same pipeline:
large-type reference sheets for the gabbai to keep on the bimah.  Its settings
are in `sheets.yaml` and its sources in `sheets/`.  It has a cover, a table of
contents and these sheets:

- **Call to the Torah** — the opening for weekdays, Shabbat and festivals, the
  call for each aliyah (including *bimkom Kohen* and *bimkom Levi*), and the
  response after the call

## Features

- Hebrew and English written naturally in the same Markdown files, with
  automatic per-paragraph direction via
  [`auto-bidi`](https://typst.app/universe/package/auto-bidi)
- Cover page, running header and PDF metadata generated from `project.yaml`
- Semantic layout classes: prayer blocks (colour-coded for Shabbat, chaggim
  and the High Holidays), NOTE/TIP/WARNING-style admonitions, centred and
  unnumbered pages, small caps
- Chapters built from folders, with prayer variants nested under their parent
  section
- Includes: a prayer text kept in its own file and pulled into a chapter with
  a `{.include}` block
- Citations kept apart from the text in `notes/`, set as footnotes or as
  endnotes (per chapter or at the end of the book) from `project.yaml`
- Draft mode: DRAFT watermark on the cover and DRAFT in every header and footer
- Content lints for the maqaf (־) and the divine name (ה׳)
- Print-ready, two-sided A4 PDF with RTL binding

## Prerequisites

- [Pandoc](https://pandoc.org/)
- [Typst](https://typst.app/) (fetches `auto-bidi` from the package registry
  on first run)
- Python 3 with [PyYAML](https://pyyaml.org/) and
  [pandocfilters](https://pypi.org/project/pandocfilters/)

```bash
make deps      # pip install -r requirements.txt
make check     # verify pandoc, typst, python and pyyaml are installed
```

## Building

```bash
make all       # lint, then build both publications
make handbook  # lint, then build "Gabbai's Handbook.pdf" only
make sheets    # lint, then build "Gabbai Bimah Sheets.pdf" only
make draft     # build both marked as drafts (same as `make DRAFT=1`)
make sheets-draft  # build the bimah sheets as a draft (`make sheets DRAFT=1`)
make lint      # check maqaf and divine-name spelling in content/, notes/ and sheets/
make clean     # remove build/ and the output PDFs
make watch     # rebuild on file changes (fswatch on macOS, inotify-tools on Linux)
```

The build is driven by `scripts/build.py` (`python3 scripts/build.py [--draft]
[project.yaml | sheets.yaml]`). It reads the project file, combines and preprocesses the
Markdown, runs Pandoc with the Typst template and the `typst_filter.py` filter,
and compiles the result with Typst. The Makefile also rebuilds when the draft
setting or the build date changes, since the cover shows the issue date.

## Project structure

```
content/          Markdown sources; subfolders become chapters
                  (mishebairachs/, communal/, kaddishim/)
notes/            Citation text, one file per chapter ([^id]: …)
images/           Images referenced in content
fonts/            Shofar, Source Sans 3, Source Serif 4, Source Code Pro
sheets/           Markdown sources of the Gabbai Bimah Sheets
templates/        pandoc-template.typ (Pandoc template that renders to Typst)
scripts/
  build.py              build driver
  preprocess.py         image path rewriting
  typst_filter.py       Pandoc filter for layout classes and admonitions
  check_maqaf.py        lint: maqaf between Hebrew words (--fix available)
  check_divine_name.py  lint: divine name written ה׳
project.yaml      Handbook metadata, typography, layout, content order
sheets.yaml       The same for the Gabbai Bimah Sheets
```

## Customizing

Edit `project.yaml` to change the title, Hebrew title, subtitle, author, dates,
draft flag, fonts, sizes, paper, margins and the order of content. A
`folder:` entry becomes a chapter; `{file: name, level: 3}` nests a file one
level deeper.  `sheets.yaml` does the same for the bimah sheets; its `paths:`
block points the build at `sheets/` (content), `sheets/notes/` (citations) and
`build/sheets/` instead of the defaults `content/`, `notes/` and `build/`.

To pull another Markdown file into a content file, list its path (relative to
the including file) in an `include` block:

````markdown
```{.include}
haftarah-blessings/shabbat.md
```
````

Citations are marked in the text with `[^id]`; their text goes in
`notes/<chapter>.md` as `[^id]: Shulchan Aruch, *Orach Chayyim* 135:1.`
The `notes:` block of `project.yaml` chooses how they are printed:

```yaml
notes:
  style: endnotes             # or footnotes (the default)
  endnotes_placement: book    # or chapter
```

Content authoring rules (maqaf, divine name, sourcing from
Sefaria and other references) and the full list of layout classes are in
[CLAUDE.md](CLAUDE.md).

## License

Apache License 2.0 — see [LICENSE](LICENSE).
