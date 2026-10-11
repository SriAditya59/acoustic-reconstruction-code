"""a(t), b(t): identical-twin truth against the M = 0 solver truth, both SAT inlet."""

from pathlib import Path

from plot_ekf_M0 import main

ROOT = Path(__file__).resolve().parents[2]

if __name__ == "__main__":
    main(runs=[("my solver truth, M = 0 (SAT inlet)", ROOT / "useless/results/tuesday/ekf_M0_sat"),
               ("identical twin: his own model (SAT inlet)", ROOT / "useless/results/tuesday/twin")],
         name="ekf_twin_vs_M0sat", title="BaEKF, identical twin vs my truth, t <= 3")
