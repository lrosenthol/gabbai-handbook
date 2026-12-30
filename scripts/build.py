#!/usr/bin/env python3
"""Main build script: Markdown → Pandoc → Typst → PDF."""

import datetime
import json
import re
import subprocess
import sys
import shutil
from pathlib import Path
from typing import Any

import yaml
from typing import Optional

# Make sibling scripts importable
sys.path.insert(0, str(Path(__file__).parent))
from preprocess import preprocess  # noqa: E402

ROOT       = Path(__file__).resolve().parent.parent
# Where a publication's sources and build files live.  These are the
# defaults (the handbook); a project file can change them in its `paths:`
# block, which configure_paths() applies before the build starts.
BUILD_DIR  = ROOT / "build"
CONTENT    = ROOT / "content"
NOTES      = ROOT / "notes"
IMAGES     = ROOT / "images"
FONTS      = ROOT / "fonts"
TEMPLATES  = ROOT / "templates"


# ── Helpers ───────────────────────────────────────────────────────────────────

def load_project(path: Path) -> dict[str, Any]:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


PATH_KEYS = ("content", "notes", "build")


def configure_paths(project: dict[str, Any]) -> None:
    """Apply the project file's `paths:` block (folders relative to the
    repository root), so that one build script serves every publication:
    the handbook reads content/ and notes/ and builds in build/; the bimah
    sheets read sheets/ and build in build/sheets/."""
    global CONTENT, NOTES, BUILD_DIR
    paths = project.get("paths") or {}
    if not isinstance(paths, dict):
        sys.exit(f"Error: paths in the project file must be a block of "
                 f"settings, e.g. \"content: sheets\" (got {paths!r})")
    unknown = sorted(str(k) for k in set(paths) - set(PATH_KEYS))
    if unknown:
        sys.exit(f"Error: unknown paths setting(s): {', '.join(unknown)} "
                 f"(expected {', '.join(PATH_KEYS)})")
    resolved = {k: (ROOT / str(v)).resolve() for k, v in paths.items()}
    for key, path in resolved.items():
        if not path.is_relative_to(ROOT):
            sys.exit(f"Error: paths.{key} is outside the repository: {path}")
    CONTENT   = resolved.get("content", CONTENT)
    NOTES     = resolved.get("notes", NOTES)
    BUILD_DIR = resolved.get("build", BUILD_DIR)


def ensure_dirs() -> None:
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    (BUILD_DIR / "images").mkdir(exist_ok=True)


def copy_assets() -> None:
    """Copy images into build directory so Typst can resolve them."""
    if IMAGES.exists():
        for src in IMAGES.iterdir():
            if src.is_file():
                shutil.copy2(src, BUILD_DIR / "images" / src.name)


# ── Front-matter construction ─────────────────────────────────────────────────

def issue_date(pub: dict[str, Any]) -> str:
    """The full date for the cover: publication.issue_date, or today's date
    (e.g. "29 November 2026") if it is missing or set to "auto"."""
    value = pub.get("issue_date", "auto")
    if value in (None, "", "auto"):
        value = datetime.date.today()
    if isinstance(value, (datetime.date, datetime.datetime)):
        # Also covers YAML dates written unquoted, e.g. 2026-11-29.
        return f"{value.day} {value:%B %Y}"
    return str(value)


def chapters_start(layout: dict[str, Any]) -> str:
    """layout.chapters_start: "right" starts every chapter on a right-hand
    page, "any" (the default) on the next page."""
    value = layout.get("chapters_start", "any")
    if value not in ("any", "right"):
        sys.exit(f'layout.chapters_start must be "any" or "right", not {value!r}')
    if value == "right" and not layout.get("two_sided", True):
        sys.exit("layout.chapters_start: right needs two_sided: true")
    return value


def layout_flag(layout: dict[str, Any], key: str) -> bool:
    """An optional true/false setting of the layout block (default false)."""
    value = layout.get(key, False)
    if not isinstance(value, bool):
        sys.exit(f"layout.{key} must be true or false, not {value!r}")
    return value


