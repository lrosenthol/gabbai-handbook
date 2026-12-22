#!/usr/bin/env python3
"""Export pages of the book as PNG images for the website.

The pages to export are listed in site/previews.yaml.  The images are
rendered from build/document.typ, so the book must be built first
(`make previews` does both).  They are written to build/previews/, which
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
DOCUMENT  = BUILD_DIR / "document.typ"
OUT_DIR   = BUILD_DIR / "previews"


def load_config(path: Path) -> tuple[int, list[dict]]:
    with open(path, encoding="utf-8") as f:
        config = yaml.safe_load(f) or {}
    ppi = config.get("ppi", 150)
    pages = config.get("pages") or []
    errors = []
    for i, entry in enumerate(pages, 1):
        if not isinstance(entry, dict) or set(entry) != {"name", "page"}:
            errors.append(f"entry {i}: expected name and page, got {entry!r}")
        elif not isinstance(entry["page"], int) or entry["page"] < 1:
            errors.append(f"entry {i}: page must be a page number (1 or more)")
    if not isinstance(ppi, int) or ppi < 1:
        errors.append(f"ppi must be a positive whole number (got {ppi!r})")
    if errors:
        sys.exit(f"Error in {path.relative_to(ROOT)}:\n  " + "\n  ".join(errors))
    return ppi, pages


def export_page(page: int, out: Path, ppi: int) -> None:
    # Run in build/ as build.py does, so that images/ resolves.
    cmd = ["typst", "compile", str(DOCUMENT), str(out),
           "--format", "png", "--pages", str(page), "--ppi", str(ppi)]
    if FONTS.exists():
        cmd += ["--font-path", str(FONTS)]
    print(f"[Typst] page {page} → {out.relative_to(ROOT)}")
    result = subprocess.run(cmd, capture_output=True, text=True, cwd=BUILD_DIR)
    if result.stderr:
        print(f"[Typst] {result.stderr.rstrip()}", file=sys.stderr)
    if result.returncode != 0:
        sys.exit(result.returncode)
    if not out.exists():
        sys.exit(f"Error: the book has no page {page}")


def main() -> None:
    config = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "site" / "previews.yaml"
    ppi, pages = load_config(config.resolve())
    if not DOCUMENT.exists():
        sys.exit(f"Error: {DOCUMENT.relative_to(ROOT)} not found; build the "
                 f"book first (make all)")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for old in OUT_DIR.glob("*.png"):
        old.unlink()
    for entry in pages:
        export_page(entry["page"], OUT_DIR / f"{entry['name']}.png", ppi)


if __name__ == "__main__":
    main()
