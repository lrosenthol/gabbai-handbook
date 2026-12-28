#!/usr/bin/env python3
"""Export pages of the two publications as PNG images for the website.

The pages to export are listed in site/previews.yaml: `pages` of the handbook
and `sheets` of the bimah sheets.  The images are rendered from
build/document.typ and build/sheets/document.typ, so both must be built first
(`make previews` does it all).  They are written to build/previews/, which
site/hugo.toml mounts as assets/images/pages/ for Hugo to resize.

Usage: python3 scripts/page_previews.py [site/previews.yaml]
"""

import subprocess
import sys
from pathlib import Path

import yaml

ROOT      = Path(__file__).resolve().parent.parent
BUILD_DIR = ROOT / "build"
FONTS     = ROOT / "fonts"
OUT_DIR   = BUILD_DIR / "previews"

# Lists in previews.yaml → the Typst document their pages come from.
DOCUMENTS = {
    "pages":  BUILD_DIR / "document.typ",
    "sheets": BUILD_DIR / "sheets" / "document.typ",
}


def load_config(path: Path) -> tuple[int, dict[str, list[dict]]]:
    """Return the resolution and, for each list in DOCUMENTS, its pages."""
    with open(path, encoding="utf-8") as f:
        config = yaml.safe_load(f) or {}
    ppi = config.get("ppi", 150)
    pages = {key: config.get(key) or [] for key in DOCUMENTS}
    errors = []
    # A misspelled list name would otherwise be skipped without a word.
    for key in config:
        if key != "ppi" and key not in DOCUMENTS:
            errors.append(f"unknown key {key!r} (expected ppi, "
                          f"{', '.join(DOCUMENTS)})")
    names = set()
    for key, entries in pages.items():
        for i, entry in enumerate(entries, 1):
            where = f"{key}, entry {i}"
            if not isinstance(entry, dict) or set(entry) != {"name", "page"}:
                errors.append(f"{where}: expected name and page, got {entry!r}")
                continue
            if not isinstance(entry["page"], int) or entry["page"] < 1:
                errors.append(f"{where}: page must be a page number (1 or more)")
            if entry["name"] in names:
                errors.append(f"{where}: the name {entry['name']!r} is already used")
            names.add(entry["name"])
    if not isinstance(ppi, int) or ppi < 1:
        errors.append(f"ppi must be a positive whole number (got {ppi!r})")
    if errors:
        sys.exit(f"Error in {path.relative_to(ROOT)}:\n  " + "\n  ".join(errors))
    return ppi, pages


def export_page(document: Path, page: int, out: Path, ppi: int) -> None:
    # Run in the document's build folder as build.py does, so that images/ resolves.
    cmd = ["typst", "compile", str(document), str(out),
           "--format", "png", "--pages", str(page), "--ppi", str(ppi)]
    if FONTS.exists():
        cmd += ["--font-path", str(FONTS)]
    print(f"[Typst] {document.relative_to(ROOT)} page {page} → {out.relative_to(ROOT)}")
    result = subprocess.run(cmd, capture_output=True, text=True, cwd=document.parent)
    if result.stderr:
        print(f"[Typst] {result.stderr.rstrip()}", file=sys.stderr)
    if result.returncode != 0:
        sys.exit(result.returncode)
    if not out.exists():
        sys.exit(f"Error: {document.relative_to(ROOT)} has no page {page}")


def main() -> None:
    config = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "site" / "previews.yaml"
    ppi, pages = load_config(config.resolve())
    for key, document in DOCUMENTS.items():
        if pages[key] and not document.exists():
            sys.exit(f"Error: {document.relative_to(ROOT)} not found; build "
                     f"both publications first (make all)")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for old in OUT_DIR.glob("*.png"):
        old.unlink()
    for key, document in DOCUMENTS.items():
        for entry in pages[key]:
            export_page(document, entry["page"],
                        OUT_DIR / f"{entry['name']}.png", ppi)


if __name__ == "__main__":
    main()
