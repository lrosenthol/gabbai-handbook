#!/usr/bin/env python3
"""Pandoc JSON filter: convert semantic div/span classes to Typst layout.

Run automatically by build.py via pandoc --filter.  Processes the pandoc AST
between markdown parsing and Typst serialisation, so markdown inside divs
(headings, bold, lists, tables, etc.) is still converted normally — only the
wrapper/layout changes.

Adding new layouts
──────────────────
• Simple block wrapper (e.g. centred section): add an entry to DIV_WRAPPERS.
  The dict maps a CSS class name → (typst_before, typst_after) strings that
  are inserted as raw Typst around the already-converted block content.

• Complex block layout (e.g. cover page): add a function to DIV_HANDLERS.
  The function receives (blocks, classes, kvs, meta) and must return a list
  of pandoc block elements (mix of RawBlock and normal AST blocks freely).

• Inline styling (e.g. a styled run of text): add an entry to SPAN_STYLES.
  The value is a Typst template string; use {text} as the placeholder for
  the span's plain-text content.  For a colour that keeps the span's
  markup (e.g. a few words inside a prayer line), add it to PRAYER_COLOURS.

Native Typst pass-through
──────────────────────────
For one-off Typst that doesn't need a reusable class, use pandoc's own raw
block or inline syntax directly in the markdown:

    ```{=typst}
    #pagebreak()
    ```

    [some text]{=typst}   ← inline raw (rarely needed)
"""

import io
import json
import re
import sys
from pandocfilters import walk, RawBlock, RawInline, stringify, Para, Plain, Str, Space


# ── Prayer blocks ─────────────────────────────────────────────────────────────
# Sizes come from project.yaml via Typst variables defined in the template:
#   prayer-size         — the block's base size (English instructions, etc.)
#   prayer-hebrew-size  — Hebrew-script runs.  Shofar looks noticeably smaller
#                         than Source Sans 3 at the same point size, so the
#                         Hebrew (the actual prayer) is set larger to stay
#                         visually dominant over interleaved English.
# The heading sizes in the template are derived from both values, so H1–H3
# never look smaller than prayer text.
#
# Shofar's bold face (ShofarDemi-Bold.ttf) is registered as a *wider* stretch
# (112.5%) than the regular face.  Typst matches stretch before weight, so a
# plain weight: "bold" silently falls back to Shofar Regular.  Hebrew runs
# therefore also request PRAYER_HEBREW_STRETCH so the bold face is selected.

PRAYER_HEBREW_STRETCH = "112.5%"  # selects ShofarDemi-Bold for weight: bold


def _prayer_wrapper(fill: str = "") -> tuple[str, str]:
    fill_arg = f", fill: {fill}" if fill else ""
    return (
        "#block[\n"
        f'  #set text(size: prayer-size, weight: "bold"{fill_arg}, dir: rtl)\n'
        f'  #show regex("\\p{{Hebrew}}+"): set text('
        f'size: prayer-hebrew-size, stretch: {PRAYER_HEBREW_STRETCH})\n',
        "\n]\n",
    )


# ── Prayer colours ────────────────────────────────────────────────────────────
# The colour of the words said only on particular days.  Each class works on a
# whole block (::: prayer-shabbat) or on a few words inside a line
# ([words]{.prayer-high-holidays}); the span keeps the surrounding prayer
# block's size and weight and changes only the colour.  nusach-chabad and
# nusach-israel are span-only: they mark the Chabad wording, in the colour of
# the Chabad boxes, and the wording used in Israel, in a dark orange
# (contrast with white 5.5 : 1).

PRAYER_COLOURS: dict[str, str] = {
    "prayer-shabbat":         "red",
    "prayer-chaggim":         "green",
    "prayer-high-holidays":   "teal",
    "prayer-shabbat-chaggim": "purple",
    "nusach-chabad":          "blue",
    "nusach-israel":          'rgb("#b34700")',
}

PRAYER_OCCASION_LABELS: dict[str, str] = {
    "prayer-shabbat":         "occasion-label-shabbat",
    "prayer-chaggim":         "occasion-label-chaggim",
    "prayer-high-holidays":   "occasion-label-high-holidays",
    "prayer-shabbat-chaggim": "occasion-label-shabbat-chaggim",
}

BARE_PRAYER_CLASSES = {
    f"bare-{prayer_class}": prayer_class
    for prayer_class in PRAYER_OCCASION_LABELS
}


def _prayer_div(colour: str = "") -> tuple[str, str]:
    fill = f", fill: {colour}" if colour else ""
    return (
        f'#block(width: 100%)[\n  #set text(size: prayer-size, weight: "bold"{fill}, dir: rtl)\n'
        '  #set par(justify: false)\n  #set align(right)\n',
        "\n]\n",
    )


# ── Simple div wrappers ───────────────────────────────────────────────────────
# Each entry: css-class → (typst_before, typst_after)
# The inner content is converted to Typst by pandoc's writer as normal.

