# env/: environment and repo tools

One virtual environment, `.venv_baekf/` at the repo root, runs everything (solver, EKF, ESN,
figures, tests, the reference re-implementations of Junting's and Victor's schemes):

```bash
python -m venv .venv_baekf
```

```bash
.venv_baekf/Scripts/python.exe -m pip install -r env/requirements.txt
```

- `requirements.txt`: the full pin set of `.venv_baekf` (direct dependencies; pip resolves the
  rest). It covers all four code folders. `filterpy`, `scikit-learn`, `scikit-optimize`,
  `tabulate`, `requests`, `tqdm`, `reportlab` were installed for Victor's original code and are
  not imported by ours; they stay pinned so the environment is reproduced as it is.
- **numpy is pinned below 2 (1.26.4)** only because Victor's code needed it. His code is closed,
  so the pin is removable in principle; it is kept because nothing has tested this repo on
  numpy 2 and its results are bit-reproducible on 1.26.4.
- `pyproject.toml`: metadata only. Nothing is installed; imports resolve from the repo root
  (the root `conftest.py` for pytest, `sys.path.insert(0, ROOT)` in every driver).
- No xlsx writer is installed: `export_figures.py` writes `generated_data.xlsx` with the
  standard library.

The root `conftest.py` puts the root on `sys.path` and keeps `references/` (Victor's drop holds
a script named `EKF_adaptive_test.py`), `report/` and `results/` out of collection. It must stay
at the root: pytest reads a conftest only on the path from the rootdir to a test file.

## tools/

| tool | what |
|---|---|
| `provenance.py` | `git_state`, `write_provenance`: `PROVENANCE.json` for every run folder |
| `harvest_results.py` | built `results/results.json` once (2026-10-12) from every result JSON of the old per-run tree, verbatim, with an index; refuses a full harvest now that the tree is gone; `--add-study NAME FOLDER` files a new study run folder the same way |
| `export_figures.py` | the 19 thesis figures (`results/figures/`, PDF copies in `report/thesis/media/`) and X1 (`results/data/generated_data.xlsx`), recomputed from code and models, arrays cached in `results/data/fields/`; stores their numbers in `results.json["deliverables"]`, refuses to change a stored number without `--update`, and draws the field runs only after they reproduce the stored a, b, mse_ab, σ_a, σ_b; `--check` |
| `field_plots.py` | the one figure style: size, fonts, x–t field maps (reference \| comparison \| difference, pairs, log squared error) |
| `export_numbers.py` | every thesis number as a LaTeX macro, from `results.json` alone → `report/generated/numbers.tex`; `--check` |
| `build_forcing_registry.py` | writes `references/forcing/forcing_registry.json` and the registry section of `references/README.md` |

```bash
.venv_baekf/Scripts/python.exe -m pytest -q
```

```bash
.venv_baekf/Scripts/python.exe env/tools/export_figures.py --check
```

```bash
.venv_baekf/Scripts/python.exe env/tools/export_numbers.py --check
```
