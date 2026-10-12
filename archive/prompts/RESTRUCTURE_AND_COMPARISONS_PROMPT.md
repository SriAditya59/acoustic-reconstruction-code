# TASK: restructure into four work areas, and build per-predecessor comparisons with the right forcing

Read `the project notes` first. The two earlier prompts (`REORG_AND_VALIDATION_PROMPT.md`,
`BAEKF_CONTRIBUTION_PROMPT.md`) are superseded **in layout only** — their findings stand and their
unfinished runs are carried forward here.

**19 days to the deadline (1 Nov 2026) and no thesis prose exists yet.** This is the last
restructure. Phases 0–4 are mandatory; Phase 5 onward is only if the schedule allows. If a phase
overruns its box, record what is missing as `NOT MEASURED` with the command that would produce it,
and move on.

---

## 0. THREE CORRECTIONS THAT OVERRIDE EARLIER INSTRUCTIONS

### 0.1 Forcing is per-predecessor, not global

`BAEKF_CONTRIBUTION_PROMPT.md` Phase 2C said to make `wave_forcing600_1.csv` the global default.
**That is wrong and is hereby revoked.** The rule is:

> Each comparison uses the forcing record of the predecessor it compares against, under that
> predecessor's own conditions. Our own contribution runs use one declared forcing, stated once.

**Do not assume Victor used one forcing everywhere.** Read `Master_Thesis_Barrero.pdf` and establish,
per section (§6.1 non-convective, §6.2 convective BaEKF, §6.3 EKF vs BaEKF), what forcing he used,
over what horizon, at what amplitude. Then establish whether `wave_forcing600_1.csv` is that record
for each section, or only for some. His notebooks (see 0.2) are the authority over the prose where
they disagree — record any disagreement.

Build `references/FORCING_REGISTRY.md` + `forcing_registry.json`: one row per forcing record, with
file, SHA-256, n samples, Δt, t-span, amplitude, He content, and **which published results it
belongs to**. Every run's report JSON names its registry key. No run may use an unregistered forcing.

Junting: his record was **never handed over**. Check whether `junting_original_SBPSAT.py` generates
it deterministically (fixed seed). If yes, that generator is "Junting's forcing" — register it as
such. If no, his comparison uses a synthetic signal matched in class (low-pass white noise,
He ∈ [0, 2.33], his amplitude) and **must be labelled `synthetic-equivalent`** everywhere, including
in the thesis. Do not quietly use ours and call it his.

### 0.2 Victor's complete code is now in the repo, and his notebooks kept their outputs

`Final Code_victor orginal/` is new. His own `READ ME.txt` files name the notebooks that produced
the thesis:

| folder | notebook he used | what it produced |
|---|---|---|
| `numsol/` | `get_exact_impedance copy 4.ipynb` | his numerical reference (truth) |
| `EKF/` | `acoustic_forcing_c_param copy.ipynb` | his EKF results |
| `BaEKF/` | `ab_acoustic_forcing_c_param_convective_test.ipynb` | his BaEKF results |
| `comparison/` | `plot_comparison.py` (28 kB) | his EKF-vs-BaEKF figures |
| `BaEKF/` | `plots.py` (43 kB), `plots.ipynb` | his figure code ("plots is good") |

**I verified both named notebooks still contain their cell outputs.** Measured:

- `EKF/acoustic_forcing_c_param copy.ipynb`: 16 cells, **12 embedded PNG outputs**, 4,939 chars of
  text output, including printed MSE values and a/b estimates such as a = 1.267801553548312,
  1.2464649804237677, 1.2440314617059163 and b = −0.43484394652090314, −0.4365010827285947,
  −0.49859235095882737, −0.4246624152060197.
- `BaEKF/ab_acoustic_forcing_c_param_convective_test.ipynb`: 13 cells, **5 embedded PNGs**,
  **244,979 chars of text output** — a full assimilation log with a/b per step.
