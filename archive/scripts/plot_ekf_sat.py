"""a(t), b(t): SAT-inlet forecast against the previous M = 0 run (his inlet, unforced)."""

from pathlib import Path

from plot_ekf_M0 import main

ROOT = Path(__file__).resolve().parents[2]

if __name__ == "__main__":
    main(runs=[("M = 0, his inlet (forecast unforced)", ROOT / "useless/results/tuesday/ekf_M0"),
               ("M = 0, SAT inlet (forecast driven like my solver)", ROOT / "useless/results/tuesday/ekf_M0_sat")],
         name="ekf_M0_sat_vs_M0", title="BaEKF on M = 0 truth, t <= 3")
