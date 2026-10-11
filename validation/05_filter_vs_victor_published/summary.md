| run | setting | a(20) | b(20) | MSE_c(20) | RMS_c(20) | MSE_c / Victor EKF | innov RMS / sigma | loop s |
|---|---|---|---|---|---|---|---|---|
| A | bias off, Q = 0, P0 ours | 1.43775 | -0.66697 | 1.705e-02 | 1.306e-01 | 28.28 | 6.72 | 125 |
| B | bias off, his Q_c = 0.5/unit time | diverged: c(x) < 0 at t = 1.209 (a = 1.298, b = -1.332) | | — | — | — | — | — |
| C | ESN M = 0.15, Q = 0 | 1.23153 | -0.43542 | 2.996e-04 | 1.731e-02 | 0.50 | 2.59 | 69 |
| D | ESN M = 0.15, his Q_c | diverged: c(x) < 0 at t = 1.111 (a = -0.207, b = 0.609) | | — | — | — | — | — |
| E | bias off, his P0 = 0.5 (state and a, b) | diverged: c(x) < 0 at t = 0.053 (a = 0.253, b = -0.284) | | — | — | — | — | — |
| E2 | bias off, P0 = 0.5 on a, b only | 1.43771 | -0.66688 | 1.704e-02 | 1.306e-01 | 28.27 | 6.72 | 79 |
| F | A + his R = 5e-4 absolute | 1.43775 | -0.66537 | 1.714e-02 | 1.309e-01 | 28.43 | 6.73 | 111 |
| G | A + his state noise Qx = 0.5/unit time | 1.23116 | -0.40485 | 8.275e-04 | 2.877e-02 | 1.37 | 2.36 | 69 |
| H | his P0, R, Qx, Q_c together | 1.23676 | -0.49448 | 8.835e-04 | 2.972e-02 | 1.47 | 2.24 | 68 |
| Victor EKF | published, not reproduced here | | | 6.029e-04 | 2.455e-02 | 1.00 | | |
| Victor BaEKF | published, not reproduced here | | | 5.677e-04 | 2.383e-02 | 0.94 | | |

| config | noise seeds | MSE_c(20) per seed (0..5) | median | min | max | max/min |
|---|---|---|---|---|---|---|
| C | 6 (0 diverged) | 3.00e-04, 3.09e-04, 4.03e-04, 2.43e-04, 3.44e-04, 3.65e-04 | 3.261e-04 | 2.426e-04 | 4.030e-04 | 1.7 |
| G | 6 (0 diverged) | 8.27e-04, 8.26e-04, 8.71e-04, 8.78e-04, 8.93e-04, 8.46e-04 | 8.584e-04 | 8.264e-04 | 8.933e-04 | 1.1 |
| H | 6 (0 diverged) | 8.83e-04, 8.10e-04, 7.20e-04, 7.19e-04, 7.00e-04, 6.81e-04 | 7.195e-04 | 6.812e-04 | 8.835e-04 | 1.3 |