- **His prior is (a₀, b₀) = (4, −2).** The log opens at `a = 4.0000`, `b = −2.0000`. This was
  previously recorded as unresolvable from the thesis. It is now established.
- `BaEKF/output/{a_b,a_b_1,a_b_2,a_b_3,only_a_b,only_a_b_test}/` are all **empty**. His stored field
  outputs are still gone, so the "40 `num_*.npz` absent" finding stands.

So revise the verdict precisely: **his stored field data is unrecoverable, but his scalar results,
his a/b trajectories and his figures are recoverable from the notebook outputs.**

### 0.3 Our prior does not match his

Every run in `results/` uses prior (a₀, b₀) = (1.0, 0.0). His is **(4, −2)**. Any run compared
against a published number of his must use **his** prior. This is a new required run and it is cheap.
Note c(x) = 4 − 2x stays positive on [0, 1], so the c ≤ 0 guard should not trip — verify, do not
assume.

---

## 1. PHASE 1 — Mine Victor's notebooks (2 h, no solver runs)

The highest-value work available. Output to `references/victor_extracted/`.

1. `extract_victor_notebooks.py` in `references/code/`. For each of the three named notebooks:
   - Dump every text output to `<notebook>/outputs.txt`, preserving cell order.
   - Extract every `image/png` output to `<notebook>/fig_<cell>_<n>.png`. These are his thesis
     figures at source resolution.
   - Dump every code cell to `<notebook>/cells/` so his settings are readable as plain `.py`.
2. Parse the BaEKF assimilation log into `victor_ab_trajectory.csv` — columns t (or step), a, b, and
   any other logged scalar. **This is his Fig. 6.36 as data, not pixels.** It makes a real
   trajectory-vs-trajectory comparison possible instead of eyeballing a plot.
3. From the code cells, extract his actual settings per notebook into
   `victor_settings_extracted.json`: Nx, L, T, Δt, mic set, M, a/b truth, prior, P₀, R, Q_x, Q_c,
   Q_b, γ, impedance coefficients, forcing file and how it is loaded, assimilation interval.
4. **Diff that against `validation/REFERENCE_VALUES.md`**, which was built from the thesis prose.
   Write `references/victor_extracted/PROSE_VS_CODE_DIFF.md`. Where code and prose disagree, the
   code is what produced the figures — say so, and flag every disagreement loudly. A prose/code
   mismatch in his covariances or forcing would invalidate comparisons already filed.
5. Record which forcing each notebook loads, and feed it into `FORCING_REGISTRY.md`.

**Report back the prose-vs-code diff before doing anything else.** If his real settings differ from
what `validation/05` assumed, those runs need redoing and I need to know tonight.

---

## 2. PHASE 2 — The new layout (2 h)

```
.
├── env/                      # environment only
│   ├── requirements-baekf.txt, requirements.txt, pyproject.toml
│   └── README.md             # how to create .venv_baekf, numpy<2 for Victor's code
│
├── common/                   # shared, area-agnostic
│   └── src/  core_tools.py, forcing_plotting.py, baekf_bridge.py
│
├── solver_new/               # OUR new SBP-SAT solver
│   ├── src/      acoustic_solver_variable_c_mach.py
│   ├── runs/     run_v3_verification.py, run_main_new_case.py
│   ├── results/              # ONLY our solver's own results
│   └── comparisons/
│       ├── vs_junting/{code/,results/}
│       └── vs_victor/{code/,results/}
│
├── ekf/                      # OUR plain EKF (the bias=None baseline)
│   ├── src/      ekf.py
│   ├── runs/     run_ekf.py, compare_ekf_runs.py
│   ├── results/              # ONLY our EKF results
│   └── comparisons/
│       ├── vs_victor_ekf/{code/,results/}
│       └── vs_mmm/{code/,results/}
│
├── baekf_sbp_sat/            # OUR bias-aware EKF on the SBP-SAT forecast model
│   ├── src/      bias_esn.py
│   ├── runs/     train_bias_esn.py, run_baekf.py
│   ├── results/              # ONLY our BaEKF results
│   └── comparisons/
│       └── vs_victor_baekf/{code/,results/}
│
├── references/               # read-only inputs + what we extract from them
│   ├── pdfs/     Master_Thesis_Barrero.pdf, ssrn-5847090.pdf, WHY_VICTOR_BAEKF_FAILS.pdf
│   ├── victor_original/      # was "Final Code_victor orginal" — READ-ONLY
│   ├── forcing/  wave_forcing600_1.csv  (+ any Junting record)
│   ├── code/     extract_victor_notebooks.py
│   ├── victor_extracted/
│   ├── FORCING_REGISTRY.md / .json
│   └── REFERENCE_VALUES.md / reference_values.json
│
├── report/                   # LaTeX; media/ and generated/ are generated only
├── tests/
└── archive/                  # everything superseded. Nothing is ever deleted.
```

