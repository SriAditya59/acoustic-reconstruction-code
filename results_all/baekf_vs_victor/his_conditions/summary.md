His EKF conditions (eq. 6.10 mics, noise-free; one deterministic run each):

| run | a(20) | b(20) | MSE(a,b) | / his EKF 6.029e-4 | MSE over c(x) | innov / sigma |
|---|---|---|---|---|---|---|
| EKF_ours_prior | 1.31839 | -0.46305 | 8.996e-03 | 14.9 | 7.891e-03 | 1.62 |
| EKF_his_prior | 1.38902 | 2.21654 | 3.441e+00 | 5707.4 | 2.835e+00 | 24.80 |
| EKF_his_cov | 2.08418 | -0.53498 | 4.000e-01 | 663.5 | 6.686e-01 | 5.77 |

His BaEKF conditions (mics to x = 1.00, noise 0.02 max|y|; 6 noise seeds each):

| config | diverged | MSE(a,b) median [min, max] | / his BaEKF 5.677e-4 (median) | MSE over c(x) median | a median | b median |
|---|---|---|---|---|---|---|
| off_ours_prior | 0 of 6 | 9.547e-03 [9.236e-03, 1.290e-02] | 16.82 | 8.298e-03 | 1.3214 | -0.4646 |
| esn_bb_ours_prior | 0 of 6 | 2.597e-02 [1.086e-02, 1.831e-01] | 45.74 | 4.594e-03 | 1.3211 | -0.5965 |
| esn_victor_ours_prior | 0 of 6 | 1.372e-02 [8.066e-03, 2.585e-02] | 24.17 | 3.343e-03 | 1.3073 | -0.5260 |
| off | 1 of 6 | 4.336e+00 [2.287e+00, 5.576e+00] | 7638.07 | 3.602e+00 | 1.4212 | 2.5366 |
| esn_bb | 1 of 6 | 4.891e+00 [3.496e+00, 6.531e+00] | 8615.29 | 3.143e+00 | 1.2091 | 2.7272 |
| esn_victor | 1 of 6 | 2.438e+00 [1.955e+00, 3.862e+00] | 4294.75 | 2.529e+00 | 1.5125 | 1.7776 |
| hiscov_off | 0 of 6 | 1.038e-02 [9.846e-03, 1.338e-02] | 18.28 | 1.667e-03 | 1.2593 | -0.5306 |
| hiscov_esn_bb | 5 of 6 | 1.048e+03 [1.048e+03, 1.048e+03] | 1846874.18 | 2.504e+03 | 45.6669 | 10.5378 |
| hiscov_esn_victor | 6 of 6 | — | — | — | — | — |
