# Inventory before the reorg

Taken 2026-10-11 21:01 UTC on branch `reorg-and-validation`, HEAD `56c71dabe6a4b36b5d60948173940044a3172baa` (main was `7ed7b4c`).
Directories to depth 3 (files listed to depth 2) with recursive file count and size.
`chunks/` directories are counted but not expanded beyond depth 3.
`results/` and `useless/results/` are gitignored, so they move with plain `mv`, not `git mv`.

```
results/  1662 files, 536.7 MB
  ablation/  157 files, 15.4 MB
    A/  24 files, 2.2 MB
      chunks/  21 files, 2.0 MB
      figures/  1 files, 0.0 MB
    B/  24 files, 2.8 MB
      chunks/  21 files, 2.3 MB
      figures/  1 files, 0.0 MB
    C/  24 files, 2.2 MB
      chunks/  21 files, 2.0 MB
      figures/  1 files, 0.1 MB
    C2/  24 files, 2.4 MB
      chunks/  21 files, 2.0 MB
      figures/  1 files, 0.2 MB
    D/  24 files, 2.8 MB
      chunks/  21 files, 2.3 MB
      figures/  1 files, 0.1 MB
    D2/  24 files, 3.0 MB
      chunks/  21 files, 2.3 MB
      figures/  1 files, 0.2 MB
    ablation.md  1.4 kB
    logs/  12 files, 0.0 MB
  bias_esn/  285 files, 109.8 MB
    candidates_M0.1/  72 files, 25.8 MB
    candidates_M0.2/  72 files, 25.8 MB
    candidates_M0.3/  72 files, 25.8 MB
    data/  63 files, 31.2 MB
    esn_M0.1.json  38.8 kB
    esn_M0.1.npz  358.4 kB
    esn_M0.2.json  39.0 kB
    esn_M0.2.npz  358.4 kB
    esn_M0.3.json  38.7 kB
    esn_M0.3.npz  358.4 kB
  bias_esn_n12/  222 files, 78.6 MB
    candidates_M0.1/  72 files, 25.8 MB
    candidates_M0.2/  72 files, 25.8 MB
    candidates_M0.3/  72 files, 25.8 MB
    esn_M0.1.json  39.5 kB
    esn_M0.1.npz  358.4 kB
    esn_M0.2.json  39.9 kB
    esn_M0.2.npz  358.4 kB
    esn_M0.3.json  39.5 kB
    esn_M0.3.npz  358.4 kB
  bias_esn_n20/  223 files, 78.6 MB
    candidates_M0.1/  72 files, 25.8 MB
    candidates_M0.2/  72 files, 25.8 MB
    candidates_M0.3/  72 files, 25.8 MB
    esn_M0.1.json  40.0 kB
    esn_M0.1.npz  358.4 kB
    esn_M0.2.json  40.4 kB
    esn_M0.2.npz  358.4 kB
    esn_M0.3.json  39.9 kB
    esn_M0.3.npz  358.4 kB
    val_vs_ducts.md  1.1 kB
  bias_esn_n400/  21 files, 11.5 MB
    data/  15 files, 7.5 MB
    esn_M0.1.json  8.8 kB
    esn_M0.1.npz  1352.0 kB
    esn_M0.2.json  8.8 kB
    esn_M0.2.npz  1352.0 kB
    esn_M0.3.json  8.8 kB
    esn_M0.3.npz  1352.0 kB
  check_M0.3_samegrid/  25 files, 3.5 MB
    ab_history.npz  122.0 kB
    chunks/  21 files, 2.0 MB
    figures/  1 files, 0.0 MB
    report.json  1.9 kB
    truth.npz  1295.9 kB
  ekf_stage1/  10 files, 1.8 MB
    ab_history.npz  34.0 kB
    chunks/  6 files, 0.5 MB
    figures/  1 files, 0.1 MB
    report.json  2.6 kB
    truth.npz  1248.9 kB
  ekf_stage1_t20/  25 files, 7.2 MB
    ab_history.npz  130.0 kB
    chunks/  21 files, 2.0 MB
    figures/  1 files, 0.0 MB
    report.json  3.4 kB
    truth.npz  4980.9 kB
  ekf_stage1b/  10 files, 20.0 MB
    ab_history.npz  34.0 kB
    chunks/  6 files, 0.5 MB
    figures/  1 files, 0.1 MB
    report.json  2.6 kB
    truth.npz  19360.5 kB
  logs/  27 files, 0.1 MB
    check_M0.3_samegrid.log  2.9 kB
    long_t200.log  5.6 kB
    mach_0.0.log  4.0 kB
    mach_0.1.log  4.0 kB
    mach_0.2.log  4.0 kB
    mach_0.3.log  4.0 kB
    mics_3.log  3.9 kB
    mics_5.log  4.0 kB
    n20_off_0.1.log  4.3 kB
    n20_off_0.2.log  4.3 kB
    n20_off_0.3.log  4.3 kB
    n20_on_0.1.log  4.5 kB
    n20_on_0.2.log  4.5 kB
    n20_on_0.3.log  4.5 kB
    s2a_mat_0.1.log  4.3 kB
    s2a_mat_0.2.log  4.2 kB
    s2a_mat_0.3.log  4.2 kB
    s2a_mis_0.1.log  4.2 kB
    s2a_mis_0.2.log  4.2 kB
    s2a_mis_0.3.log  4.2 kB
    s2b_off_0.1.log  4.3 kB
    s2b_off_0.2.log  4.3 kB
    s2b_off_0.3.log  4.3 kB
    s2b_on_0.1.log  4.5 kB
    s2b_on_0.2.log  4.5 kB
    s2b_on_0.3.log  4.5 kB
    wall.txt  0.8 kB
  long_t200/  45 files, 47.0 MB
    ab_history.npz  1282.0 kB
    chunks/  41 files, 5.0 MB
    figures/  1 files, 0.0 MB
    report.json  3.5 kB
    truth.npz  40643.9 kB
  stage2a/  150 files, 90.4 MB
    mat_M0.1/  24 files, 3.2 MB
      chunks/  21 files, 2.5 MB
      figures/  1 files, 0.0 MB
    mat_M0.2/  24 files, 3.2 MB
      chunks/  21 files, 2.5 MB
      figures/  1 files, 0.0 MB
    mat_M0.3/  24 files, 3.2 MB
      chunks/  21 files, 2.5 MB
      figures/  1 files, 0.0 MB
    mis_M0.1/  24 files, 3.2 MB
      chunks/  21 files, 2.5 MB
      figures/  1 files, 0.0 MB
    mis_M0.2/  24 files, 3.2 MB
      chunks/  21 files, 2.5 MB
      figures/  1 files, 0.0 MB
    mis_M0.3/  24 files, 3.2 MB
      chunks/  21 files, 2.5 MB
      figures/  1 files, 0.0 MB
    stage2a.json  13.4 kB
    stage2a.md  4.0 kB
    stage2a.png  102.8 kB
    truth_M0.1.npz  22003.9 kB
    truth_M0.2.npz  23683.9 kB
    truth_M0.3.npz  25363.9 kB
  stage2b/  154 files, 20.6 MB
    off_M0.1/  24 files, 3.4 MB
      chunks/  21 files, 2.6 MB
      figures/  1 files, 0.0 MB
    off_M0.2/  24 files, 3.4 MB
      chunks/  21 files, 2.6 MB
      figures/  1 files, 0.0 MB
    off_M0.3/  24 files, 3.4 MB
      chunks/  21 files, 2.6 MB
      figures/  1 files, 0.0 MB
    on_M0.1/  24 files, 3.4 MB
      chunks/  21 files, 2.7 MB
      figures/  1 files, 0.0 MB
    on_M0.2/  24 files, 3.4 MB
      chunks/  21 files, 2.7 MB
      figures/  1 files, 0.0 MB
    on_M0.3/  24 files, 3.4 MB
      chunks/  21 files, 2.7 MB
      figures/  1 files, 0.0 MB
    stage2b_M0.1.json  1.7 kB
    stage2b_M0.1.md  0.5 kB
    stage2b_M0.1.png  74.7 kB
    stage2b_M0.2.json  1.7 kB
    stage2b_M0.2.md  0.5 kB
    stage2b_M0.2.png  78.8 kB
    stage2b_M0.3.json  1.7 kB
    stage2b_M0.3.md  0.5 kB
    stage2b_M0.3.png  86.5 kB
    stage2b_tables.md  2.5 kB
  stage2b_n20/  154 files, 20.7 MB
    off_M0.1/  24 files, 3.4 MB
      chunks/  21 files, 2.6 MB
      figures/  1 files, 0.0 MB
    off_M0.2/  24 files, 3.4 MB
      chunks/  21 files, 2.6 MB
      figures/  1 files, 0.0 MB
    off_M0.3/  24 files, 3.4 MB
      chunks/  21 files, 2.6 MB
      figures/  1 files, 0.0 MB
    on_M0.1/  24 files, 3.4 MB
      chunks/  21 files, 2.7 MB
      figures/  1 files, 0.0 MB
    on_M0.2/  24 files, 3.4 MB
      chunks/  21 files, 2.7 MB
      figures/  1 files, 0.0 MB
    on_M0.3/  24 files, 3.4 MB
      chunks/  21 files, 2.7 MB
      figures/  1 files, 0.0 MB
    stage2b_n20_M0.1.json  2.3 kB
    stage2b_n20_M0.1.md  0.6 kB
    stage2b_n20_M0.1.png  89.7 kB
    stage2b_n20_M0.2.json  2.3 kB
    stage2b_n20_M0.2.md  0.6 kB
    stage2b_n20_M0.2.png  89.8 kB
    stage2b_n20_M0.3.json  2.3 kB
    stage2b_n20_M0.3.md  0.6 kB
    stage2b_n20_M0.3.png  95.5 kB
    stage2b_n20_tables.md  2.1 kB
  sweep_mach/  103 files, 27.1 MB
    M0.0/  24 files, 2.2 MB
      chunks/  21 files, 2.0 MB
      figures/  1 files, 0.0 MB
    M0.1/  24 files, 2.2 MB
      chunks/  21 files, 2.0 MB
      figures/  1 files, 0.0 MB
    M0.2/  24 files, 2.2 MB
      chunks/  21 files, 2.0 MB
      figures/  1 files, 0.0 MB
    M0.3/  24 files, 2.2 MB
      chunks/  21 files, 2.0 MB
      figures/  1 files, 0.0 MB
    mach_sweep.json  2.2 kB
    mach_sweep.md  0.5 kB
    mach_sweep.png  114.9 kB
    truth_M0.0.npz  4067.9 kB
    truth_M0.1.npz  4403.9 kB
    truth_M0.2.npz  4739.9 kB
    truth_M0.3.npz  5075.9 kB
  sweep_mics/  51 files, 4.5 MB
    mic_sweep.json  1.5 kB
    mic_sweep.md  0.4 kB
    mic_sweep.png  104.7 kB
    n3/  24 files, 2.2 MB
      chunks/  21 files, 2.0 MB
      figures/  1 files, 0.0 MB
    n5/  24 files, 2.2 MB
      chunks/  21 files, 2.0 MB
      figures/  1 files, 0.0 MB

useless/  296 files, 2432.1 MB
  TUESDAY_22-09.md  25.3 kB
  results/  278 files, 2432.0 MB
    baekf_control/  8 files, 34.7 MB
      chunks/  5 files, 1.1 MB
      figures/  1 files, 0.0 MB
      logs/  0 files, 0.0 MB
    baekf_control_run.log  3.5 kB
    baekf_forcing_A/  6 files, 2.1 MB
      chunks/  5 files, 2.1 MB
      figures/  0 files, 0.0 MB
      logs/  0 files, 0.0 MB
    baekf_forcing_B/  6 files, 2.1 MB
      chunks/  5 files, 2.1 MB
      figures/  0 files, 0.0 MB
      logs/  0 files, 0.0 MB
    baekf_plugin/  30 files, 344.7 MB
      chunks/  22 files, 8.5 MB
      figures/  2 files, 0.1 MB
      logs/  1 files, 0.0 MB
    baekf_rsweep/  45 files, 117.3 MB
      R_default/  7 files, 19.5 MB
      R_x0.0909/  7 files, 19.5 MB
      R_x0.909/  7 files, 19.5 MB
      R_x9.09/  7 files, 19.5 MB
      R_x90.9/  7 files, 19.5 MB
      R_x909/  7 files, 19.5 MB
    baekf_smoke/  9 files, 9.1 MB
      chunks/  6 files, 0.7 MB
      figures/  1 files, 0.0 MB
      logs/  0 files, 0.0 MB
    field_comparison_report.json  1.3 kB
    figures/  27 files, 3.5 MB
    junting_comparison_report.json  2.6 kB
    logs/  6 files, 0.0 MB
    main_new_case_report.json  2.0 kB
    tuesday/  135 files, 1918.5 MB
      ekf_M0/  7 files, 19.5 MB
      ekf_M0_sat/  7 files, 19.5 MB
      forward/  4 files, 0.3 MB
      phase2/  15 files, 1344.0 MB
      phase2_smoke/  2 files, 33.6 MB
      pq_sweep/  33 files, 8.0 MB
      qsweep_t20/  23 files, 7.8 MB
      twin/  8 files, 355.5 MB
      twin_t20/  28 files, 130.0 MB
    v3_verification_report.json  7.9 kB
    victor_comparison_report.json  8.7 kB
  scripts/  17 files, 0.1 MB
    __pycache__/  1 files, 0.0 MB
    check_ab_definitions.py  2.8 kB
    compare_forward_models.py  4.2 kB
    compare_forward_sat.py  3.6 kB
    compare_truth_amplitude.py  3.2 kB
    identifiability_and_stability.py  3.4 kB
    make_failure_report.py  19.9 kB
    measure_r_trust.py  4.4 kB
    phase2_mmm_benchmark.py  3.6 kB
    phase2_truth_mmm.py  5.0 kB
    plot_ekf_M0.py  2.3 kB
    plot_ekf_sat.py  0.5 kB
    plot_ekf_twin.py  0.5 kB
    plot_qsweep_t20.py  2.1 kB
    plot_r_sweep.py  2.2 kB
    run_baekf_full.py  21.7 kB
    run_baekf_plugin.py  14.1 kB

scripts/  10 files, 0.1 MB
  __pycache__/  1 files, 0.0 MB
    train_bias_esn.cpython-312.pyc  18.2 kB
  compare_ekf_runs.py  5.7 kB
  compare_field_plots.py  15.4 kB
  compare_junting_reference.py  13.4 kB
  compare_victor_reference.py  22.7 kB
  run_all.py  5.8 kB
  run_ekf.py  15.4 kB
  run_main_new_case.py  7.6 kB
  run_v3_verification.py  16.4 kB
  train_bias_esn.py  12.4 kB

```
