// pandoc-template.typ
// Pandoc template (uses dollar-sign-variable syntax) for Hebrew+English publications.
// Pandoc fills in all tokens; the output is plain Typst fed to `typst compile`.
//
// Variables set by build.py via YAML front matter:
//   title, title-he, subtitle, author, date, issue-date, draft (bool)
//   rtl (bool), hebrew-font, latin-font, code-font
//   body-size, prayer-size, prayer-hebrew-size, transliteration-size, translation-size, heading-scale
//   heading-above-scale, heading-below-scale, paper
//   top-margin, bottom-margin, inner-margin, outer-margin, two-sided
//   notes-style, notes-placement, notes-title, notes-chapter-title, notes-see (read by the filter)
//   footnote-size, endnote-size

// ── PDF document properties ──────────────────────────────────────────────────
// Title and author come from project.yaml (publication.title / .author), the
// same values used for the cover page and running header.  Typst requires the
// author as plain strings, so flatten the rendered content.

#let _plain-text(it) = {
  if type(it) == str { it }
  else if it.has("text") { it.text }
  else if it.has("children") { it.children.map(_plain-text).join() }
  else if it.has("body") { _plain-text(it.body) }
  else if it == [ ] { " " }
  else { "" }
}

#set document(
$if(title)$
  title: [$title$],
$endif$
$if(author)$
  author: ($for(author)$_plain-text([$author$]), $endfor$),
$endif$
)

// ── Bidirectional text (auto-bidi) ────────────────────────────────────────────
// auto-bidi detects RTL/LTR per paragraph automatically; no manual direction
// wrappers are needed in the source text.

#import "@preview/auto-bidi:0.1.0": *
#show: auto-dir.with(
  hebrew-font: ("$hebrew-font$",),
  english-font: ("$latin-font$",),
  base-font:    "$latin-font$",
)

// ── Draft marking ────────────────────────────────────────────────────────────
// `publication.draft: true` in project.yaml marks the cover (see the
// cover-page handler in scripts/typst_filter.py) and the
// footer of every page.  `draft-mark` is empty for a final build.

#let draft-color = rgb("#c0392b")
$if(draft)$
#let draft-mark = text(fill: draft-color, weight: "bold", tracking: 0.15em)[DRAFT]
$else$
#let draft-mark = []
$endif$

// ── Hebrew in titles ─────────────────────────────────────────────────────────

// Keep each Hebrew phrase of a title on one line: a line break inside it reads
// badly, above all in an English title, where the second line starts at the
// left.  An unbreakable box moves the whole phrase to the next line when it
// does not fit after the English; only a phrase wider than the page wraps.
// A phrase runs across spaces and punctuation up to Latin letters or digits:
// two boxes in an English title would be laid out left to right, putting the
// Hebrew in the wrong order.  A bracket belongs to the phrase only with its
// partner, so in "Hagbah (X)" both stay outside the box.  The box is set
// right to left so that brackets and punctuation at its ends fall correctly.
// Also used for the running header and the table of contents (see the filter).
#let hebrew-gap = "[^\\p{Latin}\\p{Nd}()\\[\\]]"
#let hebrew-words = "\\p{Hebrew}+(?:" + hebrew-gap + "+\\p{Hebrew}+)*"
#let hebrew-item = (
  "(?:\\(" + hebrew-words + "[.,:;!?]?\\)"
    + "|\\[" + hebrew-words + "[.,:;!?]?\\]"
    + "|" + hebrew-words + ")"
)
#let hebrew-phrase = regex(hebrew-item + "(?:" + hebrew-gap + "*" + hebrew-item + ")*")
#let keep-hebrew(body) = {
  show hebrew-phrase: it => box(text(dir: rtl, it))
  body
}

// ── Running header / footer helpers ──────────────────────────────────────────

// The footer row.  Final build: the book's title, centred.  Draft: the title
// on the left, DRAFT in the centre and the issue date (red) on the right.
// Unnumbered pages show only the draft marking.
$if(draft)$
#let footer-row(numbered) = grid(columns: (1fr, auto, 1fr), column-gutter: 1em,
  align(left)[#if numbered [$title$]],
  draft-mark,
  align(right, text(fill: draft-color)[$issue-date$]),
)
$else$
#let footer-row(numbered) = if numbered { align(center)[$title$] }
$endif$

// A note on a heading is left out where the heading is repeated: in the table
// of contents (the TOC handler in the filter sets this state) and in the
// running header.
#let in-repeat = state("in-repeat", false)
#let heading-note(body) = context if not in-repeat.get() { body }

