#!/usr/bin/env python3
"""Fail if the given folders (default: content/ and notes/) spell out the divine name or use an ASCII/curly apostrophe after ה."""
import pathlib, re, sys
M = "[֑-ׇ]*"
pat = re.compile(f"י{M}ה{M}ו{M}ה|ה['’]")
bad = 0
dirs = sys.argv[1:] or ["content", "notes"]
for f in sorted(f for d in dirs for f in pathlib.Path(d).rglob("*.md")):
    for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
        if pat.search(line):
            print(f"  divine name: {f}:{n}: use ה׳ (U+05F3)"); bad += 1
print("  divine name: OK" if not bad else f"  divine name: {bad} problem(s)")
sys.exit(1 if bad else 0)