def page_fit(layout: dict[str, Any]) -> bool:
    """layout.check_page_fit: true stops the build when the text between two
    page breaks runs over its page (default false)."""
    return layout_flag(layout, "check_page_fit")


def build_front_matter(project: dict[str, Any]) -> dict[str, Any]:
    pub   = project.get("publication", {})
    typo  = project.get("typography",  {})
    layout = project.get("layout",     {})

    direction = pub.get("direction", "rtl")
    language  = pub.get("language",  "he")

    fm: dict[str, Any] = {
        # Standard pandoc metadata
        "title":    pub.get("title",    ""),
        "subtitle": pub.get("subtitle", ""),
        "author":   pub.get("author",   ""),
        "date":     pub.get("date",     ""),
        "issue-date": issue_date(pub),
        "draft":    bool(pub.get("draft", False)),
        "lang":     language,
        # Custom template variables
        "title-he":      pub.get("title_he") or "",
        "rtl":           direction == "rtl",
        "hebrew-font":   typo.get("hebrew_font", "Frank Ruehl CLM"),
        "latin-font":    typo.get("latin_font",  "TeX Gyre Pagella"),
        "code-font":     typo.get("code_font",   "DejaVu Sans Mono"),
        "body-size":     typo.get("body_size",   "12pt"),
        "prayer-size":   typo.get("prayer_size", "16pt"),
        "prayer-hebrew-size": typo.get("prayer_hebrew_size", "18pt"),
        "transliteration-size": typo.get("transliteration_size",
                                         typo.get("body_size", "12pt")),
        "translation-size": typo.get("translation_size",
                                     typo.get("body_size", "12pt")),
        "heading-scale": typo.get("heading_scale", 1.3),
        "heading-above-scale": typo.get("heading_above_scale", 1.1),
        "heading-below-scale": typo.get("heading_below_scale", 0.6),
        "paper":         layout.get("paper",          "us-letter"),
        "top-margin":    layout.get("top_margin",    "2.5cm"),
        "bottom-margin": layout.get("bottom_margin", "2.5cm"),
        "inner-margin":  layout.get("inner_margin",  "3cm"),
        "outer-margin":  layout.get("outer_margin",  "2cm"),
        "two-sided":     layout.get("two_sided",     True),
        "chapters-start": chapters_start(layout),
        "check-page-fit": page_fit(layout),
        "centre-headings": layout_flag(layout, "centre_headings"),
        "facing-titles": layout_flag(layout, "facing_titles"),
        "space-labels": layout_flag(layout, "space_labels"),
    }
    fm.update(notes_settings(project))
    return fm


NOTE_STYLES     = ("footnotes", "endnotes", "split")
NOTE_PLACEMENTS = ("chapter", "book")
NOTE_KEYS       = ("style", "endnotes_placement", "chapter_title", "title",
                   "see_note", "footnote_size", "endnote_size")
NOTE_SIZES      = {"footnote_size": "9pt", "endnote_size": "10pt"}   # defaults
_POINTS         = re.compile(r"(\d+(?:\.\d+)?)pt")


