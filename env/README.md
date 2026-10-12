# env/: environment and repo tools

One virtual environment runs everything, including Victor's code, which needs numpy < 2:

```bash
python -m venv .venv_baekf
```

```bash
.venv_baekf/Scripts/python.exe -m pip install -r env/requirements-baekf.txt
```

- `requirements-baekf.txt`: the full pin set of `.venv_baekf`, including Victor's dependencies
  (`filterpy`, `scikit-learn`, `scikit-optimize`).
- `requirements.txt`: the subset our own code needs (solver, EKF, ESN, figures, tests).
- `pyproject.toml`: metadata only. Nothing is installed; imports resolve from the repo root
  (the root `conftest.py` for pytest, `sys.path.insert(0, ROOT)` in every driver).

The root `conftest.py` is the one file besides `the project notes` at the root: pytest reads a
conftest only on the path from the rootdir to a test file, so one here would never load. It
puts the root on `sys.path` and keeps `references/` (Victor's drop holds a script named
`EKF_adaptive_test.py`), `archive/`, `report/` and `results_all/` out of collection.

## tools/

| tool | what |
|---|---|
| `provenance.py` | `git_state`, `write_provenance`: `PROVENANCE.json` for every output directory |
| `backfill_provenance.py` | honest `PROVENANCE.json` for directories made before provenance existed; `--check` |
| `tag_forcing.py` | names the forcing registry key in every result, verified bit for bit from the truth files; `--check` |
| `migrate_configs.py` | rewrites `truth_path` / `bias_esn` in every `chunks/config.json` after a layout move (moves 1–3) |
| `build_forcing_registry.py` | writes `references/forcing/forcing_registry.json` and the registry section of `references/README.md` |
| `extract_victor_notebooks.py` | extracts his notebooks into `references/victor_extracted/` |
| `export_numbers.py` | every thesis number as a LaTeX macro → `report/generated/numbers.tex`; `--check` |
| `export_figures.py` | every thesis figure → `report/media/`; `--check` |

Run everything from the repo root:

```bash
.venv_baekf/Scripts/python.exe -m pytest -q
```

```bash
.venv_baekf/Scripts/python.exe env/tools/backfill_provenance.py --check
```

```bash
.venv_baekf/Scripts/python.exe env/tools/tag_forcing.py --check
```
