# references/: read-only inputs, and what is extracted from them

| path | what | in git |
|---|---|---|
| `pdfs/Master_Thesis_Barrero.pdf` | Victor's thesis, md5 `1a781d91…`, sha256 `ada53e07…` | no (third party) |
| `pdfs/ssrn-5847090.pdf` | Yao et al. preprint, md5 `3cc98396…`, sha256 `97da5f88…` | no (third party) |
| `pdfs/WHY_VICTOR_BAEKF_FAILS.pdf` | our diagnostic write-up | yes |
| `victor_original/` | Victor's complete code drop, as received ("Final Code_victor orginal", renamed: the space and typo break shell commands). **Read-only.** SHA-256 of all 58 files: `victor_original.sha256` | no (third party) |
| `forcing/wave_forcing600_1.csv` | Victor's forcing record, sha256 `b42a7f…` | yes |
| `code/extract_victor_notebooks.py` | extracts his notebooks into `victor_extracted/` | yes |
| `victor_extracted/` | his code cells, text outputs, 81 figures, `victor_ab_trajectory.csv`, `victor_settings_extracted.json`, `PROSE_VS_CODE_DIFF.md` | yes |
| `REFERENCE_VALUES.md`, `reference_values.json` | every published predecessor number with its citation (moved from `validation/`) | yes |
| `FORCING_REGISTRY.md`, `forcing_registry.json` | every forcing record, and which results it belongs to | yes |

`victor_original/` is unchanged since it arrived: its SHA-256 list, taken before the first
extraction on 2026-10-12, matched again after the rename.

**`externals/victor_baekf/` duplicated part of this drop.** All 13 of its files are
byte-identical to the same paths under `victor_original/BaEKF/`
(compared file by file before the move). It is archived at `archive/externals_victor_baekf/`
(ignored); `common/src/baekf_driver.py` now points at `victor_original/BaEKF/`.

His notebooks load `../data_forcing/wave_forcing600 1.csv` (a space, not an underscore).
Every copy of that record on this machine has the same SHA-256 as
`forcing/wave_forcing600_1.csv`, including `Victor_finalcode/data_forcing/wave_forcing600 1.csv`
from the first handover.
