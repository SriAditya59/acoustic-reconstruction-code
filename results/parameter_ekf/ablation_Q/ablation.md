| run | a(20) | b(20) | err_a % | err_b % | innov RMS / sigma | wall time | stable |
|---|---|---|---|---|---|---|---|
| A  0.01 / Q=0 (baseline) | 1.20032 | -0.40071 | +0.027 | -0.177 | 1.00 | 26 s | Y |
| B  every step / Q=0 | 1.20011 | -0.40027 | +0.009 | -0.067 | 1.00 | 50 s | Y |
| C  0.01 / Q=5e-6 | 1.20124 | -0.40151 | +0.103 | -0.376 | 1.00 | 25 s | Y |
| D  every step / Q=5e-6 | 1.19927 | -0.39914 | -0.060 | +0.215 | 1.00 | 49 s | Y |
| C2 0.01 / Q=0.5 (Victor Q) | 1.25708 | -0.46464 | +4.757 | -16.161 | 1.13 | 25 s | N |
| D2 every step / Q=0.5 (Victor-like) | 1.34972 | -0.49555 | +12.477 | -23.887 | 1.05 | 49 s | N |

A updates 2000 interval 0.01000 sd_a 3.08e-04 sd_b 5.22e-04 a range last unit [1.2003, 1.2004] b range [-0.4008, -0.4007]
B updates 6000 interval 0.00333 sd_a 1.78e-04 sd_b 3.01e-04 a range last unit [1.2001, 1.2002] b range [-0.4004, -0.4003]
C updates 2000 interval 0.01000 sd_a 1.87e-03 sd_b 2.39e-03 a range last unit [1.1999, 1.2022] b range [-0.4041, -0.4008]
D updates 6000 interval 0.00333 sd_a 1.61e-03 sd_b 1.95e-03 a range last unit [1.1988, 1.2007] b range [-0.4003, -0.3984]
C2 updates 2000 interval 0.01000 sd_a 1.31e-01 sd_b 1.33e-01 a range last unit [1.1265, 1.4059] b range [-0.5707, -0.3152]
D2 updates 6000 interval 0.00333 sd_a 1.10e-01 sd_b 1.10e-01 a range last unit [1.1078, 1.3516] b range [-0.5263, -0.2319]