DIV_WRAPPERS: dict[str, tuple[str, str]] = {
    "pagebreak": ("#pagebreak()\n", ""),
    "typst-centered": (
        "#align(center)[\n",
        "\n]\n",
    ),
    # A centred title over a prayer on a page of its own: it looks like the
    # prayer's level-2 heading but adds no contents entry.
    "prayer-title": (
        "#context block(width: 100%, inset: (bottom: heading-size(2) * 0.3))[\n"
        "#set align(center)\n"
        "#set par(leading: 0.35em, justify: false)\n"
        "#set text(size: heading-size(2), hyphenate: false, ..heading-text)\n",
        "\n]\n",
    ),
    # The transliteration of a prayer, at `transliteration_size` so that it can
    # be read from the bimah.  Write the words in *italics*, as elsewhere, and
    # leave labels ("Congregation:") roman.  A word with a hyphenated prefix
    # (ve-yitkadash) is kept on one line; every quote mark there is an
    # apostrophe (ve-yit'aleh).
    "transliteration": (
        "#block(width: 100%)[\n#set text(size: transliteration-size, hyphenate: false)\n"
        "#set par(justify: false)\n"
        "#show smartquote: \"’\"\n"
        "#show regex(\"[\\\\p{L}’']+(-[\\\\p{L}’']+)+\"): it => box(it)\n",
        "\n]\n",
    ),
    # A smaller English translation printed under the Hebrew on a bimah sheet
    # (a special case used in Mourning so the Hebrew and English fit on one page).
    "translation": (
        "#block(width: 100%, above: 0.8em, below: 0.5em)[\n"
        "#set align(left)\n"
        "#set text(size: translation-size)\n"
        "#set par(leading: 0.5em, justify: false)\n",
        "\n]\n",
    ),
    # A short instruction (when or how a text is said) above the text on the
    # Hebrew page of a bimah sheet.  Kept on the same page as what follows it.
    # Hebrew in it stays upright: Hebrew script is never italic.
    "instruction": (
        "#block(width: 100%, sticky: true)[\n"
        "#set align(center)\n"
        "#set par(justify: false)\n"
        "#set text(style: \"italic\")\n"
        "#show regex(\"\\p{Hebrew}+\"): set text(style: \"normal\")\n",
        "\n]\n",
    ),
    "typst-right": (
        "#align(right)[\n",
        "\n]\n",
    ),
    "typst-left": (
        "#align(left)[\n",
        "\n]\n",
    ),
    # Bibliography entries: a hanging indent sets each entry's first line
    # (the title) off from the lines that follow.
    "bibliography": (
        "#block[\n#set par(hanging-indent: 1.5em)\n",
        "\n]\n",
    ),
    "typst-page": (
        "#page()[\n",
        "\n]\n",
    ),
    "typst-page-unnumbered": (
        "#page(numbering: none)[\n",
        "\n]\n",
    ),
    "prayer": _prayer_div(),
    **{cls: _prayer_div(colour) for cls, colour in PRAYER_COLOURS.items()
       if cls.startswith("prayer-")},
    # Community-specific note boxes
    "note-chabad": (
        '#block(stroke: (left: 2pt + blue), inset: (left: 8pt), width: 100%)[\n'
        '  #text(size: 9pt, fill: blue)[*Chabad / חב״ד*]\\\n',
        "\n]\n",
    ),
    "note-sephardic": (
        "#block(stroke: (left: 2pt + eastern), inset: (left: 8pt), width: 100%)[\n"
        "  #text(size: 9pt, fill: eastern)[*Sephardic / ספרדי*]\\\n",
        "\n]\n",
    ),
    "note-ashkenazic": (
        "#block(stroke: (left: 2pt + maroon), inset: (left: 8pt), width: 100%)[\n"
        "  #text(size: 9pt, fill: maroon)[*Ashkenazic / אשכנזי*]\\\n",
        "\n]\n",
    ),
}


# ── Admonitions ───────────────────────────────────────────────────────────────
# css-class → (label, Typst colour).  Rendered with the `admonition` function
# defined in templates/pandoc-template.typ.  A paragraph that begins with one
# of the labels followed by a colon (e.g. "NOTE: …") is converted the same way.

ADMONITIONS: dict[str, tuple[str, str]] = {
    "note":      ("NOTE",      "luma(90)"),
    "tip":       ("TIP",       "rgb(\"#2e7d32\")"),
    "important": ("IMPORTANT", "rgb(\"#1565c0\")"),
    "warning":   ("WARNING",   "rgb(\"#e65100\")"),
    "caution":   ("CAUTION",   "rgb(\"#c62828\")"),
}

for _cls, (_label, _color) in ADMONITIONS.items():
    DIV_WRAPPERS[_cls] = (
        f"#admonition([{_label}], color: {_color})[\n",
        "\n]\n",
    )

_ADMONITION_PREFIXES = {f"{label}:": cls for cls, (label, _) in ADMONITIONS.items()}


def _admonition_para(block):
    """If `block` is a Para starting with e.g. "NOTE:", return it as an
    admonition (list of blocks); otherwise return None."""
    if block.get("t") != "Para":
        return None
    inlines = block["c"]
    if not inlines or inlines[0].get("t") != "Str":
        return None
    cls = _ADMONITION_PREFIXES.get(inlines[0]["c"])
    if cls is None:
        return None
    rest = inlines[1:]
    while rest and rest[0].get("t") in ("Space", "SoftBreak"):
        rest = rest[1:]
    before, after = DIV_WRAPPERS[cls]
    return [RawBlock("typst", before), Para(rest), RawBlock("typst", after)]


def _label_para(block):
    """If `block` is a whole paragraph in bold ending in a colon (who speaks,
    or which call comes next), return it with more space above, so that it
    groups with the text below it; otherwise return None."""
    if block.get("t") != "Para":
        return None
    inlines = block["c"]
    if len(inlines) != 1 or inlines[0].get("t") != "Strong":
        return None
    if not stringify(inlines).endswith(":"):
        return None
    return [RawBlock("typst", "#block(above: 1.8em, sticky: true)[\n"),
            block, RawBlock("typst", "\n]\n")]


def _special_para(block, meta):
    """The layout of a paragraph that its wording marks out (an admonition or,
    with `space_labels`, a label), or None for an ordinary one."""
    converted = _admonition_para(block)
    if converted is None and _meta_bool(meta, "space-labels"):
        converted = _label_para(block)
    return converted


# ── Span styles ───────────────────────────────────────────────────────────────
# Each entry: css-class → Typst template  ({text} = the span's plain text)

SPAN_STYLES: dict[str, str] = {
    "typst-sc":       '#smallcaps[{text}]',
    "typst-em":       '#emph[{text}]',
    "typst-strong":   '#strong[{text}]',
    "typst-mono":     '#raw("{text}")',
}


