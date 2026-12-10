"""victor_convective_reference.py reproduces Barrero's convective scheme to round-off.

    python -m pytest predecessor_benchmarks/solver_vs_victor/test_victor_convective.py -q

His notebooks cannot be run here as they are: cell 0 of
BaEKF/ab_acoustic_forcing_c_param_convective_test.ipynb imports his src.models_physical,
src.create and EKF_adaptive_bias_aware_VdP (his filter package, with its own dependencies), and
cell 1 integrates 2 000 001 steps to t = 20 and keeps two (2 000 001 x 51) pressure arrays.
The scheme itself is in his BaEKF/models_LEE.py, which cell 1 calls. That file is copied
below unmodified (HIS_MODELS_LEE; its SHA-256 with his CRLF line endings is checked against
references/victor_original.sha256) and executed, together with the lines of cell 1 that
build the forcing and step the two engines, also unmodified except for the path of the
forcing file (his '../data_forcing/wave_forcing600 1.csv', which has the SHA-256 of
references/forcing/wave_forcing600_1.csv) and a short T_total.
"""

import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

from predecessor_benchmarks.solver_vs_victor import victor_convective_reference as vc

ROOT = Path(__file__).resolve().parents[2]
CSV = ROOT / "references" / "forcing" / "wave_forcing600_1.csv"
T_SHORT = 0.5

