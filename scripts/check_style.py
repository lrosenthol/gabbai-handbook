#!/usr/bin/env python3
"""Flag spellings the style sheet rules out (see "Style sheet" in CLAUDE.md).

Only clear-cut spellings are checked; choices that need judgement, such as when
a term is italic, are not.  Link targets, heading ids, URLs and code spans are
skipped.  A line that must keep such a spelling (a quoted title, a person's
name) can carry the comment <!-- style-ok -->.

In notes/ folders it also flags a quotation in a note's short reference (its
first paragraph, the footnote), which gives only the sources.  A quoted section
or article title, after a comma and starting with a capital, is allowed.

Usage: python3 scripts/check_style.py [path ...]
       (default: content/ notes/ sheets/ project.yaml sheets.yaml README.md
       site/data/)
"""

import re
import sys
from pathlib import Path

DEFAULT_PATHS = ["content", "notes", "sheets", "project.yaml", "sheets.yaml",
                 "README.md", "site/data"]
ALLOW = "<!-- style-ok -->"

# Hebrew for the abbreviation rules: vowel points and accents (not the maqaf),
# a pointed letter, and the marks typed in place of the gershayim.
POINTS = r"[\u0591-\u05bd\u05bf-\u05c7]*"
LETTER = rf"(?:[א-ת]{POINTS})"
FAKE_GERSHAYIM = r"(?:[\"“”]|''|’’|׳׳)"

# (spelling to avoid, preferred spelling).  Keep in step with CLAUDE.md.
RULES = [
    (r"(?i:gabbi['’]?im|gabba['’]im|gabbaei)", "gabbaim"),
    (r"(?i:mi[ -]?sh[ea]?b(?:e|ei|ai)r[ae](?:ch|kh))(?<!Mi Shebeirach)(?i:s)?",
     "Mi Shebeirach"),
    (r"(?i:b['’]makom)", "bimkom"),
    (r"(?i:hagbahah?t?)(?<!hagbah)(?<!Hagbah)", "hagbah"),
    (r"(?:Cohen|Cohanim)", "Kohen, Kohanim"),
    (r"(?i:yaamod)", "ya'amod"),
    (r"(?i:taut me['’]akev(?:et)?|ta['’]ut me['’]akev)", "ta'ut me'akevet"),
    (r"Rama", "Rema"),
    (r"Yoreh Deah", "Yoreh De'ah"),
    (r"(?:Orakh (?:Chayyim|Chayim|Chaim|Hayyim|Hayim)|(?:Orach|Orah) (?:Chayim|Chaim|Hayim|Hayyim))",
     "Orach Chayyim"),
    (r"(?:Arukh|Shulhan)", "Aruch, Shulchan"),
    (r"(?i:chol ha-moed|chol hamoed)(?<!Chol HaMoed)", "Chol HaMoed"),
    (r"Ha-[Cc]hodesh", "HaChodesh"),
    (r"(?i:chazan|hazzan|hazan)", "chazzan"),
    (r"(?i:minchah)", "Mincha"),
    (r"kaddish", "Kaddish"),
    (r"torah", "Torah"),
    (r"(?<!Yehudah )Ashkenazi", "Ashkenazic (people: Ashkenazim)"),
    (r"Sephardi", "Sephardic (people: Sephardim)"),
    (r"(?i:bridegrooms?)", "groom"),
    (r"(?:hacharon|hamaftir)", "ha-acharon, ha-maftir"),
    (r"(?i:(?:honor(?:s|ed|ing|able)?|colou?red|color(?:s|ing)?|favor(?:s|ed|ing|able|ite)?"
     r"|neighbor(?:s|ing|hood)?))(?<!oured)", "British spelling: honour, colour, favour, neighbour"),
    (r"(?<!-)(?i:center(?:s|ed|ing)?)", "centre"),
    # Hebrew abbreviations: gershayim, and one form for Yom Kippur.
    (rf"{LETTER}+{FAKE_GERSHAYIM}{LETTER}+", "gershayim ״ (U+05F4) in Hebrew abbreviations"),
    (rf"{LETTER}*י{POINTS}ו{POINTS}ה{POINTS}"
     rf"(?:(?:{FAKE_GERSHAYIM}|״)כ|כ{POINTS}(?:{FAKE_GERSHAYIM}|״)פ)", "יו״כ"),
    (r"\d+:\d+-\d+", "an en dash (–) in number ranges"),
    (r"(?:pp\.|(?i:simanim|siman|chapters?|se['’]ifim)) ?\d+-\d+", "an en dash (–) in number ranges"),
]
# The lookarounds keep file names and ids (torah-reading.md, kaddishim/) out.
COMPILED = [(re.compile(rf"(?<![\w/.#]){bad}(?![\w/]|-\w+\.)"), good) for bad, good in RULES]

SKIP = re.compile(
    r"\{#[^}]*\}"          # heading ids
    r"|\]\([^)]*\)"        # link targets
    r"|https?://[^\s)>]+"  # URLs
    r"|`[^`]*`"            # code spans
)
YAML_KEY = re.compile(r"^\s*(?:#\s*)?(?:- )?\{?(?:file|folder|id|name):.*")


def files(paths):
    for p in map(Path, paths):
        if p.is_dir():
            yield from sorted(f for f in p.rglob("*") if f.suffix in (".md", ".yaml"))
        else:
            yield p


def problems(line, is_yaml=False):
    """Yield (found, preferred) for each spelling in `line` to change."""
    if ALLOW in line or (is_yaml and YAML_KEY.match(line)):
        return
    text = SKIP.sub(" ", line)
    for pattern, good in COMPILED:
        for m in pattern.finditer(text):
            yield m[0], good


NOTE_DEF = re.compile(r"^\[\^[^\]\s]+\]:")
# A section or article title: ', "The Reading of the Torah"'.
QUOTED_TITLE = re.compile(r',\s+["“][A-Z][^"“”]*["”]')


def quotes_in_references(lines):
    """Yield the number of each line of a short reference (a note's first
    paragraph) that holds a quotation."""
    in_reference = False
    for n, line in enumerate(lines, 1):
        if NOTE_DEF.match(line):
            in_reference = True
        elif not line.strip() or line.lstrip().startswith("<!--"):
            in_reference = False
        if (in_reference and ALLOW not in line
                and re.search(r'["“”]', QUOTED_TITLE.sub("", line))):
            yield n


def main(argv):
    found = 0
    for path in files(argv or DEFAULT_PATHS):
        fenced = False
        lines = path.read_text(encoding="utf-8").splitlines()
        if path.suffix == ".md" and "notes" in path.parts:
            for n in quotes_in_references(lines):
                print(f"  style: {path}:{n}: quotation in a note's short "
                      f"reference; move it to the detailed note")
                found += 1
        for n, line in enumerate(lines, 1):
            if path.suffix == ".md" and line.lstrip().startswith("```"):
                fenced = not fenced
                continue
            if fenced:
                continue
            for bad, good in problems(line, path.suffix == ".yaml"):
                print(f"  style: {path}:{n}: “{bad}” → {good}")
                found += 1
    print("  style: OK" if not found else f"  style: {found} problem(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
