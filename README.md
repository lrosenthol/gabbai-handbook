# Ya'amod

*Ya'amod: A Gabbai's Guide to the Torah Service* — a bilingual
Hebrew–English handbook for synagogue officers (gabbaim), built with a
Markdown → Pandoc → Typst → PDF pipeline.

## What's in the book

- **Introduction** and table of contents
- **Torah Reading** — the number of aliyot, adding aliyot, calling an oleh,
  the half-Kaddish, maftir, hagbah and gelilah, and correcting errors
- **Torah and Gomel Blessings** — with *Baruch Shepetarani*, said by the father
  of a bar mitzvah
- **Haftarah Blessings**
- **Mi Shebeirach** — for aliyot, hagbah and gelilah, family, the sick (one
  or many; male, female or mixed), births (a boy, a girl, or several children,
  grandparents), bar mitzvah, groom, new members, soldiers and the va'ad
- **Communal Prayers** — for the government (US, UK, other countries), the
  State of Israel, the IDF and captives
- **El Malei Rachamim**
- **Hashkavah** — the Sephardic memorial prayer
- **Simchat Torah**
- **Annex A: Laws of Aliyot**, **Annex B: Special Situations**,
  **Annex C: Laws of the Gabbai** and **Annex D: Glossary** (transliteration, Hebrew and meaning)

## Ya'amod: Bimah Sheets

A second publication, *Ya'amod: Bimah Sheets*, is built by the same pipeline:
large-type reference sheets for the gabbai to keep on the bimah.  Its settings
are in `sheets.yaml` and its sources in `sheets/`.  It has a cover, a table of
contents and these sheets, each with the Hebrew on the right-hand page and its
transliteration on the facing left-hand page:

- **Call to the Torah** — the opening for weekdays, Shabbat and festivals, the
  call for each aliyah (including *bimkom Kohen* and *bimkom Levi*), the
  response after the call, the blessings before and after the reading,
  *Birkat HaGomel* and *Baruch Shepetarani*
- **Mi Shebeirach by day** — one sheet each for weekdays, Shabbat, Yom Tov and
  the High Holidays, with the prayers for the oleh, for his family and for the
  sick
- **Mi Shebeirach for hagbah and gelilah** — for both together and for one person
- **Mi Shebeirach by occasion** — for family occasions (births,
  bar and bat mitzvah, a groom) and for the community (a new member, a
  soldier, the board)
- **Communal Prayers** — the State of Israel, the IDF, captives, the prayers for the governments
  of the United States and the United Kingdom, and for the US Armed Forces
- **Kaddish** — the Half, Full and Rabbis' Kaddish: the text of each, when it is
  said, and the Chabad and Sephardic wording (the handbook has only the
  half-Kaddish, at its place in the Torah reading)
- **Mourning** — *El Malei Rachamim*, the Hashkavah and the Mourner's Kaddish

The prayers are the handbook's own: both publications include the same files
from `content/`.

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
- Citations kept apart from the text in `notes/`, set as footnotes, as
  endnotes (per chapter or at the end of the book) or as both (short
  references in footnotes, details in endnotes) from `project.yaml`
- Draft mode: DRAFT watermark on the cover and DRAFT in every header and footer
- Content lints for the maqaf (־), the divine name (ה׳), the style sheet's
  spellings and the Amen response marks
- Print-ready, two-sided US Letter PDFs: the handbook is bound on the left, the bimah
  sheets on the right (`direction` in the project file)

## Prerequisites

