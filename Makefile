# Makefile for the Governed by Design book series (Esploro Group Press)
# LaTeX is the source of truth.

PYTHON ?= python3

.PHONY: all governance architecture implementation markdown credits credits-check tools tools-check exercises exercises-check status status-md verify check clean help

# Default target
all:
	@./scripts/build-books.sh all

# Individual books
governance:
	@./scripts/build-books.sh governance

architecture:
	@./scripts/build-books.sh architecture

implementation:
	@./scripts/build-books.sh implementation

# Generate Markdown from LaTeX (for documentation)
markdown:
	@./scripts/build-books.sh markdown

# Regenerate latex/common/acknowledgements.tex and web/data/contributors.json
credits:
	@$(PYTHON) scripts/credits.py

# Fail if the generated credits are out of date (used by CI)
credits-check:
	@$(PYTHON) scripts/credits.py --check

# Validate tools.yml and the Tooling boxes; regenerate latex/common/tools-appendix-*.tex
tools:
	@$(PYTHON) scripts/tools.py

# Fail if tools.yml or a Tooling box is invalid, or an appendix is stale (used by CI)
tools-check:
	@$(PYTHON) scripts/tools.py --check

# Validate exercises/ (strictly) and regenerate the end-of-chapter Exercises
# sections, the Answers appendices (latex/<book>/exercises/) and web/data/exercises.json
exercises:
	@$(PYTHON) scripts/exercises.py --write

# Fail if an exercise file is invalid or a generated file is stale (used by CI)
exercises-check:
	@$(PYTHON) scripts/exercises.py --check --quiet

# Validate the verification ledger and print the status table
status:
	@$(PYTHON) scripts/verification.py

# Same, as a Markdown STATUS section
status-md:
	@$(PYTHON) scripts/verification.py --markdown

# Validate only
verify:
	@$(PYTHON) scripts/verification.py --quiet

# Everything CI checks except the PDF and web builds
check: verify credits-check tools-check exercises-check

# Clean build artifacts
clean:
	@./scripts/build-books.sh clean

# Help
help:
	@echo "Governed by Design - build system"
	@echo ""
	@echo "LaTeX is the source of truth. Edit files in latex/<book>/chapters/"
	@echo ""
	@echo "Usage: make [target]"
	@echo ""
	@echo "Books:"
	@echo "  all            Build all three books (default)"
	@echo "  governance     Build Governance & Risk"
	@echo "  architecture   Build Architecture & Strategy"
	@echo "  implementation Build Implementation & Operations"
	@echo "  markdown       Generate Markdown from LaTeX sources (needs pandoc)"
	@echo "  clean          Remove build artifacts"
	@echo ""
	@echo "Credits and verification:"
	@echo "  credits        Regenerate acknowledgements.tex and web/data/contributors.json"
	@echo "  credits-check  Fail if the generated credits are stale"
	@echo "  status         Validate verification/ and print the status table"
	@echo "  status-md      Same, as Markdown"
	@echo "  verify         Validate verification/ only"
	@echo "  tools          Validate tools.yml and regenerate the tools appendices"
	@echo "  tools-check    Fail if tools.yml, a Tooling box or an appendix is out of step"
	@echo "  exercises      Validate exercises/ and regenerate the chapter Exercises, Answers appendix and web JSON"
	@echo "  exercises-check Fail if an exercise is invalid or the generated exercises are stale"
	@echo "  check          verify + credits-check + tools-check + exercises-check"
	@echo ""
	@echo "Requirements:"
	@echo "  - latexmk + pdflatex (texlive), or docker (uses texlive/texlive)"
	@echo "  - python3 with pyyaml and jsonschema for credits and status,"
	@echo "    and markdown-it-py for exercises (pip install pyyaml jsonschema markdown-it-py)"
	@echo ""
	@echo "Output: build/governed-by-design-{governance-and-risk,architecture-and-strategy,implementation-and-operations}.pdf (not committed)"