# ── Complex div handlers ──────────────────────────────────────────────────────
# Each function: (blocks, classes, kvs, meta) → list[pandoc block element]
# Use stringify(inlines) to pull plain text out of inline AST nodes.

def _meta_bool(meta, key, default=False):
    """Read a boolean value from the pandoc metadata dict."""
    v = meta.get(key)
    if v is None:
        return default
    t = v.get("t")
    if t == "MetaBool":
        return bool(v["c"])
    if t in ("MetaInlines", "MetaBlocks"):
        return stringify(v["c"]).strip().lower() in ("true", "yes", "1")
    return default


def _handle_toc(blocks, classes, kvs, meta):
    """Render a .toc div as an unnumbered Typst outline; the page after it is page 1."""
    title = "Table of Contents"
    # Each outline entry is rendered as a 3-column grid (body | dots | page)
    # so that the page number lives in its own cell and can never be pulled
    # into the RTL bidi run that ends bilingual headings like
    # "Introduction / מָבוֹא".
    typst = (
        "#page(numbering: none)[\n"
        "  #show outline.entry: it => {\n"
        "    set par(justify: false)\n"
        "    link(it.element.location())[\n"
        "      #grid(\n"
        "        columns: (auto, 1fr, auto),\n"
        "        h((it.level - 1) * 1em) + keep-hebrew(it.element.body),\n"
        "        box(width: 1fr, align(bottom, repeat[.])),\n"
        "        context counter(page).at(it.element.location()).first(),\n"
        "      )\n"
        "    ]\n"
        "  }\n"
        # Entries repeat the headings; heading-note leaves their notes out.
        "  #in-repeat.update(true)\n"
        "  #outline(\n"
        f"    title: [{title}],\n"
        "    depth: 2,\n"
        "    indent: 1em,\n"
        "  )\n"
        "  #in-repeat.update(false)\n"
        # Reset at the end of the (last) TOC page so the following page is
        # numbered 1.  An update placed *after* the TOC would land on the
        # next page after its header was drawn, so that header would still
        # show the old number.
        "  #counter(page).update(0)\n"
        "]\n"
    )
    return [RawBlock("typst", typst)]


def _page_side(meta, side):
    """The Typst parity ("odd"/"even") of the pages on the `side` ("right" or
    "left") of an open two-sided book.  Page 1 is on the right in a book bound
    on the left, and on the left in one bound on the right (RTL)."""
    return "even" if _meta_bool(meta, "rtl") == (side == "right") else "odd"


def _handle_transliteration_page(blocks, classes, kvs, meta):
    """Start a .transliteration-page div on the next left-hand page, facing the
    Hebrew.  Its headings repeat those of the Hebrew page, so they look the
    same but are left out of the table of contents and the running header."""
    result = [RawBlock(
        "typst", f'#pagebreak(weak: true, to: "{_page_side(meta, "left")}")')]
    for block in blocks:
        if block.get("t") == "Header":
            level, _, inlines = block["c"]
            if level <= 4:
                text_style = (
                    f"#set text(size: heading-size({level}), ..heading-text)\n")
            else:
                text_style = (
                    f'#set text(size: heading-size({level}), weight: "semibold", '
                    'style: "italic")\n')
            before = (
                f"#context block(above: heading-above({level}), "
                f"below: heading-below({level}))["
                "\n#set align(center)\n"
                f"{text_style}"
                "#set par(leading: 0.35em, justify: false)\n"
                "#set text(hyphenate: false)\n"
                "#heading-title((body: [")
            after = "]))\n]\n"
            result += [
                RawBlock("typst", before),
                Plain(inlines),
                RawBlock("typst", after),
            ]
        else:
            result.append(block)
    return result


def _meta_text(meta, key):
    """Return a metadata value as plain text ('' if missing).

    Lists (e.g. several authors) are joined with ", ".
    """
    v = meta.get(key)
    if v is None:
        return ""
    if v.get("t") == "MetaList":
        return ", ".join(t for t in (stringify(item).strip() for item in v["c"]) if t)
    return stringify(v).strip()


def _typst_str(text):
    """Quote text as a Typst string literal (no markup interpretation)."""
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _handle_cover_page(blocks, classes, kvs, meta):
    """Render a .cover-page div as a centred Typst title page.

    All cover text comes from the document metadata, which build.py fills
    from the `publication:` block of project.yaml — that file is the single
    source of truth:

        title-he  ← publication.title_he
        title     ← publication.title
        subtitle  ← publication.subtitle
        author    ← publication.author
        date      ← publication.date
        issue-date ← publication.issue_date (build.py defaults it to today)
        draft     ← publication.draft

    For RTL publications the Hebrew title comes first; for LTR the English
    title does.  Empty fields are omitted.  Any paragraphs written inside the
    div are rendered as plain centred text below the date (for notes or
    epigraphs).  For a draft, a large DRAFT watermark is set behind the text.
    """
    rtl = _meta_bool(meta, "rtl")

    # (text, typst size/weight args, spacing after)
    title_he = (_meta_text(meta, "title-he"), 'size: 2em, weight: "bold"')
    title_en = (_meta_text(meta, "title"),    'size: 1.5em, weight: "bold"')
    first, second = (title_he, title_en) if rtl else (title_en, title_he)
    items = [
        (*first,  "#v(0.4em)"),
        (*second, "#v(3em)"),
        (_meta_text(meta, "subtitle"), "size: 1.2em", "#v(1em)"),
        (_meta_text(meta, "author"),   "size: 1.1em", "#v(0.5em)"),
        (_meta_text(meta, "date"),     "size: 1em",   "#v(0.3em)"),
        (_meta_text(meta, "issue-date"), "size: 0.9em", ""),
    ]

    lines = []
    for text, args, spacing in items:
        if not text:
            continue
        lines.append(f"#text({args}, {_typst_str(text)})")
        if spacing:
            lines.append(spacing)

    for block in blocks:
        if block["t"] == "Para":
            extra = stringify(block["c"]).strip()
            if extra:
                lines.append("#v(1em)")
                lines.append(f"#text({_typst_str(extra)})")

    # Placed first so it is drawn beneath the cover text.  `draft-color` is
    # defined in templates/pandoc-template.typ.
    watermark = (
        '  #place(center + horizon, rotate(-35deg, text(size: 110pt, '
        'weight: "bold", tracking: 0.1em, fill: draft-color.lighten(75%), '
        '"DRAFT")))\n'
        if _meta_bool(meta, "draft") else ""
    )

    inner = "\n    ".join(lines)
    typst = (
        "#page(numbering: none)[\n"
        f"{watermark}"
        "  #v(1fr)\n"
        "  #align(center)[\n"
        f"    {inner}\n"
        "  ]\n"
        "  #v(1fr)\n"
        "]\n"
    )
    return [RawBlock("typst", typst)]


