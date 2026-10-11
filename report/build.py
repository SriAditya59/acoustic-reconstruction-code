"""Build Report.pdf: the Makefile's steps, for machines without make.

    python report/build.py          # check figures, regenerate numbers, compile
    python report/build.py --clean  # remove LaTeX build products

1. scripts/reporting/export_figures.py --check  (fails if a figure is missing or stale)
2. scripts/reporting/export_numbers.py          (report/generated/numbers.tex)
3. latexmk -pdf Report.tex                      (pdflatex + bibtex)
4. makeindex Report.nlo -s nomencl.ist -o Report.nls
5. latexmk -pdf -g Report.tex                   (recompile with the nomenclature)
Prints the page count at the end.
"""

import argparse
import re
import subprocess
import sys
from pathlib import Path

REPORT = Path(__file__).resolve().parent
ROOT = REPORT.parent


def run(cmd, cwd):
    print("+", " ".join(cmd), flush=True)
    r = subprocess.run(cmd, cwd=cwd)
    if r.returncode != 0:
        sys.exit("step failed (exit %d): %s" % (r.returncode, " ".join(cmd)))


def pages(pdf):
    """Page count from the PDF's page tree, without extra tools."""
    data = pdf.read_bytes()
    counts = [int(m) for m in re.findall(rb"/Type\s*/Pages\b[^>]*?/Count\s+(\d+)", data)]
    counts += [int(m) for m in re.findall(rb"/Count\s+(\d+)[^>]*?/Type\s*/Pages\b", data)]
    return max(counts) if counts else None


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--clean", action="store_true")
    args = ap.parse_args()
    if args.clean:
        run(["latexmk", "-c", "Report.tex"], REPORT)
        for f in ("Report.nlo", "Report.nls", "Report.ilg"):
            (REPORT / f).unlink(missing_ok=True)
        return
    py = sys.executable
    run([py, "scripts/reporting/export_figures.py", "--check"], ROOT)
    run([py, "scripts/reporting/export_numbers.py"], ROOT)
    tex = ["-pdf", "-interaction=nonstopmode", "-halt-on-error", "Report.tex"]
    run(["latexmk"] + tex, REPORT)
    run(["makeindex", "Report.nlo", "-s", "nomencl.ist", "-o", "Report.nls"], REPORT)
    run(["latexmk", "-g"] + tex, REPORT)
    n = pages(REPORT / "Report.pdf")
    print("report/Report.pdf: %s pages" % n)


if __name__ == "__main__":
    main()