// Whether the current page is a right-hand page: the cover, page 1, stands
// alone, on the left when bound on the right.  Requires context.
#let on-right-page() = calc.$if(rtl)$even$else$odd$endif$(here().page())

// With `layout.facing_titles`, the filter sets this state before each heading of
// a Hebrew page to the two parts of its title, (he: "…", en: "…").  The heading
// then prints only the Hebrew, and the running header the part for the side it
// is on, while the table of contents and the PDF bookmarks keep both.
#let facing-title = state("facing-title", none)
#let heading-title(it) = {
  context {
    let facing = facing-title.get()
    keep-hebrew(if facing == none { it.body } else { facing.he })
  }
$if(facing-titles)$
  facing-title.update(none)
$endif$
}

// The title of the chapter (level-1 heading listed in the TOC) the current
// page belongs to: one that starts on this page, else the last one before it.
#let current-chapter() = {
  let page = here().page()
  let chapters = query(heading.where(level: 1, outlined: true))
  let starting = chapters.filter(h => h.location().page() == page)
  let chapter = if starting.len() > 0 { starting.first() } else {
    chapters.filter(h => h.location().page() < page).at(-1, default: none)
  }
  // Like the table of contents, the header repeats the heading without its
  // note: a second footnote mark would also advance the footnote counter.
  if chapter != none {
    let facing = facing-title.at(chapter.location())
    in-repeat.update(true)
    keep-hebrew(if facing == none { chapter.body }
      else if on-right-page() { facing.he } else { facing.en })
    in-repeat.update(false)
  }
}

// ── Page layout ──────────────────────────────────────────────────────────────

#set page(
  paper: "$paper$",
  margin: (
    top:    $top-margin$,
    bottom: $bottom-margin$,
$if(two-sided)$
    inside:  $inner-margin$,
    outside: $outer-margin$,
$elseif(rtl)$
    right:  $inner-margin$,
    left:   $outer-margin$,
$else$
    left:   $inner-margin$,
    right:  $outer-margin$,
$endif$
  ),
$if(two-sided)$
  binding: $if(rtl)$right$else$left$endif$,
$endif$
  // Page numbers run consecutively through the whole book: the counter is
  // reset once, after the table of contents, and never per chapter.  Pages
  // set with `numbering: none` (cover, TOC, `typst-page-unnumbered`) get no
  // running header or footer, except the draft marking (see below).
  //
  // Header: page number on the outer side, the current chapter's title on
  // the inner side; a rule underneath.
  // Footer: a rule, then `footer-row` (book title; DRAFT and date in drafts).
  numbering: "1",
  header: context {
    if here().page-numbering() != none [
      #set text(size: 0.85em)
      #let chapter = current-chapter()
      // By the page's place in the PDF, as Typst does for the margins, so that
      // the two agree however long the table of contents is.  The outer side
      // of a left-hand page is the left, and of a right-hand page the right.
      #if not on-right-page() [
        #grid(columns: (auto, 1fr), column-gutter: 1em,
          align(left)[#counter(page).display()],
          align(right)[#chapter],
        )
      ] else [
        #grid(columns: (1fr, auto), column-gutter: 1em,
          align(left)[#chapter],
          align(right)[#counter(page).display()],
        )
      ]
      #line(length: 100%, stroke: 0.4pt)
    ]
  },
  footer: context {
    set text(size: 0.85em)
    if here().page-numbering() != none [
      #line(length: 100%, stroke: 0.4pt)
      #footer-row(true)
    ] else [
      #footer-row(false)
    ]
  },
)

// ── Typography ────────────────────────────────────────────────────────────────

// Font assignment is owned entirely by auto-dir above (with covers-based
// per-script stacks). We only set size and other non-font attributes here.
#set text(size: $body-size$)

#show raw: set text(font: "$code-font$", size: 0.9em)

// ── Paragraph style ───────────────────────────────────────────────────────────

// Paragraphs are separated by vertical space only — no first-line indent.
#set par(
  justify:           true,
  leading:           0.75em,
  first-line-indent: 0em,
)

// ── Headings ──────────────────────────────────────────────────────────────────