DIV_HANDLERS = {
    "cover-page": _handle_cover_page,
    "toc":        _handle_toc,
    "transliteration-page": _handle_transliteration_page,
}


# ── Tables ────────────────────────────────────────────────────────────────────
# For a pipe table with any row wider than 72 characters, pandoc derives
# relative column widths from the lengths of the `---` separator lines.  Those
# reflect how the markdown happens to be padded, not the content (e.g. a
# "Number of Scrolls" column squeezed to 9% of the width).  Drop them so the
# template's table rules let Typst size each column to its content.
#
# Auto sizing gives columns of wrapping text about equal widths.  A table inside
# `::: keep-widths` keeps the widths from its separator line instead.

def _auto_table_widths(value):
    attr, caption, colspecs, head, bodies, foot = value
    colspecs = [[align, {"t": "ColWidthDefault"}] for align, _ in colspecs]
    return {"t": "Table", "c": [attr, caption, colspecs, head, bodies, foot]}


def _keep_widths(blocks, meta):
    """The blocks of a .keep-widths div: spans are styled, but tables keep
    their column widths."""
    return [walk(block, _span, "typst", meta) for block in blocks]


# ── Recursive block processor ─────────────────────────────────────────────────
# pandocfilters.walk does NOT call action() on dicts returned as replacements —
# only on items encountered inside lists.  When an outer Div returns its inner
# blocks as part of its replacement list, those inner Div nodes are walked as
# plain dicts and are never matched by the filter.  We therefore pre-process
# blocks ourselves before inserting them into any replacement.

def _process_blocks(blocks, meta):
    result = []
    for block in blocks:
        if block.get('t') == 'Div':
            attrs, inner_blocks = block['c']
            ident, classes, kvs = attrs
            if "keep-widths" in classes:
                result.extend(_keep_widths(inner_blocks, meta))
                continue
            matched = False
            for cls in classes:
                if cls in DIV_HANDLERS:
                    result.extend(DIV_HANDLERS[cls](_process_blocks(inner_blocks, meta), classes, kvs, meta))
                    matched = True
                    break
            if not matched:
                for cls in classes:
                    if cls in DIV_WRAPPERS:
                        before, after = DIV_WRAPPERS[cls]
                        result.append(RawBlock("typst", before))
                        result.extend(_process_blocks(inner_blocks, meta))
                        result.append(RawBlock("typst", after))
                        matched = True
                        break
            if not matched:
                result.append(block)
        elif block.get('t') == 'Table':
            block = walk(block, _span, "typst", meta)
            result.append(_auto_table_widths(block['c']))
        else:
            block = walk(block, _span, "typst", meta)
            converted = _special_para(block, meta)
            result.extend(converted if converted is not None else [block])
    return result


def _span(key, value, fmt, meta):
    """Inline styles.  Called from _transform and, because walk does not
    reach blocks inside a replaced Div, from _process_blocks too."""
    if key != "Span":
        return None
    attrs, inlines = value
    _, classes, _ = attrs
    for cls in classes:
        if cls in PRAYER_COLOURS:
            inner = walk(inlines, _span, fmt, meta)
            return ([RawInline("typst", f"#text(fill: {PRAYER_COLOURS[cls]})[")]
                    + inner + [RawInline("typst", "]")])
        if cls in SPAN_STYLES:
            text = stringify(inlines)
            return RawInline("typst", SPAN_STYLES[cls].format(text=text))
    return None


# ── Notes: footnotes, endnotes or both ────────────────────────────────────────
# build.py appends the text of every note the content uses (from notes/), so
# pandoc hands us ordinary Note elements.  project.yaml's `notes:` block,
# passed in as metadata, chooses the layout.  A note's first paragraph is its
# short reference; any paragraphs after it are the detailed note, which gives
# the sources again in full:
#
#   split      The short reference is a footnote.  If the note has a detailed
#              part, that is an endnote with the footnote's number, and the
#              footnote ends "See note N, p. X"; the list of endnotes
#              therefore skips the numbers of notes without one.  A note cited
#              again repeats the reference and points to the first endnote.
#              The list is placed and headed as in the endnotes style.
#              The other two styles print only the detailed part of a note
#              that has one, and the reference of a note that does not.
#   footnotes  Each note is a Typst footnote.  A note cited again later is
#              not printed again: the later footnote says "See note N".  A
#              chapter that cites any note ends with a horizontal rule.
#   endnotes   Each note becomes a superscript number linking to a numbered
#              list.  With `endnotes_placement: chapter` the list starts a new
#              page at the end of every chapter, headed "Notes for <chapter>"
#              (`chapter_title`), and numbering restarts with each chapter;
#              with `book` there is one "Notes" chapter (`title`) at the end
#              of the book.  A note cited more than once keeps its number.
#
# A chapter is everything from one top-level level-1 heading to the next.
# Pandoc does not keep the [^id] of a note, so a repeated citation is
# recognised by its content: two notes with identical text are one note.
# The Typst helpers (note-number, endnote-ref, detail-ref) are in the template.

