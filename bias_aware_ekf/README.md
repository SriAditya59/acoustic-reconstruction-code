# bias_aware_ekf

Echo state network (ESN) bias model for a filter that ignores the mean flow, and the bias-aware
EKF that uses it.

- `src/bias_esn.py` – ESN and bias interface
- `runs/train_bias_esn.py` – training and hyperparameter selection
- `runs/run_baekf.py` – bias-aware filter run
- `runs/bandwidth_sweep.py` – forcing-bandwidth study
- `runs/openloop_check.py` – open-loop check of the trained models
- `tests/` – unit tests