Rules for the layout:
- **`<area>/results/` holds only that area's own output.** No predecessor comparison ever writes there.
- **Each comparison owns its code and its own `results/`.** `comparisons/<name>/code/` and
  `comparisons/<name>/results/`, side by side, so a folder is self-contained and portable.
- `references/victor_original/` is **read-only**, like `externals/`. Rename the folder (the space and
  the typo in "Final Code_victor orginal" will break shell commands), but change nothing inside.
  Keep `externals/victor_baekf/` for now and record in `references/README.md` whether it is a subset
  of the new drop; if identical, archive the duplicate.
- `junting_reference.py` and `victor_reference.py` are **comparison-only** code. They move into
  `solver_new/comparisons/vs_{junting,victor}/code/`, not into any `src/`.
- `mmm.py` → `ekf/comparisons/vs_mmm/code/`.
- `archive/` absorbs the old `validation/`, `scripts/`, `src/`, `results/` trees. Write
  `archive/LAYOUT_MIGRATION.md` mapping every old path to its new one, including the earlier
  pre-reorg map already in `results/README.md` so the chain stays traceable.

### Imports and the two traps
1. Add `env/pyproject.toml` (or a root `conftest.py` + `pythonpath`) so `from common.src.core_tools
   import …` style imports resolve from the repo root. Fix every import mechanically. **`pytest -q`
   must return to its current count (97) before you commit the move.** No commit with red tests.
2. `chunks/config.json` stores `truth_path` and `bias_esn` relative to the repo root. Moving results
   breaks resume again. Re-run `migrate_configs.py` (adapted), then **prove it**: take one migrated
   run, re-invoke its original command, confirm it resumes from the last chunk rather than
   re-running or raising. Record that in the commit message.

---

## 3. PHASE 3 — Solver comparisons, each with its own forcing (2 h)

### 3.1 `solver_new/comparisons/vs_junting/`
Junting's conditions, from his paper (`ssrn-5847090.pdf` is the high-resolution copy — try a text
layer first; OCR only if there is none):
- c = 1 constant, M = 0, γ = 1.4, L = 1, Nx = 51, Δx = 0.02, T = 200
- Outlet z₁ₚ = 3.464, z₂ₚ = 32.78, z₁ᵤ = 7.588, z₂ᵤ = −0.5931; inlet R_in = 0
- 10 mics at x = 0.02, 0.12, … 0.92 (**his set — neither of ours**; inlet and outlet excluded)
- Noise SNR 10 dB; forcing low-pass white noise He ∈ [0, 2.33] ↔ [0, 800] Hz at c_ref = 343 m/s
- **Forcing: his generator if deterministic, else `synthetic-equivalent`, labelled**

Also extract his **Table 2** field accuracies (p and u, with and without noise, for MMM / EKF /
PINN) into `reference_values.json`. The existing MMM row is already **not reproduced** — carry that
forward with its open cause, do not re-litigate it here.