def _meta_str(meta, key, default):
    value = meta.get(key)
    return stringify(value) if value else default


def _note_key(blocks):
    return json.dumps(blocks, sort_keys=True)


def _words(text):
    """Plain text as pandoc inlines (Str and Space)."""
    out = []
    for i, word in enumerate(text.split(" ")):
        if i:
            out.append(Space())
        if word:
            out.append(Str(word))
    return out


def _english_part(inlines):
    """The part of a bilingual heading ("English / Hebrew") before the " / "
    separator; the whole heading if it has none."""
    for i, inline in enumerate(inlines):
        if inline.get("t") == "Str" and inline["c"] == "/":
            head = inlines[:i]
            while head and head[-1].get("t") in ("Space", "SoftBreak"):
                head = head[:-1]
            return head
    return inlines


def _map_notes(node, fn, in_header=False):
    """Replace every Note in node with the inlines fn(note, in_header)
    returns, in document order, recursing into every block and inline
    container.  in_header says whether the note is part of a heading."""
    if isinstance(node, list):
        out = []
        for item in node:
            if isinstance(item, dict) and item.get("t") == "Note":
                out.extend(fn(item, in_header))
            else:
                out.append(_map_notes(item, fn, in_header))
        return out
    if isinstance(node, dict):
        in_header = in_header or node.get("t") == "Header"
        return {k: _map_notes(v, fn, in_header) for k, v in node.items()}
    return node


def _heading_note(inline):
    """A heading's note, left out where the table of contents repeats it."""
    return [RawInline("typst", "#heading-note["), inline,
            RawInline("typst", "]")]


def _is_pagebreak(block):
    return (block.get("t") == "Div" and "pagebreak" in block["c"][0][1])


def _by_chapter(blocks, on_note, end_chapter):
    """Pass every note to on_note, and insert the blocks end_chapter(title)
    returns at the end of each chapter, before any page break that opens the
    next one.  title is the chapter's heading (inlines, notes removed), or
    None for anything before the first heading."""
    result, title = [], None
    for block in blocks:
        if block.get("t") == "Header" and block["c"][0] == 1:
            breaks = []
            while result and _is_pagebreak(result[-1]):
                breaks.insert(0, result.pop())
            result += end_chapter(title) + breaks
            title = _map_notes(block["c"][2], lambda note, in_header: [])
        result.append(_map_notes(block, on_note))
    return result + end_chapter(title)


def _footnotes(blocks, meta):
    see = _meta_str(meta, "notes-see", "See note")
    labels = {}
    cited = False   # whether the current chapter cites a note

    def on_note(note, in_header):
        nonlocal cited
        cited = True
        # A heading is repeated in the table of contents, which would
        # duplicate its label, so its notes are never labelled or reused.
        if in_header:
            return _heading_note(note)
        key = _note_key(note["c"])
        if key not in labels:
            labels[key] = f"note-{len(labels) + 1}"
            return [note, RawInline("typst", f"<{labels[key]}>")]
        para = Para(_words(see + " ")
                    + [RawInline("typst", f"#note-number(<{labels[key]}>)"), Str(".")])
        return [{"t": "Note", "c": [para]}]

    def end_chapter(title):
        nonlocal cited
        rule = [{"t": "HorizontalRule"}] if cited else []
        cited = False
        return rule

    return _by_chapter(blocks, on_note, end_chapter)


def _full_text(blocks):
    """Drop the short reference of every note that has a detailed part, which
    repeats the sources in full."""
    def on_note(note, in_header):
        return [{"t": "Note", "c": note["c"][1:] or note["c"]}]
    return _map_notes(blocks, on_note)


_ENDNOTE_LIST = "#endnote-list["


def _endnotes(blocks, meta, split=False):
    per_chapter = _meta_str(meta, "notes-placement", "chapter") == "chapter"
    book_title = _meta_str(meta, "notes-title", "Notes")
    chapter_title = _meta_str(meta, "notes-chapter-title", "Notes for {chapter}")
    section = 1
    see = _meta_str(meta, "notes-see", "See note")
    numbers = {}   # note content → its number in the current section
    pending = []   # the current section's (number, blocks), in number order
    footnotes = 0  # split: footnotes so far in the current section

    def on_split_note(note, in_header):
        nonlocal footnotes
        footnotes += 1   # the number Typst gives this footnote
        reference, detail = note["c"][0], note["c"][1:]
        if detail:
            # "See note" is added to the end of the reference's line.
            if reference["t"] not in ("Para", "Plain"):
                sys.exit("Error: a note with a detailed part must start with "
                         "a paragraph giving its sources, not a list, quote "
                         "or other block; the note reads: "
                         f"{stringify(note['c'])[:80]!r}")
            key = _note_key(note["c"])
            if key not in numbers:
                numbers[key] = footnotes
                pending.append((footnotes, detail))
            n = numbers[key]
            link = RawInline("typst", f"~#detail-ref(<endnote-{section}-{n}>, {n})")
            note = {"t": "Note", "c": [Para(reference["c"] + [Space()]
                                            + _words(see) + [link, Str(".")])]}
        return _heading_note(note) if in_header else [note]

    def on_note(note, in_header):
        key = _note_key(note["c"])
        if key not in numbers:
            numbers[key] = len(numbers) + 1
            pending.append((numbers[key], note["c"]))
        ref = RawInline("typst",
                        f"#endnote-ref(<endnote-{section}-{numbers[key]}>, "
                        f"{numbers[key]})")
        return _heading_note(ref) if in_header else [ref]

    def notes_list(heading):
        nonlocal section
        if not pending:
            return []
        items = []
        for n, body in pending:
            anchor = RawInline("typst", f"#metadata(none)<endnote-{section}-{n}>")
            body = list(body)
            if body and body[0].get("t") in ("Para", "Plain"):
                body[0] = {"t": body[0]["t"], "c": [anchor] + body[0]["c"]}
            else:
                body.insert(0, {"t": "Plain", "c": [anchor]})
            items += [RawBlock("typst", f"#enum.item({n})["), *body,
                      RawBlock("typst", "]")]
        pending.clear()
        numbers.clear()
        section += 1
        return [RawBlock("typst", "#pagebreak(weak: true)"), heading,
                RawBlock("typst", _ENDNOTE_LIST), *items,
                RawBlock("typst", "]")]

    def end_chapter(title):
        nonlocal footnotes
        if not per_chapter:
            return []
        reset = []
        if footnotes:
            reset = [RawBlock("typst", "#counter(footnote).update(0)")]
            footnotes = 0
        before, _, after = chapter_title.partition("{chapter}")
        inlines = _words(before) + _english_part(title or []) + _words(after)
        # Level 2, so the TOC lists it under its chapter.
        return notes_list({"t": "Header",
                           "c": [2, ["", [], []], inlines]}) + reset

    result = _by_chapter(blocks, on_split_note if split else on_note, end_chapter)
    if not per_chapter:
        result += notes_list({"t": "Header",
                              "c": [1, ["", [], []], _words(book_title)]})
    return result


