# Environment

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
  (`conftest.py` for pytest, `sys.path.insert(0, ROOT)` in every driver).

Run everything from the repo root, e.g. `.venv_baekf/Scripts/python.exe -m pytest tests -q`.
