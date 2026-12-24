#!/usr/bin/env python3
"""Flag ASCII hyphens used to join Hebrew words.

Hebrew joins words with the maqaf (־, U+05BE), not with "-".  This script
reports every "-" that sits between a Hebrew letter (or a niqqud/cantillation
mark) and a following Hebrew letter, and exits non-zero if it finds any.
U+2010 (hyphen) and U+2011 (non-breaking hyphen) are treated the same way.

Deliberately not flagged: spaced hyphens and en/em dashes (they may be
punctuation), and a Hebrew prefix joined to non-Hebrew text (ה-Torah).  Code
spans, URLs and YAML are not skipped, since Hebrew rarely appears in them.

Usage: python3 scripts/check_maqaf.py [--fix] [path ...]   (default: content/ notes/)
"""

import re
import sys
from pathlib import Path

MAQAF = "־"
# A Hebrew letter or point/accent, then "-", then a Hebrew letter.
PATTERN = re.compile(r"(?<=[֑-ׇא-ת])[-\u2010\u2011](?=[א-ת])")


def md_files(paths):
    for p in map(Path, paths):
        if p.is_dir():
            yield from sorted(p.rglob("*.md"))
        else:
            yield p


def main(argv):
    fix = "--fix" in argv
    paths = [a for a in argv if a != "--fix"] or ["content", "notes"]
    found = 0
    for path in md_files(paths):
        text = path.read_text(encoding="utf-8")
        for lineno, line in enumerate(text.splitlines(), 1):
            hits = len(PATTERN.findall(line))
            if hits:
                found += hits
                shown = PATTERN.sub(MAQAF, line) if fix else line
                print(f"{path}:{lineno}: {shown.strip()}")
        if fix and PATTERN.search(text):
            path.write_text(PATTERN.sub(MAQAF, text), encoding="utf-8")
    if found:
        verb = "Replaced" if fix else "Found"
        print(f"{verb} {found} ASCII hyphen(s) between Hebrew words; "
              f"use the maqaf {MAQAF} (U+05BE).", file=sys.stderr)
        return 0 if fix else 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
