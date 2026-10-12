# Plugging our solver's data into Victor's BaEKF

Answer to the supervisor's question: **yes, the data plugs in.** Victor's bias-aware EKF
accepts our solver's output unmodified and runs to completion over the full 2,000,001
steps to t = 20. It does not recover the parameters: both estimates pass through truth and
then collapse to zero, driving `c(x) -> 0`.

A control run of the same driver on his own truth reproduces his published
`a ~ 3.62 at t = 1.8` to within 0.5 %, so the collapse is a property of our data, not of
the plumbing. Restoring the commented-out forcing does not change it.

Nothing under `external/` was edited.

## Steps

| Step | Status |
|---|---|
| 0 Preflight, 1 Bridge, 2 Tests | done, 72 tests passing |
| 3 Short plug-in run | done |
| 4 Full plug-in run, t = 20 | done |
| Control on his truth | done |
| 5 Forcing comparison | done, at t = 5 not t = 20 |

## Environment

Pinned venv (`.venv_baekf`, `requirements-baekf.txt`): numpy 1.26.4, scipy 1.13.1,
filterpy 1.4.5, skopt 0.10.2. scipy held at 1.13.1 for `interp2d`, removed in 1.14.

His package is named `src` and so is ours. `victor_on_path()` lends our package his
directory: his `src/__init__.py` is empty and no name collides. It must be called at
module import, not inside `run()` — his `Model` spawns a pool and each child re-imports
`__main__` without calling `run()`. `PYTHONPATH` does **not** fix this; tested directly.

## Step 4: full run, t = 20

`dimX=51`, `dt=1e-5`, truth `M=0.15`, filter `M=0`, ten microphones on the **baekf**
convention (outlet included), `a,b` from `(4.0, -2.0)`, 21 chunks of `T=1`, every 10th
step saved. No filter setting changed.

| quantity | value | reference |
|---|---|---|
| a final | **-0.0168** | 1.169 |
| b final | **0.0322** | -0.387 |
| a error vs true 1.2 | **-101.4 %** | |
| b error vs true -0.4 | **+108.1 %** | |
| a within 5 % of truth | t = 2.51 | |
| b within 5 % of truth | t = 3.52 | |
| a - a_ref, b - b_ref | -1.186, +0.419 | oscillation amplitude ~0.06 |
| max\|b\|, max\|J\| | **0.0, 0.0** | |
| peak memory | 1912 MB | |
| loop wall time | 8554 s (2.38 h); ESN 54 s | |

| t | 0.0 | 0.5 | 1.0 | 1.8 | 2.5 | 3.5 | 5.0 | 12.0 | 20.0 |
|---|---|---|---|---|---|---|---|---|---|
| a | 4.000 | 2.178 | 2.071 | 1.774 | 1.267 | 0.410 | 0.039 | -0.007 | -0.017 |
| b | -2.000 | -2.203 | -2.055 | -1.835 | -1.295 | -0.450 | -0.048 | 0.045 | 0.032 |

Both decay monotonically through truth and settle at zero, i.e. `c(x) -> 0`. They do
**not** match `1.169 / -0.387` within the ~0.06 oscillation amplitude or any other
tolerance: no oscillation about truth, only a monotone decay past it.
Figure: `figures/full_run_ab.png`.

## Control: the same driver on Victor's own truth

Run to t = 2 with only the truth array changed.

| t | control (his truth) | ours (Step 4) |
|---|---|---|
| 1.00 | a = 3.8593, b = -2.0355 | a = 2.0712, b = -2.0551 |
| **1.80** | **a = 3.6035** | a = 1.7743 |
| 2.00 | a = 3.3870, b = -2.0356 | a = 1.6392, b = -1.6939 |

His documented reference is **a ~ 3.62 at t = 1.8**; the driver gives **3.6035**, within
0.5 %. Same code path, same ESN, same `max|b| = max|J| = 0`; only the truth array differs.
His field is 11.6x quieter (`mic_amp` 0.018-0.049 against our 0.78-1.27) and descends
slowly rather than collapsing.

**The plumbing is sound. The Step 4 collapse is attributable to our data.**

## Batched Jacobian

The filter's map `dpsi/dt = b(t) - A psi` is affine in `psi`, so the psi block of the
Jacobian is exactly the RK4 propagator `sum_k (-dt A)^k / k!`, and only `a` and `b` change
`A`: 3 map evaluations per step against Victor's 106, at 4.3 ms/step. Agreement with
`numerical_Phi` on step 0 is **1.40e-10** absolute and relative — measured, not inherited.
Looser than the 2e-11 in the brief, still four orders below the forward-difference
scheme's own 1e-6 truncation error.

## The bias is zero, and here is why

`max|b| = max|J| = 0.0` exactly, with our data as with his. Two of his calls raise on
**every** step, and his notebook's bare `except` blocks hide both:

- `ESN.time_integrate` (warmup) raises `IndexError: index 0 out of bounds ... size 0`.
  The washout is length **1**, not 31: `searchsorted(t, t_obs[0]=0.0)` returns 0, so the
  slice is `t[0:1]`, driving `Nt` to -9 inside `time_integrate`. This follows from
  `t_obs[0] == t[0]`, true in his notebook too.
- `ESN.state_derivative` raises `ValueError: operands could not be broadcast ... (20,1)
  (10,1)` — augmented state 20 wide, normalisation 10 wide. His
  `make_compute_bias_jacobian_safe` catches it and substitutes `zeros((10,10))`.

So `J = 0` is a caught exception on every step, not an approximation that happens to
vanish. Both behaviours were kept so the run stays attributable to his filter, but each
silent swallow was replaced by a logged one; both appear in the JSON reports.

## Amplitude and R

