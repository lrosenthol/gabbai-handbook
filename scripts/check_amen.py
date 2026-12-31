#!/usr/bin/env python3
"""Flag a prayer ending "ve-nomar Amen" or "ve-imru Amen" with no response mark.

The book marks where the congregation answers: (קָהָל: אָמֵן) after the Hebrew
וְנֹאמַר אָמֵן or וְאִמְרוּ אָמֵן, and (Congregation: *Amen*) after the
transliteration.  This script reports either phrase with no mark straight after
it, and exits non-zero if it finds any.

The congregation does not answer Ve-tigaleh or Ve-ya'azor, so the closing words
of those two are excepted.  HTML comments are not checked.

Usage: python3 scripts/check_amen.py [path ...]   (default: content/ sheets/)
"""

import re
import sys
from pathlib import Path

# Nikkud and accents, but not the maqaf (U+05BE), which separates words.
POINTS = "[\u0591-\u05BD\u05BF-\u05C7]*"
GAP = "[\\s\u05BE]+"


def hebrew(words):
    """A pattern for unpointed Hebrew words that also matches them pointed."""
    return GAP.join("".join(c + POINTS for c in word) for word in words.split())


# Punctuation or closing emphasis may stand between the phrase and its mark.
PHRASES = [
    (re.compile(f"(?:{hebrew('ונאמר אמן')}|{hebrew('ואמרו אמן')})"),
     re.compile(f"[.:,]*\\s*\\({hebrew('קהל')}:\\s*{hebrew('אמן')}\\)")),
    (re.compile(r"\bve-(?:nomar|imru)\*?\s+\*?Amen\b", re.IGNORECASE),
     re.compile(r"[.:,*]*\s*\(Congregation:\s*\*Amen\*\)")),
]
# The words before the phrase in Ve-tigaleh and Ve-ya'azor.
UNANSWERED = re.compile(
    f"(?:{hebrew('ולרצון')}|{hebrew('החוסים בו')}"
    r"|u-li-ratzon|le-chol\s+ha-chosim\s+bo)\s+$")
COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)


def unmarked(text):
    """The line numbers of the phrases in text that lack their mark."""
    # Blank out comments, keeping their newlines so line numbers stay right.
    text = COMMENT.sub(lambda m: "\n" * m[0].count("\n"), text)
    return sorted(
        text.count("\n", 0, m.start()) + 1
        for phrase, mark in PHRASES
        for m in phrase.finditer(text)
        if not mark.match(text, m.end())
        and not UNANSWERED.search(text, max(0, m.start() - 60), m.start()))


def md_files(paths):
    for p in map(Path, paths):
        if p.is_dir():
            yield from sorted(p.rglob("*.md"))
        else:
            yield p


def main(argv):
    found = 0
    for path in md_files(argv or ["content", "sheets"]):
        text = path.read_text(encoding="utf-8")
        lines = text.split("\n")
        for lineno in unmarked(text):
            found += 1
            print(f"{path}:{lineno}: {lines[lineno - 1].strip()}")
    if found:
        print(f"Found {found} Amen response(s) with no mark; add (קָהָל: אָמֵן) "
              "or (Congregation: *Amen*) after the phrase.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