def _notes(blocks, meta):
    style = _meta_str(meta, "notes-style", "footnotes")
    if style == "split":
        return _endnotes(blocks, meta, split=True)
    blocks = _full_text(blocks)
    if style == "endnotes":
        return _endnotes(blocks, meta)
    return _footnotes(blocks, meta)


# ── Run-in prayers ────────────────────────────────────────────────────────────
# ::: run-in around ::: prayer or ::: transliteration blocks sets each of them
# as one paragraph, so that a prayer put together from several files (with the
# words for particular days between them) takes less room on a bimah sheet.
# The words for a particular day keep their colour and get parentheses, as when
# they are written inside a line. A `bare-prayer-*` class on the run-in div
# suppresses that occasion's redundant label and generated parentheses.

def _is_day_span(inline):
    return (inline.get("t") == "Span"
            and any(c in PRAYER_OCCASION_LABELS
                    for c in inline["c"][0][1]))


def _without_occasion_labels(inlines, labels):
    def remove_label(key, value, fmt, meta):
        if key == "Span" and any(
                cls in labels for cls in value[0][1]):
            return []
        return None

    filtered = walk(inlines, remove_label, "typst", {})
    while filtered and filtered[0].get("t") == "Space":
        filtered = filtered[1:]
    while filtered and filtered[-1].get("t") == "Space":
        filtered = filtered[:-1]
    return filtered


def _join_paragraphs(blocks, bare_prayers=frozenset()):
    """The paragraphs of a prayer block as one list of inlines."""
    joined = []
    for block in blocks:
        if block["t"] == "RawBlock" and block["c"][0] == "html":   # a comment
            continue
        if block["t"] == "Div":            # ::: prayer-shabbat etc.
            attrs, inner = block["c"]
            inner = _join_paragraphs(inner, bare_prayers)
            bare_div_classes = set(attrs[1]) & bare_prayers
            if bare_div_classes:
                labels = {
                    PRAYER_OCCASION_LABELS[cls]
                    for cls in bare_div_classes
                }
                inner = _without_occasion_labels(inner, labels)
            piece = [{"t": "Span", "c": [
                attrs, inner]}]
        elif block["t"] in ("Para", "Plain"):
            piece = list(block["c"])
        else:
            sys.exit(f"Error: ::: run-in cannot hold a {block['t']} inside a "
                     f"prayer")
        if piece and _is_day_span(piece[0]):
            day_classes = set(piece[0]["c"][0][1]) & bare_prayers
            if day_classes:
                labels = {
                    PRAYER_OCCASION_LABELS[cls] for cls in day_classes
                }
                piece = _without_occasion_labels(piece, labels)
            else:
                # Inside the first and last spans, so that they take the colour.
                spans = [i for i in piece if i["t"] == "Span"]
                spans[0]["c"][1].insert(0, Str("("))
                spans[-1]["c"][1].append(Str(")"))
        joined += ([Space()] if joined else []) + piece
    return joined


def _run_in(blocks, active=False, bare_prayers=frozenset()):
    """Replace every ::: run-in div with its contents, joining the paragraphs
    of each prayer and transliteration inside it."""
    result = []
    for block in blocks:
        if block.get("t") == "Div":
            attrs, inner = block["c"]
            classes = attrs[1]
            if "run-in" in classes:
                scoped_bare_prayers = bare_prayers | {
                    prayer_class
                    for class_name, prayer_class in BARE_PRAYER_CLASSES.items()
                    if class_name in classes
                }
                result.extend(_run_in(inner, True, scoped_bare_prayers))
                continue
            if active and ("prayer" in classes or "transliteration" in classes):
                inner = [Para(_join_paragraphs(inner, bare_prayers))]
            else:
                inner = _run_in(inner, active, bare_prayers)
            block = {"t": "Div", "c": [attrs, inner]}
        result.append(block)
    return result


# ── Filter entry point ────────────────────────────────────────────────────────

def _transform(key, value, fmt, meta):
    if fmt != "typst":
        return None

    if key == "Div":
        attrs, blocks = value
        ident, classes, kvs = attrs

        if "keep-widths" in classes:
            return _keep_widths(blocks, meta)

        # Complex handler takes precedence
        for cls in classes:
            if cls in DIV_HANDLERS:
                return DIV_HANDLERS[cls](_process_blocks(blocks, meta), classes, kvs, meta)

        # Simple wrapper: first matching class wins
        for cls in classes:
            if cls in DIV_WRAPPERS:
                before, after = DIV_WRAPPERS[cls]
                return [RawBlock("typst", before)] + _process_blocks(blocks, meta) + [RawBlock("typst", after)]

    if key == "Table":
        return _auto_table_widths(value)

    if key == "Para":
        return _special_para({"t": key, "c": value}, meta)

    if key == "Span":
        return _span(key, value, fmt, meta)

    return None