### 3.2 `solver_new/comparisons/vs_victor/`
Victor's conditions **per section**, not one set:
- §6.1: Nx = 51, L = 1, T = 50, Δt = 1e-6, c = 1.2 − 0.4x, M = 0, his 10 mics ending 0.98
- §6.2: T = 25, Δt = 1e-5, truth M = 0.15, filter M = 0
- §6.3: T = 20, Δt = 1e-5, truth M = 0.15, both filters M = 0
- **Forcing: whatever Phase 1 establishes for that section.** If one record serves all three, say so
  with the evidence. If not, use each section's own.

Both comparisons keep the existing drivers — `compare_junting_reference.py`,
`compare_victor_reference.py`, `solver_collapse.py`, `victor_scheme_stability.py` — moved, not
rewritten. Re-run them in place and confirm the headline numbers survive the move: Junting collapse
1.35e-15 / 1.49e-15, order 3.06, reflection 1.29 % / 1.62 %, Victor operator max growth +0.19327 vs
ours −0.260. **Any change means the move broke something.** Stop and report.

Each comparison folder gets a `COMPARISON.md`: claim · our value · his value · source (section and
page, or extracted notebook) · forcing registry key · verdict.

---

## 4. PHASE 4 — Victor's code vs our BaEKF, the figure-level comparison (3 h)

`baekf_sbp_sat/comparisons/vs_victor_baekf/`. This is what the thesis rests on.

The thesis prints MSE_c for §6.3 (6.029e-4 EKF, 5.677e-4 BaEKF) but shows most results only as
figures. Phase 1 recovers his numbers and trajectories from the notebook outputs, so build the
comparison at three levels:

**Level 1 — scalar.** His extracted numbers vs ours, same table, same metric. Include MSE_c and
`mse_c_mics` on every row (grid-convention defence D7).

**Level 2 — trajectory.** `victor_ab_trajectory.csv` from Phase 1 against our a(t), b(t) on **one
set of axes**, both starting from **his prior (4, −2)**. This replaces eyeballing Fig. 6.36 and is
the single most persuasive figure available. Report the time each crosses truth, whether it
overshoots, and the final value.

**Level 3 — figure-for-figure.** For each extracted PNG of his, produce our equivalent panel with
the same quantity, axes and horizon, side by side in `results/figures/`. Reuse his
`plots.py` / `plot_comparison.py` **layout conventions** (read them; do not import from his
read-only tree) so the panels are visually comparable. Index them in `FIGURE_MAP.md`: his figure
number → his extracted PNG → our panel → what differs.

### The runs
Truth from **our new solver** (that is the point), his §6.3 conditions, his mics, his prior (4, −2),
his forcing as established in Phase 1:

| run | filter | Q on (a,b) | bias |
|---|---|---|---|
| V-EKF-ours-prior | ours | 0 | off |
| V-EKF-his-prior | ours | 0 | off |
| V-BaEKF-his-prior | ours | 0 | ESN |
| V-his-cov | ours | his full covariance set | off and on |

Plus **his own code on our solver's data**, if it runs: his pipeline is now complete, so the
head-to-head "his filter vs our filter, identical data" becomes possible for the first time. Use
`.venv_baekf` (numpy < 2). **Time box: 60 minutes.** If his notebooks will not execute in that
window, stop, record exactly what failed, and rely on the extracted outputs instead — they are
sufficient for all three levels above.

Every run: 6 noise seeds, since his claimed EKF/BaEKF gap (5.8 %) is smaller than our measured seed
spread (1.3×). A single-seed comparison cannot settle anything here.

### What must be written down
`CONCLUSION.md`, and it must survive a hostile reader:
- Whether our BaEKF still beats 5.677e-4 **on his forcing, his conditions, his prior**. Answer first,
  unsoftened, either way.
