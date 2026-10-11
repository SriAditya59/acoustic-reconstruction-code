# make           -> figures checked, numbers regenerated, Report.pdf built
# make clean     -> LaTeX build products removed (sources and media untouched)
# build.py does the same steps where make is not installed.

PYTHON ?= python
ROOT   := ..

.PHONY: all figures numbers pdf clean

all: pdf

figures:
	cd $(ROOT) && $(PYTHON) scripts/reporting/export_figures.py --check

numbers:
	cd $(ROOT) && $(PYTHON) scripts/reporting/export_numbers.py

pdf: figures numbers
	latexmk -pdf -interaction=nonstopmode -halt-on-error Report.tex
	makeindex Report.nlo -s nomencl.ist -o Report.nls
	latexmk -pdf -g -interaction=nonstopmode -halt-on-error Report.tex

clean:
	latexmk -c Report.tex
	rm -f Report.nlo Report.nls Report.ilg