// Rule: H1–H3 must never LOOK smaller than any running text.  The largest
// running text is prayer text (Hebrew at prayer-hebrew-size, Latin at
// prayer-size).  Point size alone is not enough because the scripts differ: Shofar's Hebrew letters stand taller per
// em than Source Sans lowercase.  So we measure, at render time, the ink
// height of a Hebrew letter and of a Latin x-height in the configured fonts,
// and size H3 so that its smallest-looking glyphs are at least as tall as the
// biggest-looking glyphs in prayer text.  H2 and H1 then step up
// geometrically, H1 = heading-scale x H3.
//
// H4 and deeper may be smaller than prayer text.  H4 sits a full
// heading-scale step below H3 (so the H3 -> H4 drop is not much larger than
// H2 -> H3); H5 and H6 use body size and are distinguished by weight/style.
//
// Shofar registers its bold face with an expanded stretch (112.5%), and
// Typst matches stretch before weight, so "bold" alone silently selects the
// regular face.  Headings request that stretch so Hebrew renders in bold too;
// Latin fonts without an expanded face fall back to their normal width.

#let prayer-size = $prayer-size$
#let prayer-hebrew-size = $prayer-hebrew-size$
#let transliteration-size = $transliteration-size$
#let translation-size = $translation-size$
#let heading-text = (weight: "bold", stretch: 112.5%)

// Ink height (baseline to top of glyph) at 100pt.  Requires context.
#let _ink(font, glyph) = measure(text(
  font: font, size: 100pt, top-edge: "bounds", bottom-edge: "baseline",
  ..heading-text, glyph,
)).height

#let heading-size(level) = {
  if level >= 5 { return $body-size$ }
  let hebrew = _ink("$hebrew-font$", "ה")
  let latin  = _ink("$latin-font$", "x")
  // Make the smallest heading glyph match the largest prayer glyph.  The
  // ink heights are at 100pt, so scale each by its prayer size / 100pt.
  let prayer-ink = calc.max(hebrew * (prayer-hebrew-size / 100pt),
                            latin  * (prayer-size / 100pt))
  let h3 = 100pt * (prayer-ink / calc.min(hebrew, latin))
  if level == 4 { return h3 / $heading-scale$ }
  h3 * calc.pow($heading-scale$, (3 - level) / 2)
}

#let heading-above(level) = heading-size(level) * $heading-above-scale$
#let heading-below(level) = heading-size(level) * $heading-below-scale$

$if(centre-headings)$
#show heading: set align(center)
$endif$
#show heading.where(level: 1): it => context block(above: heading-above(1), below: heading-below(1))[
  #set text(size: heading-size(1), ..heading-text)
  #set par(leading: 0.35em, justify: false)
  #set text(hyphenate: false)
  #heading-title(it)
]
#show heading.where(level: 2): it => context block(above: heading-above(2), below: heading-below(2))[
  #set text(size: heading-size(2), ..heading-text)
  #set par(leading: 0.35em, justify: false)
  #set text(hyphenate: false)
  #heading-title(it)
]
#show heading.where(level: 3): it => context block(above: heading-above(3), below: heading-below(3))[
  #set text(size: heading-size(3), ..heading-text)
  #set par(leading: 0.35em, justify: false)
  #set text(hyphenate: false)
  #heading-title(it)
]
#show heading.where(level: 4): it => context block(above: heading-above(4), below: heading-below(4))[
  #set text(size: heading-size(4), ..heading-text)
  #set par(leading: 0.35em, justify: false)
  #set text(hyphenate: false)
  #heading-title(it)
]
#show heading.where(level: 5): it => block(above: heading-above(5), below: heading-below(5))[
  #set text(size: heading-size(5), weight: "semibold", style: "italic")
  #set par(leading: 0.35em, justify: false)
  #set text(hyphenate: false)
  #heading-title(it)
]
#show heading.where(level: 6): it => block(above: heading-above(6), below: heading-below(6))[
  #set text(size: heading-size(6), weight: "semibold", style: "italic")
  #set par(leading: 0.35em, justify: false)
  #set text(hyphenate: false)
  #heading-title(it)
]

// ── Lists ─────────────────────────────────────────────────────────────────────

#set list(indent: 1.2em, body-indent: 0.5em)
#set enum(indent: 1.2em, body-indent: 0.5em)

// ── Tables ────────────────────────────────────────────────────────────────────

// Header row: bold text on a light grey band.  Body rows: a hairline under
// each row; no vertical rules.  Column widths are left to Typst (the filter
// strips pandoc's markdown-derived widths).

#let table-header-fill = luma(225)
#let table-rule        = 0.5pt + luma(195)

