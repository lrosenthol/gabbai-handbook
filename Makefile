.PHONY: all draft handbook sheets sheets-draft clean watch deps check lint previews site site-serve FORCE

PYTHON     := python3
BUILD_DIR  := build
PROJECT    := project.yaml
OUTPUT     := $(shell $(PYTHON) -c "import yaml; p=yaml.safe_load(open('$(PROJECT)')); print(p['output']['filename'])" 2>/dev/null || echo "Ya'amod.pdf")
# Make can't handle spaces in target names unless they're backslash-escaped.
space      := $(subst ,, )
OUTPUT_TGT := $(subst $(space),\ ,$(OUTPUT))

# Second publication: Ya'amod: Bimah Sheets (sheets.yaml, sources in
# sheets/, built in build/sheets/).
SHEETS_PROJECT := sheets.yaml
SHEETS_BUILD   := $(BUILD_DIR)/sheets
SHEETS_OUTPUT  := $(shell $(PYTHON) -c "import yaml; p=yaml.safe_load(open('$(SHEETS_PROJECT)')); print(p['output']['filename'])" 2>/dev/null || echo "Ya'amod - Bimah Sheets.pdf")
SHEETS_TGT     := $(subst $(space),\ ,$(SHEETS_OUTPUT))

# Source dependencies
MD_FILES   := $(shell find content notes -name '*.md')
# The sheets also include prayer texts from content/.
SHEETS_MD  := $(shell find sheets content -name '*.md')
TYP_FILES  := $(wildcard templates/*.typ)
IMAGES     := $(wildcard images/*)
FONTS      := $(wildcard fonts/*)

# ── Build options ────────────────────────────────────────────────────────────
# `make DRAFT=1` (or `make draft`) marks this build as a draft, whatever
# publication.draft says in project.yaml.
DRAFT      ?= 0
DRAFT_FLAG := $(if $(filter 1 yes true,$(DRAFT)),--draft)

# Settings that change the PDF without changing any source file: the draft
# flag and the build date (the cover's issue date when issue_date is "auto").
# Each successful build records them in a state file; if they differ from the
# last build, the PDF is rebuilt.  (The text is compared, not timestamps,
# which macOS make only resolves to the second.)
# build.py removes it when it starts, so that a failed build (which may leave
# a PDF) is not taken as up to date, however it was run.
TODAY      := $(shell date +%Y-%m-%d)
STATE      := $(BUILD_DIR)/.build-state
SHEETS_STATE := $(SHEETS_BUILD)/.build-state
STATE_TEXT := draft=$(if $(DRAFT_FLAG),1,0) date=$(TODAY)
ifneq ($(shell cat $(STATE) 2>/dev/null),$(STATE_TEXT))
$(OUTPUT_TGT): FORCE
endif
ifneq ($(shell cat $(SHEETS_STATE) 2>/dev/null),$(STATE_TEXT))
$(SHEETS_TGT): FORCE
endif

# ── Main target ──────────────────────────────────────────────────────────────

# Builds both publications.  `make handbook` or `make sheets` builds one.
all: lint $(OUTPUT_TGT) $(SHEETS_TGT)

handbook: lint $(OUTPUT_TGT)

sheets: lint $(SHEETS_TGT)

draft:
	$(MAKE) all DRAFT=1

sheets-draft:
	$(MAKE) sheets DRAFT=1

BUILD_SCRIPTS := scripts/build.py scripts/preprocess.py scripts/typst_filter.py

$(OUTPUT_TGT): $(PROJECT) $(MD_FILES) $(TYP_FILES) $(IMAGES) $(FONTS) $(BUILD_SCRIPTS)
	$(PYTHON) scripts/build.py $(DRAFT_FLAG) $(PROJECT)
	@echo "$(STATE_TEXT)" > $(STATE)

$(SHEETS_TGT): $(SHEETS_PROJECT) $(SHEETS_MD) $(TYP_FILES) $(IMAGES) $(FONTS) $(BUILD_SCRIPTS)
	$(PYTHON) scripts/build.py $(DRAFT_FLAG) $(SHEETS_PROJECT)
	@echo "$(STATE_TEXT)" > $(SHEETS_STATE)

FORCE:

# ── Website ──────────────────────────────────────────────────────────────────
# The book's website (site/, built with Hugo) shows images of pages of
# both publications, rendered from the current build; see site/previews.yaml.

HUGO       := hugo

# Images of the pages listed in site/previews.yaml → build/previews/
previews: all
	$(PYTHON) scripts/page_previews.py

# Build the website into build/site/
site: previews
	$(HUGO) --source site --minify

# Serve the website locally with live reload (http://localhost:1313/)
site-serve: previews
	$(HUGO) server --source site

# ── Utility targets ───────────────────────────────────────────────────────────

clean:
	rm -rf $(BUILD_DIR)
	rm -f "$(OUTPUT)" "$(SHEETS_OUTPUT)"

# Check that required tools are installed
check:
	@echo "Checking dependencies..."
	@command -v pandoc  >/dev/null 2>&1 && echo "  pandoc:  OK ($(shell pandoc --version | head -1))" || echo "  pandoc:  MISSING — install from https://pandoc.org/"
	@command -v typst   >/dev/null 2>&1 && echo "  typst:   OK ($(shell typst --version))"            || echo "  typst:   MISSING — install from https://typst.app/"
	@command -v $(HUGO) >/dev/null 2>&1 && echo "  hugo:    OK ($(shell $(HUGO) version 2>/dev/null | cut -d' ' -f2))" || echo "  hugo:    MISSING (website only) — install from https://gohugo.io/"
	@$(PYTHON) -c "import yaml" 2>/dev/null && echo "  pyyaml:  OK" || echo "  pyyaml:  MISSING — pip install pyyaml"
	@$(PYTHON) -c "import sys; print(f'  python:  OK ({sys.version.split()[0]})')"

# Content checks: maqaf, divine name, style-sheet spellings and Amen marks (run before `make all`)
LINT_DIRS := content notes sheets
lint:
	$(PYTHON) scripts/check_maqaf.py $(LINT_DIRS)
	$(PYTHON) scripts/check_divine_name.py $(LINT_DIRS)
	$(PYTHON) scripts/check_style.py
	$(PYTHON) scripts/check_amen.py content sheets

# Install Python dependencies
deps:
	$(PYTHON) -m pip install -r requirements.txt

# Watch for changes and rebuild (requires fswatch on macOS or inotifywait on Linux)
watch:
	@echo "Watching for changes (Ctrl-C to stop)..."
	@$(MAKE) all
	@if command -v fswatch >/dev/null 2>&1; then \
		fswatch -o content/ notes/ sheets/ templates/ images/ fonts/ $(PROJECT) $(SHEETS_PROJECT) scripts/ | xargs -n1 -I{} $(MAKE) all; \
	elif command -v inotifywait >/dev/null 2>&1; then \
		while inotifywait -qre modify content/ notes/ sheets/ templates/ images/ fonts/ $(PROJECT) $(SHEETS_PROJECT) scripts/; do $(MAKE) all; done; \
	else \
		echo "Install fswatch (macOS: brew install fswatch) or inotify-tools (Linux) for watch support."; \
	fi