def notes_settings(project: dict[str, Any]) -> dict[str, str]:
    """The `notes:` block of project.yaml as front-matter variables, which
    typst_filter.py reads to lay out the notes."""
    notes = project.get("notes")
    if notes is None:
        notes = {}
    if not isinstance(notes, dict):
        sys.exit(f"Error: notes in the project file must be a block of "
                 f"settings, e.g. \"style: endnotes\" (got {notes!r})")
    unknown = sorted(str(k) for k in set(notes) - set(NOTE_KEYS))
    if unknown:
        sys.exit(f"Error: unknown notes setting(s): {', '.join(unknown)} "
                 f"(expected {', '.join(NOTE_KEYS)})")
    style = notes.get("style", "footnotes")
    placement = notes.get("endnotes_placement", "chapter")
    if style not in NOTE_STYLES:
        sys.exit(f"Error: notes.style must be one of {', '.join(NOTE_STYLES)} "
                 f"(got {style!r})")
    if placement not in NOTE_PLACEMENTS:
        sys.exit(f"Error: notes.endnotes_placement must be one of "
                 f"{', '.join(NOTE_PLACEMENTS)} (got {placement!r})")
    sizes = {key: str(notes.get(key, default))
             for key, default in NOTE_SIZES.items()}
    body_size = str((project.get("typography") or {}).get("body_size", "12pt"))
    body = _POINTS.fullmatch(body_size)
    for key, size in sizes.items():
        points = _POINTS.fullmatch(size)
        if not points or float(points[1]) <= 0:
            sys.exit(f"Error: notes.{key} must be a size in points, e.g. "
                     f"{NOTE_SIZES[key]} (got {size!r})")
        if body and float(points[1]) >= float(body[1]):
            sys.exit(f"Error: notes.{key} ({size}) must be smaller than "
                     f"typography.body_size ({body_size})")
    return {
        "footnote-size":   sizes["footnote_size"],
        "endnote-size":    sizes["endnote_size"],
        "notes-style":     style,
        "notes-placement": placement,
        "notes-title":     str(notes.get("title", "Notes")),
        "notes-chapter-title": str(notes.get("chapter_title", "Notes for {chapter}")),
        "notes-see":       str(notes.get("see_note", "See note")),
    }


# ── Notes ─────────────────────────────────────────────────────────────────────
# Content files mark a note with [^id]; the note text lives in notes/, one
# file per chapter, as ordinary Markdown note definitions ("[^id]: text").
# The build appends the definition of every note the text uses, so pandoc
# sees an ordinary footnote; typst_filter.py then sets it as a footnote, an
# endnote or both according to project.yaml.  A note's first paragraph is its
# short reference; the paragraphs after it, if any, are the detailed note.

_NOTE_DEF = re.compile(r"^\[\^([^\]\s]+)\]:")
_NOTE_REF = re.compile(r"\[\^([^\]\s]+)\](?!:)")
# Pandoc also reads a definition that is indented or inside a blockquote, so
# the search for definitions left in content files allows both.
_STRAY_NOTE_DEF = re.compile(r"^[ >]*\[\^[^\]\s]+\]:")
_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)


def load_notes() -> dict[str, str]:
    """Read every notes/**/*.md file into {id: definition text}.

    A definition starts with "[^id]:" at the start of a line; indented lines
    after it continue it (pandoc's syntax for a note of several paragraphs).
    HTML comments are ignored, so editors' remarks can sit next to a note.
    Exits on a duplicate id or on a line that belongs to no definition.
    """
    notes: dict[str, str] = {}
    where: dict[str, str] = {}
    errors = []
    for path in sorted(NOTES.rglob("*.md")) if NOTES.exists() else []:
        rel = path.relative_to(ROOT)
        current = None
        # utf-8-sig drops a BOM.  A comment is replaced by its line breaks so
        # that the line numbers in error messages stay right.
        source = _COMMENT.sub(lambda c: "\n" * c.group().count("\n"),
                              path.read_text(encoding="utf-8-sig"))
        for n, line in enumerate(source.split("\n"), 1):
            m = _NOTE_DEF.match(line)
            if m:
                current = m.group(1)
                if current in notes:
                    errors.append(f"{rel}:{n}: note [^{current}] is already "
                                  f"defined at {where[current]}")
                    current = None
                    continue
                notes[current] = line
                where[current] = f"{rel}:{n}"
            elif not line.strip():
                if current:
                    notes[current] += "\n"
            elif line.startswith(("    ", "\t")) and current:
                notes[current] += "\n" + line
            else:
                errors.append(f"{rel}:{n}: not part of a note definition "
                              f"(start a note with [^id]: and indent any "
                              f"continuation lines)")
                current = None
    if errors:
        sys.exit(f"Error in {_rel(NOTES)}/:\n  " + "\n  ".join(errors))
    return {k: v.rstrip() for k, v in notes.items()}