#set table(
  inset:  (x: 7pt, y: 5pt),
  fill:   (x, y) => if y == 0 { table-header-fill },
  stroke: (x, y) => if y > 0 { (bottom: table-rule) },
)
// pandoc emits a table.hline() under the header; the grey band already marks it
#set table.hline(stroke: none)
#show table.cell.where(y: 0): set text(weight: "bold")
// pandoc wraps tables in align(center); keep that for the table's placement
// but start-align cell text (columns marked :---: in markdown stay centred).
// Justification opens wide gaps in narrow cells, so turn it off.
#show table: set align(start)
#show table: set par(justify: false)
// Keep the Hebrew words of a phrase in a cell on one line by joining them with
// no-break spaces.  Not the box used for titles ("Hebrew in titles"): colour,
// bold or a footnote mark on part of a phrase splits the box, and the parts
// then print in the wrong order.  A phrase wider than its column overflows.
#let hebrew-run = regex("\\p{Hebrew}+(?:[,.;:]? +\\p{Hebrew}+)+")
#show table: it => {
  show hebrew-run: run => {
    show " ": sym.space.nobreak
    run
  }
  it
}
// Pandoc wraps tables in a figure, which will not split across pages by
// default; long tables then overflow the page and overprint the next rows.
#show figure.where(kind: table): set block(breakable: true)

// ── Horizontal rule ──────────────────────────────────────────────────────────

#let horizontalrule = block(above: 1em, below: 1em)[
  #line(length: 100%, stroke: 0.4pt)
]

// ── Block quotes ─────────────────────────────────────────────────────────────

#show quote: it => block(
  inset: (left: 2em, right: 2em),
  above: 0.8em,
  below: 0.8em,
)[#it]

// ── Admonitions (NOTE, TIP, …) ───────────────────────────────────────────────
// Emitted by scripts/typst_filter.py for `::: note` (and tip / important /
// warning / caution) divs, and for paragraphs that begin with "NOTE:".
// Styled after ISO notes / AsciiDoc admonitions: a bold label above slightly
// smaller body text in a lightly tinted, fully bordered box (a full border
// rather than a side bar, so it reads the same in RTL and LTR paragraphs).

#let admonition(label, color: luma(90), body) = block(
  width:  100%,
  inset:  (x: 10pt, y: 8pt),
  radius: 3pt,
  stroke: 0.6pt + color,
  fill:   color.lighten(92%),
  above:  1em,
  below:  1em,
  breakable: true,
)[
  // Sticky, so that a page break never leaves the label behind on its own.
  #block(sticky: true, below: 0.6em, text(size: 0.8em, weight: "bold", fill: color, tracking: 0.08em, label))
  #set text(size: 0.92em)
  #body
]

// ── Cross-references ─────────────────────────────────────────────────────────
// Internal markdown links ([text](#heading-id)) become links to Typst labels.
// Append the target's page number so the reference also works in print.

#show link: it => {
  if type(it.dest) == label {
    it
    context [ (p.~#counter(page).at(it.dest).first())]
  } else {
    it
  }
}

// ── Notes ────────────────────────────────────────────────────────────────────
// Used by scripts/typst_filter.py; `notes.style` in project.yaml picks one.
// Both link to a location rather than a label, so the cross-reference rule
// above does not append a page number.

// Both print smaller than the text (`footnote_size`, `endnote_size`).
#show footnote.entry: set text(size: $footnote-size$)
#let endnote-list(body) = {
  set text(size: $endnote-size$)
  body
}

// Footnotes: the number of an earlier footnote, for "See note N".
#let note-number(target) = context {
  link(locate(target), numbering("1", ..counter(footnote).at(target)))
}

// Endnotes: the superscript marker in the text, linking to the note.
#let endnote-ref(target, n) = context super(link(locate(target), str(n)))
// Split notes: the number and page of the endnote with a footnote's details,
// after the footnote's "See note".
#let detail-ref(target, n) = context {
  let place = locate(target)
  link(place)[#n, p.~#counter(page).at(place).first()]
}

// ── Page-fit marks ───────────────────────────────────────────────────────────
// Prints nothing: records the page it lands on, for the check that each page
// of a bimah sheet fits (`_page_marks` in the filter, `check_page_fit` in
// build.py, which reads the marks with `typst query`).
#let page-mark(..info) = context [#metadata(
  (..info.named(), page: here().page()),
)<page-mark>]

// ── Body ──────────────────────────────────────────────────────────────────────

$body$