Our field is **11.6x louder** than his at identical settings (t = 1.0, per-channel):

| mic x | 0.02 | 0.44 | 0.88 | 1.00 |
|---|---|---|---|---|
| ours | 0.168 | 0.213 | 0.271 | 0.253 |
| Victor | 0.0149 | 0.0184 | 0.0200 | 0.0067 |
| ratio | 11.2 | 11.6 | 13.6 | **37.9** |

Median ratio 11.63. The outlet microphone, which the `baekf` convention adds and the
thesis excludes, is the outlier at 37.9x — by far the quietest channel in his field.

`R0 = 100 (0.02 max(1, amp))^2`. At t = 1.0 both fields sit below the floor of 1, so
`R0 = 0.04` identically and the per-channel maxima never enter. Over t = 20 ours clears
the floor (`max|y| = 1.273`) and his does not, so `R` differs: ours 0.040-0.0648 per
channel, his 0.040 throughout. `R0` implies sigma 0.20-0.26 against injected noise of
0.0255, so the filter assumes 8-10x more observation noise than the data contains. His
setting, untouched.

## Deviations from Victor's setup

| item | what |
|---|---|
| truth source | our SBP(4,2)/RK4 solver, not his engine |
| forcing injection | ours: inlet SAT characteristic target scaled by sqrt(gamma). His: `b[0]` on the inlet BC row. Different mechanisms, the likely origin of the 11.6x |
| truth sampling | our CFL limit gives 1.022e-5 saved spacing, so the bridge upsamples 2.2 % to his 1e-5 grid |
| chunks | 21, not 20: `ceil(2000001/100000)`; the last holds 1 step |
| resume | restores `x` and `P`, not the ESN state. Exact **only because** b, J are zero |
| ESN training | on the full dataset and forcing, as his notebook does |

## Bridge and tests

`src/baekf_bridge.py` builds the truth dict key for key, including the six keys the loop
ignores. Noise defaults reproduce his expression bitwise; `noise_scaling="per_channel"`
is off by default. Both mic conventions supported, default `thesis`, overridden to
`baekf` for Steps 3-5. 72 tests pass (49 pre-existing, untouched; 23 new). One bug was
caught by a new guard rather than by inspection:

- `resample_to_grid` refused a **5.11e-6 extrapolation** at t = 20: the save stride is 2
  and the step count at T=20 is odd, so the last saved sample fell one stride short.
  `np.interp` would have clamped silently and fabricated the final point. Fixed by
  simulating to `t_stop + 1e-3`; the guard's absolute `1e-12` tolerance is now relative.

## Step 5: what the commented forcing line costs

**Where forcing enters, confirmed against the assembly code.** `_build_A` zeroes row 0
and replaces it with the inlet relation `A[0,0:2] = c[0:2]*VarZin*Coeff_Ce_1/dx`; `step()`
sets `b[0] = forcing[k]`. So `b[0]` is the inhomogeneous term of the **inlet
boundary-condition row** — a source in the semi-discrete system, but on the BC row, not an
interior PDE row. Every other row is homogeneous, so it is the **only** energy input. The
commented `# forcing=forcing,` leaves the forecast with no drive at all while the truth is
driven, so a large effect was expected.

Run A (unforced) and Run B (forcing restored) on the **identical** cached truth array,
same seed, same mics, 5 chunks to t = 5. Run A is bit-identical to Step 4's first five
chunks, a check on the whole pipeline.

| t | A: a | A: b | B: a | B: b |
|---|---|---|---|---|
| 0.5 | 2.1776 | -2.2033 | 2.1773 | -2.2033 |
| 1.0 | 2.0712 | -2.0551 | 2.0699 | -2.0597 |
| 1.8 | 1.7743 | -1.8347 | 1.7793 | -1.8411 |
| 2.5 | 1.2671 | -1.2946 | 1.2733 | -1.3013 |
| 3.5 | 0.4102 | -0.4503 | 0.3814 | -0.4183 |
| 5.0 | 0.0391 | -0.0477 | 0.0272 | -0.0338 |

| quantity | Run A | Run B |
|---|---|---|
| a, b final (t = 5) | 0.0391, -0.0477 | 0.0272, -0.0338 |
| a within 5 % of 1.2 | t = 2.511 | t = 2.527 |
| b within 5 % of -0.4 | t = 3.522 | t = 3.496 |
| mean innovation rms | 0.02493 | 0.02493 |
| max abs A-B diff | a: 0.0686 | b: 0.0682 |

Figure: `figures/forcing_comparison.png`.
**The line did not matter.** Restoring the forcing shifts convergence times by under 1 %
and leaves the collapse intact; the traces stay within 0.069 of each other, the same order
as the reference solution's own oscillation amplitude. At `dt = 1e-5` the drive contributes
`dt * forcing ~ 1e-6` per assimilation interval, negligible beside a Kalman correction
applied at every step, so the observation update does essentially all the work either way.
**The missing drive is not the cause of `c -> 0`; the amplitude mismatch against a fixed R
is the remaining explanation.**

### Not done

The requested **pressure MSE at the microphones** was lost. Both loops completed and wrote
their chunks, but the reporting stage crashed on my own bug (`t_all >= args.t_stop - 1.0`
selects an empty array when `--max-chunks` stops early) and the accumulator lived only in
memory. Fixed and now persisted per chunk, but recovering it needs both loops re-run,
~80 min, breaching this step's 2 h cap. Mean innovation rms stands in its place: a prior
innovation against the noisy observation, not the posterior fit against clean truth.

Step 5 ran to **t = 5, not t = 20**: two full-length runs are ~4.8 h against a 2 h cap,
and t = 5 spans the whole phenomenon (`a` crosses truth at 2.51, `b` at 3.52, both within
0.05 of zero by t = 5).