# Barrero, BaEKF/models_LEE.py, verbatim
HIS_MODELS_LEE = r'''from dataclasses import dataclass, replace
import numpy as np


@dataclass
class LEEConvectiveTruthConfig:
    L: float = 1.0
    dimX: int = 51
    T_total: float = 1.0
    dimT_total: int = 1_000_000 * 1  # (num_files * dimT) from your script
    gamma: float = 1.4
    M: float = 0.05  # Mach
    # c(x) = a + b*x
    c_a: float = 1.2
    c_b: float = -0.4
    # inlet/outlet reflection/impedance params (exactly as in the script)
    Rin: float = 0.0
    Rout: float = 0.0
    z_1p: float = 3.464
    z_2p: float = 32.78
    z_1u: float = 7.588
    z_2u: float = -0.5931

class LEEConvectiveTruth:
    def __init__(self, cfg: LEEConvectiveTruthConfig, forcing: np.ndarray):
        """
        Parameters
        ----------
        cfg : LEEConvectiveTruthConfig
            Configuration mirroring get_exact_impedance_convective.py
        forcing : np.ndarray, shape (dimT_total,)
            Time series of the scalar forcing; will be sampled at each dt step (b[0] = forcing[n])
        """
        self.cfg = cfg
        self.L = cfg.L
        self.dimX = cfg.dimX
        # Geometry / grids (match script)
        self.x, self.dx = np.linspace(0.0, self.L, self.dimX, retstep=True)
        self.dimT_total = cfg.dimT_total
        self.t_total, self.dt = np.linspace(0.0, cfg.T_total, self.dimT_total, retstep=True)

        if forcing.shape[0] != self.dimT_total:
            raise ValueError(f"forcing length {forcing.shape[0]} != dimT_total {self.dimT_total}")

        self.forcing = forcing.astype(float)

        # Speed of sound profile (linear as in script)
        self.c = cfg.c_a + cfg.c_b * self.x

        # Build derivative stencil (centered, up to 6th order as used)
        self.D2X = self._build_D2X()

        # Build system matrix A (exactly as in the script)
        self.A = self._build_A()

        # Forcing vector b (time-varying only at entry 0)
        self.b = np.zeros(2 * self.dimX + 1, dtype=float)

        # State Q = [p(0..dimX-1), u(0..dimX-1), chi]
        self.Q = np.zeros(2 * self.dimX + 1, dtype=float)
        self.k = 0  # time index

    # ------------------------
    # Public API
    # ------------------------
    def reset(self, Q0: np.ndarray | None = None, k0: int = 0):
        """Reset state and (optionally) time index."""
        if Q0 is None:
            self.Q.fill(0.0)
        else:
            if Q0.shape != (2 * self.dimX + 1,):
                raise ValueError(f"Q0 must have shape {(2*self.dimX+1,)}")
            self.Q = Q0.astype(float).copy()
        if not (0 <= k0 < self.dimT_total):
            raise ValueError("k0 out of range")
        self.k = k0

    def step(self) -> np.ndarray:
        """
        Advance one discrete step using:
            Q_{k+1} = Q_k + dt * ( b_k - A @ Q_k )
        with b[0] = forcing[k].
        Returns the NEW state Q_{k+1}.
        """
        if self.k >= self.dimT_total:
            raise StopIteration("Reached end of forcing/time grid.")

        self.b.fill(0.0)
        self.b[0] = self.forcing[self.k]

        # Euler forward update (as in the script)
        self.Q = self.Q + self.dt * (self.b - self.A @ self.Q)

        self.k += 1
        return self.Q

    def state(self) -> np.ndarray:
        """Return current full state Q (view)."""
        return self.Q

    def split_state(self) -> tuple[np.ndarray, np.ndarray, float]:
        """Return (p, u, chi) views from Q."""
        p = self.Q[0:self.dimX]
        u = self.Q[self.dimX:2*self.dimX]
        chi = self.Q[-1]
        return p, u, chi

    def observe(self, mic_idx: np.ndarray) -> np.ndarray:
        """
        Convenience: return pressure at selected spatial indices (mic positions).
        (You can build H externally too.)
        """
        p, _, _ = self.split_state()
        return p[mic_idx]

    # ------------------------
    # Internals (matrix builders)
    # ------------------------
    def _build_D2X(self) -> np.ndarray:
        """Replicates the centered finite-difference assembly from the script."""
        dx = self.dx
        dimX = self.dimX

        Coeff_Ce_1 = np.array([[-1, 1]], dtype=float)
        Coeff_Ce_2 = np.array([[-0.5, 0.0, 0.5]], dtype=float)
        Coeff_Ce_4 = np.array([[1/12, -2/3, 0, 2/3, -1/12]], dtype=float)
        Coeff_Ce_6 = np.array([[-1/60, 3/20, -3/4, 0, 3/4, -3/20, 1/60]], dtype=float)

        D2X = np.zeros((dimX, dimX), dtype=float)

        D2X[0, 0:2] = Coeff_Ce_1 / dx
        D2X[1, 0:3] = Coeff_Ce_2 / dx
        D2X[2, 0:5] = Coeff_Ce_4 / dx
        D2X[3, 0:7] = Coeff_Ce_6 / dx

        for i in range(4, dimX - 3):
            D2X[i, i-3:i+4] = Coeff_Ce_6 / dx

        D2X[dimX-3, dimX-5:dimX] = Coeff_Ce_4 / dx
        D2X[dimX-2, dimX-3:dimX] = Coeff_Ce_2 / dx
        D2X[dimX-1, dimX-2:dimX] = Coeff_Ce_1 / dx

        return D2X

    def _build_A(self) -> np.ndarray:
        dimX   = self.dimX
        gamma  = self.cfg.gamma
        M      = self.cfg.M
        A = np.zeros((2*dimX + 1, 2*dimX + 1), dtype=float)

        # --- Correct column-wise scaling of D2X by c(x)^2 / gamma (element-wise) ---
        A[dimX:2*dimX, 0:dimX] = self.D2X * (self.c[None, :]**2 / gamma)

        # Convective blocks
        A[0:dimX, 0:dimX]             = M * self.D2X
        A[0:dimX, dimX:2*dimX]        = gamma * self.D2X
        A[dimX:2*dimX, dimX:2*dimX]   = M * self.D2X

        # Zero out BC rows (same as script)
        A[0, :]        = 0.0
        A[dimX-1, :]   = 0.0

        # Inlet/outlet impedance rows (same as script)
        Rin, Rout      = self.cfg.Rin, self.cfg.Rout
        VarZin         = ((-Rin)+1) / ((-Rin)-1)
        Coeff_Ce_1     = np.array([[-1, 1]], dtype=float)

        # Inlet p-BC (row 0)
        A[0, 0:2]      = self.c[0:2] * VarZin * (Coeff_Ce_1 / self.dx)

        # Outlet p-BC (row dimX-1)
        A[dimX-1, -1]  = -1.0

        # Chi coupling row (last row)
        z_1p, z_2p, z_1u, z_2u = self.cfg.z_1p, self.cfg.z_2p, self.cfg.z_1u, self.cfg.z_2u
        A[-1, dimX-2]   = z_1u * self.c[-2]**2 * (Coeff_Ce_1[0, 0] / self.dx)
        A[-1, dimX-1]   = z_1u * self.c[-1]**2 * (Coeff_Ce_1[0, 1] / self.dx) + z_2p
        A[-1, 2*dimX-1] = - gamma * z_2u
        A[-1, -1]       = z_1p
        return A
        # ------------------------
        

    

@dataclass
class LEENonConvectiveConfig(LEEConvectiveTruthConfig):
    """Non-convective (wrong) model = same equations with Mach M = 0.0."""
    M: float = 0.0

def make_truth_and_filter(cfg_truth: LEEConvectiveTruthConfig,
                          forcing: np.ndarray):
    """
    Returns (truth_model, filter_model) that share the same grid, dt, and forcing.
    - truth_model: convective (use cfg_truth.M as provided)
    - filter_model: non-convective (same cfg except M=0.0)
    """
    truth = LEEConvectiveTruth(cfg_truth, forcing)
    cfg_filter = replace(cfg_truth, M=0.0)  # identical params, just M=0
    filt  = LEEConvectiveTruth(cfg_filter, forcing)
    return truth, filt

'''