def find_note_definitions(text: str) -> list[int]:
    """Line numbers of note definitions ("[^id]: ...") outside code fences.
    Note text belongs in notes/, never in content files."""
    found, fence = [], None
    for n, line in enumerate(text.split("\n"), 1):
        m = _FENCE.match(line)
        if m:
            marker = m.group(1)
            if fence is None:
                fence = marker
            elif marker[0] == fence[0] and len(marker) >= len(fence):
                fence = None
        elif fence is None and _STRAY_NOTE_DEF.match(line):
            found.append(n)
    return found


def append_notes(text: str) -> str:
    """Append the definition of every note referenced in *text*, in order of
    first use.  Exits if a reference has no definition; warns about notes in
    notes/ that the text never uses."""
    notes = load_notes()
    used = list(dict.fromkeys(_NOTE_REF.findall(text)))
    missing = [i for i in used if i not in notes]
    if missing:
        sys.exit(f"Error: notes referenced but not defined in {_rel(NOTES)}/: "
                 + ", ".join(f"[^{i}]" for i in missing))
    unused = sorted(set(notes) - set(used))
    if unused:
        print(f"Warning: notes defined in {_rel(NOTES)}/ but never used: "
              + ", ".join(f"[^{i}]" for i in unused), file=sys.stderr)
    if not used:
        return text
    return text + "\n\n" + "\n\n".join(notes[i] for i in used) + "\n"


# ── Markdown assembly ─────────────────────────────────────────────────────────

_ATX_HEADING = re.compile(r"^(#{1,6})(?=\s|$)")
_FENCE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")


def demote_headings(text: str, levels: int = 1) -> str:
    """Push every ATX heading down *levels* levels (``#`` → ``##``, …).

    Used for files inside a content folder: each file keeps its own ``#``
    title, which becomes a sub-heading of the folder's chapter heading.
    Fenced code blocks are left untouched; headings never exceed level 6.
    """
    out = []
    fence = None
    for line in text.split("\n"):
        m = _FENCE.match(line)
        if m:
            marker = m.group(1)
            if fence is None:
                fence = marker
            elif marker[0] == fence[0] and len(marker) >= len(fence):
                fence = None
        elif fence is None:
            h = _ATX_HEADING.match(line)
            if h:
                new_level = min(len(h.group(1)) + levels, 6)
                line = "#" * new_level + line[len(h.group(1)):]
        out.append(line)
    return "\n".join(out)


# An include is a fenced code block with the class "include" (the syntax of
# pandoc's include-files Lua filter); each non-blank line in it is the path of
# a Markdown file, relative to the including file:
#
#   ```{.include}
#   haftarah-blessings/shabbat.md
#   ```
#
# `{.include shift-heading-level-by=1}` demotes the headings of the files it
# lists, as in pandoc's filter.  Includes are expanded here, before pandoc, so
# that everything else that reads the Markdown text (the notes, heading
# demotion, the link check) sees them.
_INCLUDE_OPEN = re.compile(
    r"^\s{0,3}(`{3,}|~{3,})\s*\{\s*\.include((?:\s+[\w-]+=\S+)*)\s*\}\s*$")
# A fence that looks like an include but is not one we understand: an error
# rather than a silent code block in the PDF.
_INCLUDE_LIKE = re.compile(r"^\s{0,3}(?:`{3,}|~{3,})\s*\{?[^`]*\binclude\b")


def _rel(path: Path) -> Path:
    """*path* relative to the repository root when it is inside it."""
    try:
        return path.relative_to(ROOT)
    except ValueError:
        return path