- [Pandoc](https://pandoc.org/)
- [Typst](https://typst.app/) (fetches `auto-bidi` from the package registry
  on first run)
- Python 3 with [PyYAML](https://pyyaml.org/) and
  [pandocfilters](https://pypi.org/project/pandocfilters/)
- [Hugo](https://gohugo.io/) (extended edition), for the website only

```bash
make deps      # pip install -r requirements.txt
make check     # verify pandoc, typst, hugo, python and pyyaml are installed
```

## Building

```bash
make all       # lint, then build both publications
make handbook  # lint, then build "Ya'amod.pdf" only
make sheets    # lint, then build "Ya'amod - Bimah Sheets.pdf" only
make draft     # build both marked as drafts (same as `make DRAFT=1`)
make sheets-draft  # build the bimah sheets as a draft (`make sheets DRAFT=1`)
make lint      # check maqaf, divine name, style-sheet spellings and Amen marks
make clean     # remove build/ and the output PDFs
make watch     # rebuild on file changes (fswatch on macOS, inotify-tools on Linux)
```

The build is driven by `scripts/build.py` (`python3 scripts/build.py [--draft]
[project.yaml | sheets.yaml]`). It reads the project file, combines and preprocesses the
Markdown, runs Pandoc with the Typst template and the `typst_filter.py` filter,
and compiles the result with Typst. The Makefile also rebuilds when the draft
setting or the build date changes, since the cover shows the issue date.

## Website

`site/` holds a small website about the handbook, its companion
the bimah sheets, and their author, built with [Hugo](https://gohugo.io/). It is
not the book: it shows images of pages of the two publications, never their text.

```bash
make site-serve   # build both publications, render the page images, serve the site
                  # with live reload at http://localhost:1313/
make site         # the same, built into build/site/
```

- The title, Hebrew title (if there is one), subtitle and author come from
  `project.yaml` (for the bimah sheets, `sheets.yaml`), and the fonts from `fonts/`, so the site and the books stay in step.
- The pages shown are listed in `site/previews.yaml` (`pages` for the handbook,
  `sheets` for the bimah sheets);
  `scripts/page_previews.py` renders them from the current build with Typst.
- The text is in `site/data/homepage.yaml`, one block per section. Sections
  still to be written (author, contact, a quotation) are there with
  `enable: false`, which hides them. To sell or offer the book, set the
  banner's `button` label and link.
- The design is the [Influencer](https://github.com/gethugothemes/influencer-hugo)
  theme (MIT). The parts used are in `site/themes/influencer/`; the site's own
  templates are in `site/layouts/` and its styles in `site/assets/scss/`.

The workflow `.github/workflows/site.yml` builds the site for every pull
request that touches it, the handbook or the bimah sheets, and publishes it to GitHub Pages when the
change is merged into `main`. Pull requests that change only this README are
built and linted too, but merging them does not republish the site, which does
not use it. (One-time setup: in the repository's Settings →
Pages, set the source to "GitHub Actions".)

The site's address is <https://gabbai.info/>. The domain is set in the same
place (Settings → Pages → Custom domain), not by a `CNAME` file, and its DNS
records are kept at Squarespace. The workflow asks GitHub for the address;
`baseURL` in `site/hugo.toml` is the default for local builds.

## Project structure

```
content/          Markdown sources; subfolders become chapters
                  (mishebairachs/, communal/)
notes/            Citation text, one file per chapter ([^id]: …)
images/           Images referenced in content
fonts/            Shofar, Source Sans 3, Source Serif 4, Source Code Pro
sheets/           Markdown sources of the bimah sheets
templates/        pandoc-template.typ (Pandoc template that renders to Typst)
site/             The book's website (Hugo): content/, layouts/, assets/,
                  previews.yaml (pages of the books shown on the site)
scripts/
  build.py              build driver
  preprocess.py         image path rewriting
  typst_filter.py       Pandoc filter for layout classes and admonitions
  check_maqaf.py        lint: maqaf between Hebrew words (--fix available)
  check_divine_name.py  lint: divine name written ה׳
  check_style.py        lint: spellings from the style sheet in CLAUDE.md
  check_amen.py         lint: a response mark after each ve-nomar/ve-imru Amen
  page_previews.py      page images of both publications for the website
project.yaml      Handbook metadata, typography, layout, content order
sheets.yaml       The same for the bimah sheets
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
`notes/<chapter>.md` as `[^id]: *Shulchan Aruch*, *Orach Chayyim* 135:1.`
A detailed note, if there is one, follows as a second, indented paragraph.
The `notes:` block of `project.yaml` chooses how they are printed:

```yaml
notes:
  style: split                # or endnotes, or footnotes (the default)
  endnotes_placement: chapter # or book
  footnote_size: "9pt"        # both must be smaller than body_size
  endnote_size: "10pt"
```

Content authoring rules (maqaf, divine name, sourcing from
Sefaria and other references) and the full list of layout classes are in
[CLAUDE.md](CLAUDE.md).

## License

Apache License 2.0 — see [LICENSE](LICENSE).