def his_module():
    manifest = (ROOT / "references" / "victor_original.sha256").read_text().splitlines()
    want = next(line.split()[0] for line in manifest if line.endswith(" BaEKF/models_LEE.py"))
    got = hashlib.sha256(HIS_MODELS_LEE.replace("\n", "\r\n").encode("ascii")).hexdigest()
    assert got == want, "the embedded copy of models_LEE.py is not his file"
    ns = {"__name__": "models_LEE"}
    exec(compile(HIS_MODELS_LEE, "models_LEE.py", "exec"), ns)
    return ns


def his_cell1(ns, t_stop):
    """Cell 1 of ab_acoustic_forcing_c_param_convective_test.ipynb: grid, config, forcing,
    and the loop that steps the convective and the M = 0 engine (plots, prints and the BaEKF
    set-up left out; the U_conv line is added to compare the velocity too). The two agree
    bit for bit; the tolerance only guards against a different BLAS."""
    LEEConvectiveTruthConfig, make_truth_and_filter = ns["LEEConvectiveTruthConfig"], ns["make_truth_and_filter"]
    # -------------------- timing & grid --------------------
    dt_t   = 1e-5                   # target base dt (like VdP)
    t_start = 0.0                 # choose your window
    t_max   = t_stop

    # Build an LEE time grid consistent with dt_t
    T_total      = float(t_max)               # simulate from 0 → t_max
    dimT_total   = int(np.round(T_total / dt_t)) + 1
    dt_eff       = T_total / (dimT_total - 1) # actual dt used by models_LEE

    a_fix = 1.2    # impedance param a (fixed)
    b_fix = -0.4   # impedance param b (fixed)

    # -------------------- LEE config & forcing --------------------
    cfg_truth = LEEConvectiveTruthConfig(
        L=1.0, dimX=51, T_total=T_total, dimT_total=dimT_total,
        gamma=1.4, M=0.15,  # convective truth
        c_a=a_fix, c_b=b_fix,
        Rin=0.0, Rout=0.0,
        z_1p=3.464, z_2p=32.78, z_1u=7.588, z_2u=-0.5931
    )

    # simple example forcing: short Gaussian-modulated pulse near t=0.1 s
    t_total = np.linspace(0.0, T_total, dimT_total)

    data = pd.read_csv(CSV)
    df = pd.DataFrame(data, columns=['t','f'])
    forcing = np.interp(t_total, df.t, df.f)

    truth_engine, filt_engine = make_truth_and_filter(cfg_truth, forcing)  # conv vs nonconv

    # integrate both up to t_max
    P_conv = np.zeros((dimT_total, cfg_truth.dimX))
    P_non  = np.zeros_like(P_conv)
    U_conv = np.zeros_like(P_conv)

    truth_engine.reset(); filt_engine.reset()
    for k in range(dimT_total):
        # save current pressures, then step
        P_conv[k] = truth_engine.split_state()[0]
        P_non[k]  = filt_engine.split_state()[0]
        U_conv[k] = truth_engine.split_state()[1]
        truth_engine.step()
        filt_engine.step()
    return dict(t=t_total, dt=dt_eff, forcing=forcing, P_conv=P_conv, P_non=P_non, U_conv=U_conv,
                A_conv=truth_engine.A, A_non=filt_engine.A)


def test_operator_is_his():
    ns = his_module()
    cfg = ns["LEEConvectiveTruthConfig"](dimT_total=11, T_total=1e-4, M=0.15)
    his = ns["LEEConvectiveTruth"](cfg, np.zeros(11)).A
    ours = vc.build_victor_convective_A(nx=51, mach=0.15)[0]
    assert np.array_equal(his, ours)


def test_short_run_reproduces_his_code():
    """t = 0 to 0.5 (50 001 Euler steps) at M = 0.15 and at M = 0, every step compared."""
    h = his_cell1(his_module(), T_SHORT)
    for mach, P in ((0.15, h["P_conv"]), (0.0, h["P_non"])):
        r = vc.solve_victor_convective(nx=51, T=T_SHORT, dt=1e-5, mach=mach, forcing=h["forcing"],
                                       save_dt=1e-5, verbose=False)
        assert r["dt"] == h["dt"] and np.array_equal(r["t"], h["t"])
        scale = np.max(np.abs(P))
        assert scale > 1e-3                      # the forcing has reached the duct
        assert np.max(np.abs(r["p"].T - P)) <= 1e-12 * scale, mach
        if mach:
            assert np.max(np.abs(r["u"].T - h["U_conv"])) <= 1e-12 * np.max(np.abs(h["U_conv"]))