def expand_includes(text: str, md_path: Path, errors: list[str],
                    stack: tuple[Path, ...] = ()) -> str:
    """Replace every ```{.include} block in *text* (read from *md_path*) with
    the contents of the files it lists, recursively.  Records note
    definitions found in included files in *errors*; exits on a missing file,
    a file outside the repository, an include cycle or a malformed block."""
    stack = stack + (md_path.resolve(),)
    out: list[str] = []
    lines = text.split("\n")
    fence = None   # marker of an ordinary code block we are inside
    i = 0
    while i < len(lines):
        line = lines[i]
        inc = _INCLUDE_OPEN.match(line) if fence is None else None
        if fence is None and not inc and _INCLUDE_LIKE.match(line):
            sys.exit(f"Error: {_rel(md_path)}:{i + 1}: malformed include "
                     f"block; use ```{{.include}} (optionally with "
                     f"shift-heading-level-by=N)")
        if inc:
            start = i + 1
            marker = inc.group(1)
            attrs = dict(a.split("=", 1) for a in inc.group(2).split())
            unknown = set(attrs) - {"shift-heading-level-by"}
            if unknown:
                sys.exit(f"Error: {_rel(md_path)}:{start}: unknown include "
                         f"attribute {', '.join(sorted(unknown))}")
            try:
                shift = int(attrs.get("shift-heading-level-by", 0))
            except ValueError:
                sys.exit(f"Error: {_rel(md_path)}:{start}: "
                         f"shift-heading-level-by must be an integer")
            i += 1
            targets = []
            while i < len(lines):
                m = _FENCE.match(lines[i])
                if (m and m.group(1)[0] == marker[0]
                        and len(m.group(1)) >= len(marker)
                        and lines[i].strip() == m.group(1)):
                    break
                if lines[i].strip():
                    targets.append(lines[i].strip())
                i += 1
            else:
                sys.exit(f"Error: {_rel(md_path)}:{start}: unclosed "
                         f"{{.include}} block")
            for target in targets:
                path = (md_path.parent / target).resolve()
                where = f"{_rel(md_path)}:{start}: include {target}"
                if not path.is_relative_to(ROOT):
                    sys.exit(f"Error: {where}: outside the repository")
                if not path.is_file():
                    sys.exit(f"Error: {where}: file not found")
                if path in stack:
                    sys.exit(f"Error: {where}: file includes itself")
                body = read_content(path, errors, stack).rstrip("\n")
                if shift:
                    body = demote_headings(body, shift)
                # Blank lines keep the text from merging with its neighbours.
                if out and out[-1].strip():
                    out.append("")
                out.append(body)
                out.append("")
            i += 1
            continue
        m = _FENCE.match(line)
        if m:
            if fence is None:
                fence = m.group(1)
            elif m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence):
                fence = None
        out.append(line)
        i += 1
    return "\n".join(out)


def read_content(md_path: Path, errors: list[str],
                 stack: tuple[Path, ...] = ()) -> str:
    """Read a content file and expand its includes, recording any note
    definitions left in it or in a file it includes."""
    raw = md_path.read_text(encoding="utf-8")
    for n in find_note_definitions(raw):
        errors.append(f"{_rel(md_path)}:{n}")
    return expand_includes(raw, md_path, errors, stack)


def assemble_markdown(project: dict[str, Any]) -> Path:
    """Combine content files in project order into one markdown document."""
    fm = build_front_matter(project)
    entries = project.get("content", [])
    stray_notes: list[str] = []

    parts = [
        "---",
        yaml.dump(fm, allow_unicode=True, default_flow_style=False).rstrip(),
        "---",
    ]

    for entry in entries:
        if "folder" in entry:
            folder_path = CONTENT / entry["folder"]
            folder_title = entry.get("title") or entry["folder"].rstrip("/").replace("-", " ").title()
            heading = f"# {folder_title}"
            if entry.get("id"):
                heading += f" {{#{entry['id']}}}"
            # The filter starts every level-1 heading on a new page.
            parts.append("")
            parts.append(heading)
            prev_level = None
            for item in entry.get("files", []):
                # A file is either a bare name (its "#" becomes a level-2
                # heading) or {file: name, level: n} to nest it deeper, e.g.
                # level 3 for one variant of a prayer under a parent section.
                filename = item["file"] if isinstance(item, dict) else item
                level = item.get("level", 2) if isinstance(item, dict) else 2
                md_path = folder_path / filename
                if not md_path.exists():
                    print(f"Warning: {md_path} not found — skipping.", file=sys.stderr)
                    continue
                raw = read_content(md_path, stray_notes)
                processed = demote_headings(preprocess(raw, project), level - 1)
                # Separate consecutive variants (level 3+) with a rule.
                # Not before a page break, which would strand the rule.
                starts_page = processed.lstrip().startswith("::: pagebreak")
                if level >= 3 and prev_level is not None and prev_level >= 3 and not starts_page:
                    parts.append("")
                    parts.append("---")
                parts.append("")
                parts.append(processed)
                prev_level = level
            continue

        md_path = CONTENT / entry["file"]
        if not md_path.exists():
            print(f"Warning: {md_path} not found — skipping.", file=sys.stderr)
            continue

        raw = read_content(md_path, stray_notes)
        processed = preprocess(raw, project)
        parts.append("")
        parts.append(processed)

    if stray_notes:
        sys.exit(f"Error: note definitions belong in {_rel(NOTES)}/, not in "
                 "content files:\n  " + "\n  ".join(stray_notes))

    combined_path = BUILD_DIR / "combined.md"
    text = append_notes("\n".join(parts))
    check_internal_links(text)
    combined_path.write_text(text, encoding="utf-8")
    return combined_path


