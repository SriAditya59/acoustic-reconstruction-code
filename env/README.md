# env/: environment and tools

One virtual environment runs everything (solver, EKF, ESN, figures, tests, and the
re-implementations of the earlier schemes). The scripts assume it is at `.venv_baekf/` in the
repository root:

```bash
python -m venv .venv_baekf
```

```bash
.venv_baekf/Scripts/python.exe -m pip install -r env/requirements.txt
```

- `requirements.txt` pins the direct dependencies of all four code folders (pip resolves the
  rest). `filterpy`, `scikit-learn`, `scikit-optimize`, `tabulate`, `requests`, `tqdm` and
  `reportlab` were installed to run Barrero's original code and are not imported by this code;
  they stay pinned so the environment can be rebuilt exactly.
- NumPy is pinned below 2 (1.26.4) because Barrero's original code needed it. That code is no
  longer run, so the pin could be lifted, but this repository has not been tested on NumPy 2 and
  its results are bit-reproducible on 1.26.4.
- `pyproject.toml` holds metadata only. Nothing is installed; imports resolve from the repository
  root (through the root `conftest.py` for pytest and `sys.path.insert(0, ROOT)` in every script).
- No xlsx library is needed: `export_figures.py` writes `generated_data.xlsx` with the standard
  library.

The root `conftest.py` puts the root on `sys.path` and keeps `references/`, `report/` and
`results/` out of test collection. It has to stay at the root, because pytest only reads conftest
files on the path from the root directory to a test file.

## tools/

| tool | purpose |
|---|---|
| `provenance.py` | `git_state`, `write_provenance`: writes `PROVENANCE.json` into every run folder |
| `harvest_results.py` | built `results/results.json` once from the result files of all earlier runs, copied verbatim and indexed. The original run folders no longer exist, so a full harvest is refused now; `--add-study NAME FOLDER` adds a new study folder the same way |
| `export_figures.py` | the 24 report figures (`results/figures/`, with PDF copies for the report) and the data workbook (`results/data/generated_data.xlsx`), recomputed from code and models, with the arrays cached in `results/data/fields/`. It stores their numbers in `results.json["deliverables"]` and refuses to change a stored number unless `--update` is given. The field figures are drawn only after the field runs reproduce the stored a, b, mse_ab, σ_a and σ_b. `--check` verifies that everything is current |
| `field_plots.py` | the common figure style: size, fonts, x–t field maps (reference \| comparison \| difference, pairs, log squared error) |
| `export_numbers.py` | writes every thesis number as a LaTeX macro, from `results.json` only, to `report/generated/numbers.tex`; `--check` |
| `build_forcing_registry.py` | writes `references/forcing/forcing_registry.json` and the registry section of `references/README.md` |

```bash
.venv_baekf/Scripts/python.exe -m pytest -q
```

```bash
.venv_baekf/Scripts/python.exe env/tools/export_figures.py --check
```