def _right_page_break(meta):
    """A break to the next right-hand page.  A page left blank by it has no
    running header or footer."""
    return ("#[\n#set page(numbering: none)\n"
            f'#pagebreak(weak: true, to: "{_page_side(meta, "right")}")\n]')


def _first_page_break(meta):
    """The same before the first chapter.  Chapter 1 starts on page 1: when a
    blank page comes between it and the table of contents, that page's footer
    sets the page counter back again."""
    return ("#[\n#set page(numbering: none, "
            "footer: { counter(page).update(0); footer-row(false) })\n"
            f'#pagebreak(weak: true, to: "{_page_side(meta, "right")}")\n]')


def _chapter_breaks(blocks, meta):
    """Start every chapter (level-1 heading) on a new page.  The break is
    weak, so it does nothing where the chapter already starts a page (e.g.
    after an explicit ::: pagebreak or at the end of the TOC).  With
    `layout.chapters_start: right` the chapter starts on a right-hand page."""
    right = _meta_text(meta, "chapters-start") == "right"
    first = True
    result = []
    for block in blocks:
        if block.get("t") == "Header" and block["c"][0] == 1:
            page_break = ("#pagebreak(weak: true)" if not right
                          else _first_page_break(meta) if first
                          else _right_page_break(meta))
            first = False
            result.append(RawBlock("typst", page_break))
        result.append(block)
    return result


# ── Facing pages ──────────────────────────────────────────────────────────────
# A Hebrew page is the text between a page break and the .transliteration-page
# that faces it.

def _hebrew_pages(blocks):
    """The (start, end) block ranges of the Hebrew pages, without the page
    break before each."""
    pages, start = [], 0
    for i, block in enumerate(blocks):
        if _is_transliteration_page(block):
            pages.append((start, i))
        if (_breaks_page(block) or _is_own_page(block)
                or _is_transliteration_page(block)):
            start = i + 1
    return pages


def _spread_breaks(blocks, meta):
    """Start every Hebrew page on a right-hand page, whatever comes before it.
    (Its transliteration goes to the next left-hand page.)"""
    blocks = list(blocks)
    for start, _ in _hebrew_pages(blocks):
        if start and _is_pagebreak(blocks[start - 1]):
            blocks[start - 1] = RawBlock("typst", _right_page_break(meta))
    return blocks


HEBREW = re.compile("[\u05d0-\u05ea]")


def _split_title(inlines):
    """The (English, Hebrew) parts of a heading, as plain text."""
    text = stringify(_map_notes(inlines, lambda note, in_header: []))
    parts = re.split(r"\s+/\s+(?=[\u0590-\u05ff])", text, maxsplit=1)
    if len(parts) == 2:
        return parts[0].strip(), parts[1].strip()
    return ("", text.strip()) if HEBREW.search(text) else (text.strip(), "")


def _facing_titles(blocks, meta):
    """With `layout.facing_titles: true`, print only the Hebrew part of the
    headings on a Hebrew page ("English / Hebrew" in the source), and allow
    only English ones on the transliteration page.  The build stops at a
    heading that lacks the part its page needs."""
    if not _meta_bool(meta, "facing-titles"):
        return blocks

    def titled(page):
        out = []
        for block in page:
            if block.get("t") == "Header":
                english, hebrew = _split_title(block["c"][2])
                if not english or not hebrew:
                    sys.exit(f'Error: heading "{english or hebrew}" on a Hebrew '
                             'page must be written "English / Hebrew" '
                             "(layout.facing_titles)")
                out.append(RawBlock(
                    "typst", f"#facing-title.update((he: {_typst_str(hebrew)}, "
                             f"en: {_typst_str(english)}))"))
            elif block.get("t") == "Div":
                block = {"t": "Div", "c": [block["c"][0], titled(block["c"][1])]}
            out.append(block)
        return out

    def check_english(page):
        for block in page:
            if block.get("t") == "Header":
                title = stringify(block["c"][2])
                if HEBREW.search(title):
                    sys.exit(f'Error: heading "{title}" on a transliteration '
                             "page must be in English only (layout.facing_titles)")
            elif block.get("t") == "Div":
                check_english(block["c"][1])

    result, done = [], 0
    for start, end in _hebrew_pages(blocks):
        result += blocks[done:start] + titled(blocks[start:end])
        check_english(blocks[end]["c"][1])
        done = end
    return result + blocks[done:]


# ── Page-fit marks ────────────────────────────────────────────────────────────
# With `layout.check_page_fit: true` (the bimah sheets), the text between two
# page breaks must fit on one page.  Marks at its start and end, and at the end
# of each of its footnotes (a long footnote can run over by itself), record the
# page they land on; check_page_fit() in build.py compares them.  They print
# nothing.  Lists of endnotes are not marked, and a page break inside another
# block stops the build.

def _breaks_page(block):
    """Whether a top-level block is a page break: ::: pagebreak, the break
    before a chapter, or one written as native Typst."""
    return _is_pagebreak(block) or (
        block.get("t") == "RawBlock" and block["c"][0] == "typst"
        and "#pagebreak(" in block["c"][1])


def _is_transliteration_page(block):
    return (block.get("t") == "Div"
            and "transliteration-page" in block["c"][0][1])


# The divs that start a new page of their own accord.
OWN_PAGE_DIVS = {"typst-page", "typst-page-unnumbered"}


def _is_own_page(block):
    return (block.get("t") == "Div"
            and bool(OWN_PAGE_DIVS.intersection(block["c"][0][1])))