def check_internal_links(text: str) -> None:
    """Fail early if a ](#id) link points at a heading id that does not exist.

    A missing label would otherwise break the whole Typst compile.
    """
    import re
    ids = set(re.findall(r"\{#([A-Za-z0-9_:.-]+)\}", text))
    missing = sorted({t for t in re.findall(r"\]\(#([^)\s]+)\)", text) if t not in ids})
    if missing:
        print("Error: links to undefined ids: " + ", ".join(missing), file=sys.stderr)
        sys.exit(1)


# ── Pandoc step ───────────────────────────────────────────────────────────────

def run_pandoc(md_file: Path, out_typ: Path) -> None:
    template = TEMPLATES / "pandoc-template.typ"
    typst_filter = ROOT / "scripts" / "typst_filter.py"

    cmd = [
        "pandoc",
        str(md_file),
        "--from",          "markdown+smart+fenced_divs+bracketed_spans",
        "--to",            "typst",
        "--output",        str(out_typ),
        "--standalone",
        "--template",      str(template),
        "--filter",        str(typst_filter),
        "--resource-path", str(BUILD_DIR),
    ]

    _run(cmd, "Pandoc")


# ── Typst step ────────────────────────────────────────────────────────────────

def run_typst(typ_file: Path, pdf_file: Path) -> None:
    cmd = [
        "typst", "compile",
        str(typ_file),
        str(pdf_file),
    ]

    if FONTS.exists():
        cmd += ["--font-path", str(FONTS)]

    _run(cmd, "Typst", cwd=BUILD_DIR)


def check_page_fit(typ_file: Path) -> None:
    """Exit with an error if a page of a spread runs over or is on the wrong
    side of the book, naming its sheet.

    typst_filter.py marks the start and end of each intended page and the end
    of each of its footnotes; all the marks of one must be on the same page of
    the PDF."""
    cmd = ["typst", "query", str(typ_file), "<page-mark>", "--field", "value"]
    if FONTS.exists():
        cmd += ["--font-path", str(FONTS)]
    marks = json.loads(_run(cmd, "Typst", cwd=BUILD_DIR))
    if not marks:
        sys.exit("Error: layout.check_page_fit is on, but the document has no "
                 "page marks to check")

    pages: dict[int, list[dict[str, Any]]] = {}
    for mark in marks:
        pages.setdefault(mark["id"], []).append(mark)
    errors = []
    for group in pages.values():
        first = min(m["page"] for m in group)
        last = max(m["page"] for m in group)
        mark = group[0]
        parity = mark["parity"]
        if parity and first % 2 != (parity == "odd"):
            errors.append(f"{mark['sheet']}: the {mark['side']} page "
                          f"\"{mark['section']}\" is on page {first} of the PDF, "
                          f"the wrong side of the spread")
        if first == last:
            continue
        kind = ("transliteration page" if mark["side"] == "transliteration"
                else "page")
        what = ("text" if any(m["at"] == "end" and m["page"] > first
                              for m in group) else "footnotes")
        errors.append(f"{mark['sheet']}: the {what} of the {kind} "
                      f"\"{mark['section']}\" runs from page {first} to page "
                      f"{last} of the PDF")
    if errors:
        sys.exit("Error: each page of a spread must fit on one page, on its own side:\n  "
                 + "\n  ".join(errors))
    print(f"Page fit: OK ({len(pages)} pages)")