- Whether his extracted numbers match his thesis text. If his notebook says a = 1.2678 while the
  thesis claims a and b "converge rapidly and remain tightly aligned with their true values", that
  is a factual discrepancy in the published work. State it neutrally, with both sources, and draw no
  conclusion about the author.
- The b ≡ J ≡ 0 algebra finding, unchanged: his BaEKF update is the EKF term for term including Q_b
  and γ, so his 5.8 % gap cannot originate in the bias term.
- The defence table D1–D9 from `BAEKF_CONTRIBUTION_PROMPT.md` Phase 2B, now with D1 (forcing
  realisation) actually closed because the forcing is his.

---

## 5. OPTIONAL, only if the schedule allows

Carried forward from `BAEKF_CONTRIBUTION_PROMPT.md`, unchanged in intent, in this priority order:
1. **Trade-off curve** (`--q-state` sweep ×8, bias-off and BaEKF) → `baekf_sbp_sat/results/tradeoff_qstate/`
2. **BaEKF sensor study** at M = 0.2, 10/5/3 mics — one ESN per mic count, the ESN pins `n_in` and `mic_x`
3. **BaEKF to t = 200** — the ESN is trained at t = 20 and has never run past 100
4. Reframe `bias_stage2b_esn/n20` as the bias-aware Mach sweep (no runs, recompute MSE_c from stored a, b)
5. Off-design Mach, far-prior guard, the two missing `--q-param` ablation points

Do not start 5 before Phases 1–4 are committed and reported.

---

## 6. ACCEPTANCE

- [ ] `pytest -q` ≥ 97 passed after the move; no commit with red tests
- [ ] Nothing deleted. `archive/LAYOUT_MIGRATION.md` maps every old path to its new one
- [ ] One migrated run resumes from its last chunk without raising
- [ ] Each `<area>/results/` contains only that area's own output; no predecessor comparison in it
- [ ] Each `comparisons/<name>/` has `code/` and `results/`, self-contained
- [ ] `references/victor_original/` unmodified; `references/README.md` states whether
      `externals/victor_baekf/` duplicates it
- [ ] `FORCING_REGISTRY.md` complete; every report JSON names its registry key; no unregistered
      forcing anywhere; Junting's labelled `synthetic-equivalent` if that is what it is
- [ ] `PROSE_VS_CODE_DIFF.md` exists and every disagreement is listed
- [ ] `victor_ab_trajectory.csv` exists and the Level-2 overlay figure is built
- [ ] `FIGURE_MAP.md` maps every extracted figure of his to ours
- [ ] Every run directory has `PROVENANCE.json`, now also recording the forcing registry key and prior
- [ ] Solver headline numbers unchanged after the move (1.35e-15, 3.06, 1.29 %, 1.62 %, +0.19327, −0.260)
- [ ] `export_numbers.py` / `export_figures.py --check` pass; no literal number in any `.tex`

---

## 7. REPORT BACK — tables, not prose, in this order

1. **The prose-vs-code diff.** Any setting where his notebook disagrees with his thesis text. This
   first, even if nothing else is done.
2. **His extracted numbers** vs what `validation/REFERENCE_VALUES.md` recorded from the prose.
3. **Does our BaEKF still beat 5.677e-4** on his forcing, his conditions, his prior (4, −2)?
   One line, answer first.
4. The Level-2 trajectory comparison: crossing time, overshoot, final value, his vs ours.
5. Whether his own code ran on our data inside the 60-minute box, and if not, what failed.
6. The forcing registry: one row per record, and specifically whether Victor used one forcing across
   §6.1/§6.2/§6.3 or not.
7. Anything in `the project notes` "Verified findings" this pass **contradicted**. Flag loudly.
8. Everything `NOT MEASURED`, with the command that would measure it.
9. Solver headline numbers before and after the move, to prove the move was clean.

No emoji. No AI-style section banners. One comment per decision, not per line.
