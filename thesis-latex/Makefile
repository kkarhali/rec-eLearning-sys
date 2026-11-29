# نسخة LaTeX من الأطروحة — انظر README.md
# make            يولّد القيم من results/، ويفحص، ويجمّع build/main.pdf
# make check      يتحقق أن generated/ مطابق لـresults/ وأن المتن بلا أرقام يدوية (لا يكتب شيئاً)
ROOT := ..
PY   := python3
GEN  := $(ROOT)/scripts/thesis/latex

.PHONY: all values check lint pdf clean

all: values lint pdf

values:
	cd $(ROOT) && $(PY) scripts/thesis/latex/gen_values.py
	cd $(ROOT) && $(PY) scripts/thesis/latex/gen_registered.py
	cd $(ROOT) && $(PY) scripts/thesis/latex/gen_appendix_a.py

check:
	cd $(ROOT) && $(PY) scripts/thesis/latex/gen_values.py --check
	cd $(ROOT) && $(PY) scripts/thesis/latex/gen_registered.py --check
	cd $(ROOT) && $(PY) scripts/thesis/latex/gen_appendix_a.py --check
	cd $(ROOT) && $(PY) scripts/thesis/latex/lint_numbers.py

lint:
	cd $(ROOT) && $(PY) scripts/thesis/latex/lint_numbers.py

pdf:
	latexmk main.tex

clean:
	latexmk -C main.tex
	rm -rf build
