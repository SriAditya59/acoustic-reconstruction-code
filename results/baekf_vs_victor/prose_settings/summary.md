| run | setting | a(20) | b(20) | MSE(a,b) his metric | / his BaEKF | MSE over c(x) | innov RMS / sigma |
|---|---|---|---|---|---|---|---|
| A | bias off, Q = 0, P0 ours | 1.43775 | -0.66697 | 6.390e-02 | 112.56 | 1.705e-02 | 6.72 |
| B | bias off, Q_c = 0.5/unit time (thesis prose) | diverged: c(x) < 0 at t = 1.209 (a = 1.298, b = -1.332) | | — | — | — | — |
| C | ESN M = 0.15, Q = 0 | 1.23153 | -0.43542 | 1.124e-03 | 1.98 | 2.996e-04 | 2.59 |
| D | ESN M = 0.15, Q_c = 0.5/unit time | diverged: c(x) < 0 at t = 1.111 (a = -0.207, b = 0.609) | | — | — | — | — |
| E | bias off, P0 = 0.5 (prose) on state and a, b | diverged: c(x) < 0 at t = 0.053 (a = 0.253, b = -0.284) | | — | — | — | — |
| E2 | bias off, P0 = 0.5 on a, b only | 1.43771 | -0.66688 | 6.386e-02 | 112.50 | 1.704e-02 | 6.72 |
| F | A + R = 5e-4 absolute (prose) | 1.43775 | -0.66537 | 6.347e-02 | 111.81 | 1.714e-02 | 6.73 |
| G | A + state noise Qx = 0.5/unit time | 1.23116 | -0.40485 | 4.971e-04 | 0.88 | 8.275e-04 | 2.36 |
| H | prose P0, R, Qx, Q_c together | 1.23676 | -0.49448 | 5.139e-03 | 9.05 | 8.835e-04 | 2.24 |
| Victor EKF | published, not reproduced here | | | 6.029e-04 | 1.06 | not published | |
| Victor BaEKF | published, not reproduced here | | | 5.677e-04 | 1.00 | not published | |

| config | metric | per seed 0..5 | median | min | max | max/min |
|---|---|---|---|---|---|---|
| C | MSE(a,b) | 1.12e-03, 1.11e-03, 8.75e-04, 1.19e-03, 1.42e-03, 1.46e-03 | 1.157e-03 | 8.746e-04 | 1.459e-03 | 1.7 |
| C | MSE over c(x) | 3.00e-04, 3.09e-04, 4.03e-04, 2.43e-04, 3.44e-04, 3.65e-04 | 3.261e-04 | 2.426e-04 | 4.030e-04 | 1.7 |
| G | MSE(a,b) | 4.97e-04, 4.83e-04, 5.28e-04, 4.77e-04, 5.41e-04, 4.76e-04 | 4.902e-04 | 4.758e-04 | 5.405e-04 | 1.1 |
| G | MSE over c(x) | 8.27e-04, 8.26e-04, 8.71e-04, 8.78e-04, 8.93e-04, 8.46e-04 | 8.584e-04 | 8.264e-04 | 8.933e-04 | 1.1 |
| H | MSE(a,b) | 5.14e-03, 5.89e-03, 5.26e-03, 4.88e-03, 4.95e-03, 4.86e-03 | 5.047e-03 | 4.860e-03 | 5.889e-03 | 1.2 |
| H | MSE over c(x) | 8.83e-04, 8.10e-04, 7.20e-04, 7.19e-04, 7.00e-04, 6.81e-04 | 7.195e-04 | 6.812e-04 | 8.835e-04 | 1.3 |
