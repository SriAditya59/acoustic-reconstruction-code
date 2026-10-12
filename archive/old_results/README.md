# results/: the thesis contribution

Only this repo's own filter work lives here. Comparisons with predecessor work are in
`validation/`. Raw fields, filter state and chunks are gitignored. The `report.json`,
summary `.md` / `.json` and `PROVENANCE.json` files are tracked.

Every run directory has a `PROVENANCE.json`. Runs from before provenance existed (everything
except `bias_esn_training/n20_M0.15`) carry `"command": "UNKNOWN — pre-provenance run"`, the
stored configuration, an *equivalent* command reconstructed from `chunks/config.json` and
`report.json`, and the commit whose message first reported the numbers.
`scripts/reporting/backfill_provenance.py` wrote these.

| directory | what | driver | first reported |
|---|---|---|---|
| `stage1_baseline/t5` | Stage 1, same grid, t = 5 | `run_ekf.py --t-stop 5` | e3bb865 |
| `stage1_baseline/t20` | Stage 1, same grid, t = 20 (also the ablation's truth) | `run_ekf.py` | e3bb865 |
| `stage1_baseline/gridmismatch` | truth 201 nodes, filter 51 | `run_ekf.py` | e3bb865 |
| `stage1_long_t200` | t = 200 stability of the estimate | `run_ekf.py` | fea5cd1 |
| `sweep_mach/M0.*` | matched-Mach truth and filter, M = 0 … 0.3 | `run_ekf.py`, `compare_ekf_runs.py` | fea5cd1 |
| `sweep_mach/check_M0.3_samegrid` | M = 0.3 on the same grid | `run_ekf.py` | not in a commit message |
| `sweep_mics/n3, n5` | 3 and 5 mics | `run_ekf.py` | fea5cd1 |
| `ablation_Q/{A,B,C,C2,D,D2}` | assimilation interval vs Q on (a, b) | `run_ekf.py`, `ablation.md` | 7ed7b4c |
| `bias_stage2a_mismatch/{mat,mis}_M*` | Stage 2A: truth with mean flow, filter M = 0 (mis) or matched (mat) | `run_ekf.py` | fea5cd1 |
| `bias_esn_training/data` | shared per-duct training cache (npz) | `train_bias_esn.py` | |
| `bias_esn_training/n4, n12, n20` | ESNs from 4 / 12 / 20 training ducts, M = 0.1, 0.2, 0.3, baekf mics | `train_bias_esn.py` | 2ff98d4, cc8bd29 |
| `bias_esn_training/n4_units400` | 4 ducts, 400 units | `train_bias_esn.py` | not in a commit message |
| `bias_esn_training/n20_M0.15` | 20 ducts, M = 0.15, **thesis mics, truth nx 51**: for Victor's §6.3 case | `train_bias_esn.py` | this branch (provenance recorded) |
| `bias_stage2b_esn/n4, n20` | Stage 2B: bias off / on, ESN from n4 or n20 | `run_ekf.py --bias-esn` | 2ff98d4, cc8bd29 |

Path map from before the reorg (commit 58c0800): `ekf_stage1{,_t20,b}` →
`stage1_baseline/{t5,t20,gridmismatch}`, `long_t200` → `stage1_long_t200`, `ablation` →
`ablation_Q`, `bias_esn{,_n12,_n20,_n400}` → `bias_esn_training/{n4,n12,n20,n4_units400}`,
`stage2a` → `bias_stage2a_mismatch`, `stage2b{,_n20}` → `bias_stage2b_esn/{n4,n20}`,
`check_M0.3_samegrid` → `sweep_mach/`. Paths *inside* old `report.json` and ESN `.json` files
still name the old locations; they are records and were not rewritten. Resume keys in
`chunks/config.json` were (`scripts/reporting/migrate_configs.py`).
