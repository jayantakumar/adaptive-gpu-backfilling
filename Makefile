# SPDX-License-Identifier: MIT
PYTHON ?= python3
# Pin pdfTeX timestamps to the revision date (26 December 2026, 00:00 IST).
export SOURCE_DATE_EPOCH = 1798223400
export FORCE_SOURCE_DATE = 1
export TZ = UTC
EDITIONS = paper.pdf paper.md paper.html
CHARTS = frontier timing validation
TEXFLAGS = -no-shell-escape -halt-on-error -interaction=nonstopmode -output-directory=build
KATEX = build/reader/node_modules/katex/package.json

.PHONY: check check-editions paper pdf editions figures simulations

build:
	mkdir -p build

check: | build
	$(PYTHON) -B checks/openings.py
	$(PYTHON) -B -m unittest discover -s trace-validation/replay -v
	$(PYTHON) -B trace-validation/design/planning.py
	$(PYTHON) -B checks/check.py
	$(PYTHON) -B checks/revision_checks.py -v
	$(PYTHON) -B checks/verify_v3.py
	cmp trace_rows.tex build/trace_rows.tex
	$(PYTHON) -B checks/test_reader.py

simulations: | build
	@set -e; for run in experiment validation comparison guard sweep separate ordered_full; do \
		$(PYTHON) -B checks/$$run.py; \
	done

figures:
	$(PYTHON) -B checks/figures_twocolumn.py

pdf: | build
	pdflatex $(TEXFLAGS) paper.tex > build/pass1.txt
	pdflatex $(TEXFLAGS) paper.tex > build/pass2.txt
	pdflatex $(TEXFLAGS) paper.tex > build/pass3.txt
	! grep -E 'undefined references|undefined citations|Rerun to get|Overfull' build/pass3.txt

$(KATEX): | build
	npm install --prefix build/reader --ignore-scripts --no-audit --no-fund katex@0.16.22

editions: pdf $(KATEX)
	mkdir -p build/figures
	@set -e; for chart in $(CHARTS); do \
		pdftoppm -png -singlefile -scale-to 1600 "figures-twocolumn/$$chart.pdf" "build/figures/$$chart"; \
	done
	$(PYTHON) -B tools/render.py

paper: editions
	cp $(addprefix build/,$(EDITIONS)) .
	mkdir -p figures
	cp build/figures/*.png figures/

check-editions: editions
	@for name in $(EDITIONS) $(addprefix figures/,$(addsuffix .png,$(CHARTS))); do \
		cmp "$$name" "build/$$name" || { echo "Stale $$name. Run make paper with the release toolchain."; exit 1; }; \
	done
	@echo "All editions and figures match the fresh build."