def open_with_cover(pdf_file: Path) -> None:
    """Ask PDF viewers to open the book as two-page spreads with the cover on
    its own (/PageLayout /TwoPageRight), so that facing pages face each other.

    Typst cannot set this, so append an incremental update to the PDF: a new
    copy of its catalog with the entry added."""
    data = pdf_file.read_bytes()
    # A PDF with a cross-reference stream has no "trailer" keyword: it must
    # reach the message below, not fail in rindex().
    start_of_trailer = data.rfind(b"trailer")
    root = (re.search(rb"/Root (\d+) 0 R", data[start_of_trailer:])
            if start_of_trailer >= 0 else None)
    number = int(root[1]) if root else -1
    catalog = re.search(rb"\n%d 0 obj\s*<<(.*?)\nendobj" % number, data, re.S)
    if not catalog or b"/PageLayout" in catalog[1]:
        sys.exit("Error: could not set the page layout of the PDF: its catalog "
                 "is not laid out as expected (has Typst changed?)")
    trailer = data[start_of_trailer:data.rindex(b"startxref")]
    old_xref = int(data[data.rindex(b"startxref"):].split()[1])
    start = len(data) + 1
    update = (b"\n%d 0 obj\n<<\n  /PageLayout /TwoPageRight" % number
              + catalog[1] + b"\nendobj\n")
    xref = len(data) + len(update)
    trailer = trailer.rstrip()
    end = trailer.rindex(b">>")
    update += (b"xref\n%d 1\n%010d 00000 n \n" % (number, start)
               + trailer[:end] + b"  /Prev %d\n>>" % old_xref
               + b"\nstartxref\n%d\n%%%%EOF\n" % xref)
    pdf_file.write_bytes(data + update)


# ── Low-level runner ──────────────────────────────────────────────────────────

def _run(cmd: list[str], label: str, cwd: Optional[Path] = None) -> str:
    """Run a command and return its standard output; exit if it fails."""
    print(f"[{label}] {' '.join(cmd)}")
    result = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd)
    if result.stderr:
        print(f"[{label}] {result.stderr.rstrip()}", file=sys.stderr)
    if result.returncode != 0:
        sys.exit(result.returncode)
    return result.stdout


# ── Entry point ───────────────────────────────────────────────────────────────

def main() -> None:
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", nargs="?", default=ROOT / "project.yaml",
                        type=Path, help="project file (default: project.yaml)")
    parser.add_argument("--draft", action="store_true",
                        help="mark this build as a draft, overriding "
                             "publication.draft in the project file")
    args = parser.parse_args()

    project_file = args.project
    project      = load_project(project_file)
    configure_paths(project)
    # The Makefile's record of the last successful build.  It no longer holds
    # once a build starts: a failed one may leave a PDF (e.g. when a page of a
    # bimah sheet runs over), which make must not take as up to date.
    (BUILD_DIR / ".build-state").unlink(missing_ok=True)
    if args.draft:
        project.setdefault("publication", {})["draft"] = True
    output_pdf   = ROOT / project.get("output", {}).get("filename", "Ya'amod.pdf")

    ensure_dirs()
    copy_assets()

    print("Assembling markdown...")
    combined_md = assemble_markdown(project)

    print("Converting to Typst via Pandoc...")
    typst_file = BUILD_DIR / "document.typ"
    run_pandoc(combined_md, typst_file)

    print("Compiling PDF via Typst...")
    run_typst(typst_file, output_pdf)
    if layout_flag(project.get("layout", {}), "open_with_cover"):
        open_with_cover(output_pdf)

    # After compiling, so that the PDF is there to look at if this fails.
    if page_fit(project.get("layout", {})):
        print("Checking that each page of a spread fits on one page...")
        check_page_fit(typst_file)

    print(f"\nDone → {output_pdf.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
