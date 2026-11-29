#!/usr/bin/env python3
"""Main build script: Markdown → Pandoc → Typst → PDF."""

import datetime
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
BUILD_DIR  = ROOT / "build"
CONTENT    = ROOT / "content"
IMAGES     = ROOT / "images"
FONTS      = ROOT / "fonts"
TEMPLATES  = ROOT / "templates"


# ── Helpers ───────────────────────────────────────────────────────────────────

def load_project(path: Path) -> dict[str, Any]:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def ensure_dirs() -> None:
    BUILD_DIR.mkdir(exist_ok=True)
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
        "title-he":      pub.get("title_he", pub.get("title", "")),
        "rtl":           direction == "rtl",
        "hebrew-font":   typo.get("hebrew_font", "Frank Ruehl CLM"),
        "latin-font":    typo.get("latin_font",  "TeX Gyre Pagella"),
        "code-font":     typo.get("code_font",   "DejaVu Sans Mono"),
        "body-size":     typo.get("body_size",   "12pt"),
        "prayer-size":   typo.get("prayer_size", "16pt"),
        "prayer-hebrew-size": typo.get("prayer_hebrew_size", "18pt"),
        "heading-scale": typo.get("heading_scale", 1.3),
        "paper":         layout.get("paper",          "a4"),
        "top-margin":    layout.get("top_margin",    "2.5cm"),
        "bottom-margin": layout.get("bottom_margin", "2.5cm"),
        "right-margin":  layout.get("right_margin",  "3cm"),
        "left-margin":   layout.get("left_margin",   "2cm"),
        "two-sided":     layout.get("two_sided",     True),
    }
    return fm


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


def assemble_markdown(project: dict[str, Any]) -> Path:
    """Combine content files in project order into one markdown document."""
    fm = build_front_matter(project)
    entries = project.get("content", [])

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
            # Start the folder's section on a new page.
            parts.append("")
            parts.append("::: pagebreak\n:::")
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
                raw = md_path.read_text(encoding="utf-8")
                processed = demote_headings(preprocess(raw, project), level - 1)
                # Separate consecutive variants (level 3+) with a rule.
                if level >= 3 and prev_level is not None and prev_level >= 3:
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

        raw = md_path.read_text(encoding="utf-8")
        processed = preprocess(raw, project)
        parts.append("")
        parts.append(processed)

    combined_path = BUILD_DIR / "combined.md"
    text = "\n".join(parts)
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


# ── Low-level runner ──────────────────────────────────────────────────────────

def _run(cmd: list[str], label: str, cwd: Optional[Path] = None) -> None:
    print(f"[{label}] {' '.join(cmd)}")
    result = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd)
    if result.stderr:
        print(f"[{label}] {result.stderr.rstrip()}", file=sys.stderr)
    if result.returncode != 0:
        sys.exit(result.returncode)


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
    if args.draft:
        project.setdefault("publication", {})["draft"] = True
    output_pdf   = ROOT / project.get("output", {}).get("filename", "Gabbai's Handbook.pdf")

    ensure_dirs()
    copy_assets()

    print("Assembling markdown...")
    combined_md = assemble_markdown(project)

    print("Converting to Typst via Pandoc...")
    typst_file = BUILD_DIR / "document.typ"
    run_pandoc(combined_md, typst_file)

    print("Compiling PDF via Typst...")
    run_typst(typst_file, output_pdf)

    print(f"\nDone → {output_pdf.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