def _has_break(node):
    """Whether anything in node starts a new page."""
    if isinstance(node, list):
        return any(_has_break(item) for item in node)
    if not isinstance(node, dict):
        return False
    if (node.get("t") in ("RawBlock", "RawInline") and node["c"][0] == "typst"
            and "#pagebreak(" in node["c"][1]):
        return True
    if (_is_pagebreak(node) or _is_transliteration_page(node)
            or _is_own_page(node)):
        return True
    return _has_break(list(node.values()))


def _headings(blocks):
    """(level, English title) of every heading in blocks, in order."""
    found = []
    for block in blocks:
        if block.get("t") == "Header":
            level, _, inlines = block["c"]
            title = stringify(_map_notes(inlines, lambda note, in_header: []))
            # Up to the Hebrew: "Bar / Bat Mitzvah / …" has two separators.
            title = re.split(r" / (?=[\u0590-\u05ff])", title)[0]
            found.append((level, title.strip()))
        elif block.get("t") == "Div":
            found += _headings(block["c"][1])
    return found


def _page_marks(blocks, meta):
    """Mark the start and end of every intended page, from the first chapter
    on (the cover and the contents before it are pages of their own)."""
    if not _meta_bool(meta, "check-page-fit"):
        return blocks
    result, page = [], []
    number = 0
    sheet = section = ""

    def end_page(before_transliteration=False):
        nonlocal page, number, sheet, section
        blocks, page = page, []
        # A list of endnotes is meant to run over as many pages as it needs.
        if any(b["t"] == "RawBlock" and b["c"] == ["typst", _ENDNOTE_LIST]
               for b in blocks):
            result.extend(blocks)
            return
        headings = _headings(blocks)
        sheet = next((title for level, title in headings if level == 1), sheet)
        # A page with no heading of its own continues the section before it.
        section = headings[0][1] if headings else section
        # A mark on an empty page would keep a weak page break from merging
        # with the break before it.
        if not sheet or all(b["t"] in ("RawBlock", "Null")
                            and b["c"][0] != "typst" for b in blocks):
            result.extend(blocks)
            return
        number += 1
        side = ("transliteration" if _is_transliteration_page(blocks[0])
                else "hebrew" if before_transliteration else "text")
        # The pages of a spread must also be on their own sides of the book.
        parity = (_page_side(meta, "left") if side == "transliteration"
                  else _page_side(meta, "right") if side == "hebrew" else "")
        own_page = _is_own_page(blocks[0])
        # The page is a div that breaks the page itself: marks go inside it.
        wraps = own_page or side == "transliteration"
        inside = blocks[0]["c"][1] + blocks[1:] if wraps else blocks
        if _has_break(inside):
            sys.exit(f"Error: {sheet}: a page break inside another block (on "
                     f"the page \"{section}\") is not supported with "
                     f"layout.check_page_fit; move it out of the block")

        def mark(at):
            return (f'#page-mark(id: {number}, at: "{at}", side: "{side}", '
                    f'parity: "{parity}", '
                    f"sheet: {_typst_str(sheet)}, "
                    f"section: {_typst_str(section)})")

        def mark_note(note, in_header):
            body = list(note["c"])
            end = RawInline("typst", mark("note"))
            if body and body[-1].get("t") in ("Para", "Plain"):
                body[-1] = {"t": body[-1]["t"], "c": body[-1]["c"] + [end]}
            else:
                body.append(Plain([end]))
            return [{"t": "Note", "c": body}]

        blocks = _map_notes(blocks, mark_note)
        start = RawBlock("typst", mark("start"))
        end = RawBlock("typst", mark("end"))
        if wraps:
            # For a transliteration page, after the break its handler adds.
            attrs, inner = blocks[0]["c"]
            inner = [start] + inner + ([end] if own_page else [])
            blocks[0] = {"t": "Div", "c": [attrs, inner]}
        else:
            blocks.insert(0, start)
        result.extend(blocks if own_page else blocks + [end])

    for block in blocks:
        if _breaks_page(block):
            end_page()
            result.append(block)
            continue
        if _is_own_page(block):
            end_page()
            page.append(block)
            end_page()
            continue
        if _is_transliteration_page(block):
            end_page(before_transliteration=True)
        page.append(block)
    end_page()
    return result


# The congregation's answer, written in brackets after a prayer:
# (קָהָל: אָמֵן) or, in a transliteration, (Congregation: *Amen*).
RESPONSE_OPENINGS = ("(קָהָל:", "(Congregation:")


def _keep_responses(node):
    """Join the words of each bracketed response with no-break spaces, so that
    it moves whole to the next line.  Changes `node` in place."""
    joining = False

    def visit(value):
        nonlocal joining
        if isinstance(value, dict):
            kind = value.get("t")
            if kind == "Str":
                if value["c"] in RESPONSE_OPENINGS:
                    joining = True
                elif joining and ")" in value["c"]:
                    joining = False
            elif joining and kind in ("Space", "SoftBreak"):
                value.clear()
                value.update(Str("\u00a0"))
            else:
                if kind in ("Para", "Plain", "Header"):
                    joining = False  # an unclosed bracket ends with its paragraph
                visit(value.get("c"))
        elif isinstance(value, list):
            for item in value:
                visit(item)

    visit(node)


def main():
    """Like pandocfilters.toJSONFilter, but lays out the notes first: that
    needs the whole document (numbering, and endnotes at chapter ends), not
    one element at a time."""
    doc = json.load(io.TextIOWrapper(sys.stdin.buffer, encoding="utf-8"))
    fmt = sys.argv[1] if len(sys.argv) > 1 else ""
    meta = doc.get("meta", {})
    if fmt == "typst":
        blocks = _notes(_run_in(doc["blocks"]), meta)
        blocks = _spread_breaks(_chapter_breaks(blocks, meta), meta)
        doc["blocks"] = _page_marks(_facing_titles(blocks, meta), meta)
        _keep_responses(doc["blocks"])
    doc = walk(doc, _transform, fmt, meta)
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    json.dump(doc, sys.stdout)


if __name__ == "__main__":
    main()
