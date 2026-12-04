#!/usr/bin/env python3
"""Fail if content/ or notes/ spells out the divine name or uses an ASCII/curly apostrophe after ה."""
import pathlib, re, sys
M = "[֑-ׇ]*"
pat = re.compile(f"י{M}ה{M}ו{M}ה|ה['\u2019]")
bad = 0
for f in sorted(f for d in ("content", "notes") for f in pathlib.Path(d).rglob("*.md")):
    for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
        if pat.search(line):
            print(f"  divine name: {f}:{n}: use ה׳ (U+05F3)"); bad += 1
print("  divine name: OK" if not bad else f"  divine name: {bad} problem(s)")
sys.exit(1 if bad else 0)
