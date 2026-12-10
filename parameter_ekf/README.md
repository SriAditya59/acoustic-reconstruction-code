# parameter_ekf

Extended Kalman filter on the solver in `acoustic_solver/`. State: pressure, velocity, outlet
filter states and the profile coefficients (a, b); optionally the outlet impedance.

- `src/ekf.py` – truth generation, forecast model, EKF
- `runs/run_ekf.py` – single filter run
- `runs/run_ekf_impedance.py`, `runs/impedance_estimation.py` – impedance cases
- `runs/known_ab_mismatch.py` – mismatched filter with known (a, b)
- `tests/` – unit tests
