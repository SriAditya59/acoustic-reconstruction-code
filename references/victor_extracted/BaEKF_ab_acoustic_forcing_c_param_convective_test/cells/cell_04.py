import numpy as np
from src.models_physical import LEE  # the wrapper
from models_LEE import LEEConvectiveTruthConfig, LEENonConvectiveConfig  # already imported at top

def _cfg_from_params(cfg_like, z1p, z2p, z1u, z2u, a, b):
    """
    Clone the original convective truth cfg, but:
      - enforce non-convective (M = 0) for the filtered model
      - replace impedance and c(x) parameters
    """
    # Start from original convective cfg but build a NON-convective version
    base = vars(cfg_like).copy()
    base['M']    = 0.0
    base['z_1p'] = float(z1p)
    base['z_2p'] = float(z2p)
    base['z_1u'] = float(z1u)
    base['z_2u'] = float(z2u)
    base['c_a']  = float(a)
    base['c_b']  = float(b)
    return LEENonConvectiveConfig(**base)

def assemble_A_from_state(x_vec, cfg_like, forcing, Nq, mic_idx):
    """
    Rebuild non-convective operator A using the current z-parameters from x_vec.
    Speed of sound uses FIXED a,b from cfg_like (c_a, c_b).
    """
    x_vec = np.asarray(x_vec, float).reshape(-1)
    z1p, z2p, z1u, z2u = x_vec[i_z1p], x_vec[i_z2p], x_vec[i_z1u], x_vec[i_z2u]

    base = vars(cfg_like).copy()
    base['M']    = 0.0
    base['z_1p'] = float(z1p)
    base['z_2p'] = float(z2p)
    base['z_1u'] = float(z1u)
    base['z_2u'] = float(z2u)
    # keep speed of sound fixed:
    base['c_a']  = float(cfg_like.c_a)
    base['c_b']  = float(cfg_like.c_b)

    cfg_nc = LEENonConvectiveConfig(**base)
    return LEE(convective=False, cfg=cfg_nc, forcing=forcing, Nq=Nq, mic_idx=mic_idx).A



# --- 0) Sizes & measurement operator ---
dt   = float(truth['dt'])
Nq   = int(truth['y_obs'].shape[1])   # observed channels
dimX = int(cfg_truth.dimX)
n    = 2*dimX + 1                     # full LEE state: [p(0..dimX-1), u(0..dimX-1), chi]


# Measurement matrix H: pick pressure at microphone indices
H = np.zeros((Nq, n), dtype=float)
for i, idx in enumerate(mic_idx):
    H[i, idx] = 1.0
 
    
# --- Extended state: add ONLY a,b as last entries ---
# State = [p(0..dimX-1), u(0..dimX-1), chi,  a, b]
n_base = 2*dimX + 1

# Parameter indices in the extended state:
n_ext  = n_base + 2

i_a    = n_base      # a is first param after physical state
i_b    = n_base + 1  # b is second param

dim_x = n_ext   # full extended state length


# Pad the measurement matrix H (mics read pressure only)
H_base = H.copy()
H_ext  = np.zeros((Nq, n_ext), float)
H_ext[:, :n_base] = H_base
H = H_ext


# --- 1) RK4 with LEE.time_derivative ---
def _rk4_step(fun, t, x, dt, params):
    x  = np.asarray(x, dtype=float).reshape(-1)
    k1 = np.asarray(fun(t,              x,               **params), dtype=float).reshape(-1)
    k2 = np.asarray(fun(t + 0.5*dt,     x + 0.5*dt*k1,   **params), dtype=float).reshape(-1)
    k3 = np.asarray(fun(t + 0.5*dt,     x + 0.5*dt*k2,   **params), dtype=float).reshape(-1)
    k4 = np.asarray(fun(t + dt,         x + dt*k3,       **params), dtype=float).reshape(-1)
    return x + (dt/6.0)*(k1 + 2*k2 + 2*k3 + k4)

def _make_multistep_filter(step_dt, Nt, params, t0):
    """
    Returns f(x): advances LEE by Nt substeps of size step_dt,
    starting at ABSOLUTE time t0 (so forcing b(t) is evaluated correctly).
    """
    Nt = int(max(1, Nt))
    def f(x):
        xk = np.asarray(x, dtype=float).reshape(-1)
        tloc = float(t0)
        for _ in range(Nt):
            xk = _rk4_step(LEE.time_derivative, tloc, xk, step_dt, params)
            tloc += step_dt
        return xk
    return f



# ------- ESN helpers (unchanged API) -------
def _bias_from_esn(bias_model):
    getter = getattr(bias_model, "get_current_bias", None)
    b_raw  = getter() if callable(getter) else getattr(bias_model, "get_current_bias")
    b = np.asarray(b_raw, dtype=float)
    if b.ndim == 2:  # (Nq, m) -> mean over ensemble axis
        b = b.mean(axis=-1)
    return b.reshape(-1)  # (Nq,)

def make_predict_bias(bias_model):
    def _predict_bias(true_x, x):
        # get bias and sanitize
        getter = getattr(bias_model, "get_current_bias", None)
        b_raw  = getter() if callable(getter) else getattr(bias_model, "get_current_bias")
        b = np.asarray(b_raw, float)
        if b.ndim == 2:  # (Nq, m) -> mean over ensemble
            b = b.mean(axis=-1)
        b = np.nan_to_num(b, nan=0.0, posinf=0.0, neginf=0.0)
        return b.reshape(-1)
    return _predict_bias

def make_compute_bias_jacobian_safe(bias_model, dim_z):
    def _compute_bias_jacobian(x):
        try:
            J = np.asarray(bias_model.state_derivative(), float)
        except Exception:
            J = np.zeros((dim_z, dim_z), float)
        if J.ndim != 2 or J.shape != (dim_z, dim_z):
            J = np.zeros((dim_z, dim_z), float)
        # sanitize any NaN/Inf coming from ESN internals
        J = np.nan_to_num(J, nan=0.0, posinf=0.0, neginf=0.0)
        # optional: clip absurd magnitudes
        J = np.clip(J, -1e6, 1e6)
        return J
    return _compute_bias_jacobian

def push_innovation_to_esn(bias_model, ia, t_k=None):
    ia = np.asarray(ia, float).reshape(-1)  # (Nq,)
    N_dim   = int(getattr(bias_model, "N_dim", ia.size))
    N_ens   = int(getattr(bias_model, "N_ens", 1))
    obs_idx = list(getattr(bias_model, "observed_idx", range(ia.size)))
    if getattr(bias_model, "biased_observations", True):
        target_idx = list(bias_model.bias_idx)
    else:
        target_idx = obs_idx
    b_full = np.zeros((N_dim, N_ens), float)
    L = min(len(target_idx), ia.size)
    for j in range(L):
        b_full[target_idx[j], :] = ia[j]
    try:
        if t_k is None:
            bias_model.update_history(b=b_full, update_last_state=True)
        else:
            bias_model.update_history(b=b_full, t=np.array([float(t_k)]), update_last_state=True)
    except TypeError:
        bias_model.update_history(b=b_full, update_last_state=True)

# --- 2) LEE dense path integrator (for plotting) ---
def integrate_lee_path(x0, t0, t1, step_dt, params):
    """
    Integrate LEE from t0 to t1 with step_dt and return the dense path.
    Returns:
      t_grid: (Ns,), X_grid: (Ns, n)
    """
    x = np.asarray(x0, float).reshape(-1)
    if t1 <= t0:
        return np.array([], float), np.zeros((0, x.size))

    step_dt = float(step_dt)                   # ensure numeric
    N = int(max(1, round((t1 - t0) / step_dt)))

    # FIX: dtype=float, not 'float' as the 3rd positional arg (which is 'step')
    t_grid = t0 + step_dt * np.arange(1, N + 1, dtype=float)

    X = np.zeros((N, x.size), float)
    tloc = t0
    for i in range(N):
        x = _rk4_step(LEE.time_derivative, tloc, x, step_dt, params)
        tloc += step_dt
        X[i] = x
    return t_grid, X


# ---------- helpers: strict interp & non-conv open-loop ----------
def _interp2d_strict(t_src, Ysrc, t_dst):
    t_src = np.asarray(t_src, float).reshape(-1)
    Ysrc  = np.asarray(Ysrc,  float)
    t_dst = np.asarray(t_dst, float).reshape(-1)
    # remove duplicate times to keep interp happy
    keep = np.ones_like(t_src, dtype=bool)
    keep[1:] = (np.diff(t_src) != 0.0)
    t_src_uniq = t_src[keep]
    Ysrc_uniq  = Ysrc[keep, ...]
    # column-wise interp
    out = np.empty((len(t_dst), Ysrc_uniq.shape[1]), float)
    for j in range(Ysrc_uniq.shape[1]):
        out[:, j] = np.interp(t_dst, t_src_uniq, Ysrc_uniq[:, j])
    return out

def simulate_nonconv_openloop_y(params_lee_nc, H, t_grid, x0_state=None, forcing=None):
    step_dt = float(params_lee_nc['dt'])
    t_grid  = np.asarray(t_grid, float).reshape(-1)
    dimX    = int(params_lee_nc['dimX'])
    n_base  = 2 * dimX + 1                           # <-- full physical state length
    H       = np.asarray(H, float)                   # must be (Nq, n_base)

    x = np.zeros(n_base, float) if x0_state is None else np.asarray(x0_state, float).reshape(-1)
    assert x.size == n_base, f"x0_state must have length {n_base}, got {x.size}"
    assert H.shape[1] == n_base, f"H must have {n_base} columns, got {H.shape[1]}"

    y_list = []
    t_prev = float(t_grid[0])

    for tk in t_grid:
        Nt = max(1, int(round((tk - t_prev) / step_dt))) if tk > t_prev else 1
        f_step = _make_multistep_filter(step_dt=step_dt, Nt=Nt,
                                        params=dict(params_lee_nc, forcing=forcing),
                                        t0=t_prev)
        x = f_step(x)                                 # advances base state only
        y_list.append((H @ x.reshape(-1, 1)).ravel()) # project with base H
        t_prev = tk

    return np.vstack(y_list)   # (len(t_grid), Nq)

import numpy as np


def build_A_from_state_ab(
    x_ext, dimX, x_s, D2X, dx, gamma, VarZin, Coeff_Ce_1,
    z1p_fix, z2p_fix, z1u_fix, z2u_fix
):
    """
    Build A using:
      - fixed impedances z1p_fix, z2p_fix, z1u_fix, z2u_fix
      - speed of sound c(x) = a + b x from the state tail [a,b]
    """
    x_ext = np.asarray(x_ext, float).reshape(-1)
    a, b = x_ext[-2:]   # only a,b are estimated

    # speed of sound profile from parameters:
    c = a + b * np.asarray(x_s, float)

    A = np.zeros((2*dimX+1, 2*dimX+1))

    # interior PDE part
    A[dimX:2*dimX, 0:dimX] = (1/gamma * np.tile(c, (dimX, 1))**2) * D2X
    A[0:dimX, 0:dimX]      = ZM
    A[0:dimX, dimX:2*dimX] = gamma*D2X
    A[dimX:2*dimX, dimX:2*dimX] = ZM

    # boundary rows
    A[0,:]        = 0.0
    A[dimX-1,:]   = 0.0
    A[0,0:2]      = c[0:2]*VarZin*Coeff_Ce_1/dx
    A[dimX-1,-1]  = -1.0

    # last row: impedance closure at outlet
    A[-1,dimX-2]   = z1u_fix * c[-2]**2 * Coeff_Ce_1[0,0]/dx
    A[-1,dimX-1]   = z1u_fix * c[-1]**2 * Coeff_Ce_1[0,1]/dx + z2p_fix
    A[-1,2*dimX-1] = - gamma * z2u_fix
    A[-1,-1]       = z1p_fix

    return A



def update_F_matrix_from_state(
    x_ext, dt, dimX, x_s, D2X, dx, gamma, VarZin, Coeff_Ce_1,
    z1p_fix, z2p_fix, z1u_fix, z2u_fix
):
    """
    Build the discrete-time transition matrix F ≈ I - dt * A_tot
    for the extended state [psi; a; b], with:
      - A built from fixed impedances (z*_fix)
      - a,b taken from the tail of x_ext.
    """
    x_ext = np.asarray(x_ext, float).reshape(-1)
    dim_x = 2*dimX + 1          # physical LEE state length
    n_ext = x_ext.size          # full extended state length (psi + a,b)

    # Sanity: we expect at least psi + 2 params
    assert n_ext >= dim_x + 2, f"Expected ≥{dim_x+2} extended dims, got {n_ext}"

    # Build continuous-time operator A using current a,b and fixed z's
    A = build_A_from_state_ab(
        x_ext=x_ext,
        dimX=dimX, x_s=x_s, D2X=D2X, dx=dx, gamma=gamma,
        VarZin=VarZin, Coeff_Ce_1=Coeff_Ce_1,
        z1p_fix=z1p_fix, z2p_fix=z2p_fix, z1u_fix=z1u_fix, z2u_fix=z2u_fix
    )

    # Embed A in the extended system (params a,b follow random walk → identity)
    A_tot = np.zeros((n_ext, n_ext))
    A_tot[0:dim_x, 0:dim_x] = A

    I = np.eye(n_ext)
    F = I - dt * A_tot          # first-order discretization of exp(-A dt)

    return F



def numerical_Phi(f_map, x, eps=1e-6):
    """
    Finite-difference Jacobian of the discrete map f_map(x) that returns (n,1).
    Uses forward differencing column-by-column. Returns (n,n).
    """
    x = np.asarray(x, float).reshape(-1)
    f0 = np.asarray(f_map(x), float).reshape(-1)     # f(x)
    n  = x.size
    Phi = np.zeros((n, n), float)
    for j in range(n):
        dx = np.zeros(n, float); dx[j] = eps
        fj = np.asarray(f_map(x + dx), float).reshape(-1)
        Phi[:, j] = (fj - f0) / eps
    return Phi



z_1p = 3.464
z_2p = 32.78
z_1u = 7.588
z_2u = -0.5931

def update_Phi_matrix(Phi, x):
    
    p = x[0:dimX]
        
    a = x[-2] 
    b = x[-1]
    
    c = a + b*x_s

    
    # Momentum equation    
    Phi[dimX:2*dimX,:] = np.zeros((dimX,dim_x))
    Phi[dimX:2*dimX,dimX:2*dimX] =  np.eye(dimX)
    Phi[dimX:2*dimX,0:dimX] = -C_me*np.tile(c,(dimX,1))**2 * D2X
    Phi[dimX:2*dimX,-2] = -2*C_me * c * D2X @ p
    Phi[dimX:2*dimX,-1] = -2*C_me * c * x_s * D2X @ p
    
    
    # BC inlet
    Phi[0,:] = np.zeros((1,dim_x))
    Phi[0,0] = 1 + C_inlet*c[0]
    Phi[0,1] = -C_inlet*c[1]
    Phi[0,-2] = -C_inlet*(-p[0] + p[1])
    Phi[0,-1] = -C_inlet*(-p[0]*x_s[0] + p[1]*x_s[0])
    
    
    
    # BC outlet
    Phi[2*dimX,:] = np.zeros((1,dim_x))
    Phi[2*dimX,dimX-2] = dt/dx* z_1u*c[-2]**2 
    Phi[2*dimX,dimX-1] = -dt/dx*z_1u*c[-1]**2 -dt*z_2p
    Phi[2*dimX,2*dimX-1] = dt*gamma*z_2u
    Phi[2*dimX,2*dimX] = 1 - dt*z_1p
    Phi[2*dimX,-2] = 2*dt/dx*z_1u*(p[dimX-2]*c[-2] - p[dimX-1]*c[-1])
    Phi[2*dimX,-1] = 2*dt/dx* z_1u*(p[dimX-2]*c[-2]*x_s[-2] - p[dimX-1]*c[-1]*x_s[-1])
              
           
    return Phi



# --- 5) LEE dynamics params for time_derivative (UNCHANGED) ---
params_lee = dict(
    A=LEE(convective=False, cfg=cfg_truth, forcing=forcing, Nq=Nq, mic_idx=mic_idx).A,
    dimX=dimX,
    dt=dt,
    t_grid=np.asarray(truth['t'], float),
    mic_idx=np.asarray(mic_idx, int),
    # forcing=forcing,
)

# -- one-step RK4 map that REBUILDS A FROM ITS ARGUMENT
def f_one_step_from_X(X, t0):
    X = np.asarray(X, float).reshape(-1)
    psi0, pars0 = X[:n_base], X[n_base:]

    # A depends on a,b in X, but uses FIXED impedances from cfg_truth
    A_here = build_A_from_state_ab(
        X, dimX, x_s, D2X, dx, gamma, VarZin, Coeff_Ce_1,
        z1p_fix=getattr(cfg_truth, 'z_1p'),
        z2p_fix=getattr(cfg_truth, 'z_2p'),
        z1u_fix=getattr(cfg_truth, 'z_1u'),
        z2u_fix=getattr(cfg_truth, 'z_2u'),
    )
    params_step = dict(params_lee, A=A_here)

    # advance ONLY the physical state by one base step with RK4
    f_step = _make_multistep_filter(step_dt=dt, Nt=1, params=params_step, t0=t0)
    psi1 = f_step(psi0)

    # parameters follow random walk (identity)
    return np.concatenate([psi1, pars0]).reshape(-1, 1)





# Boundary condition
Rin = 0         
VarZin = ((-Rin)+1)/((-Rin)-1)

L = 1
x,dx = np.linspace(0,L,dimX,retstep=True)
x_s = x

# Setup of the spatial discretization scheme (centered, 6th order of accuracy)
Coeff_Ce_1 = np.array([[-1,1]])
Coeff_Ce_2 = np.array([[-1/2,0,1/2]])
Coeff_Ce_4 = np.array([[1/12,-2/3,0,2/3,-1/12]])
Coeff_Ce_6 = np.array([[-1/60,3/20,-3/4,0,3/4,-3/20,1/60]])

# Setup of the matrix system of equations (primarily)
D2X = np.zeros((dimX,dimX))
ZM = np.zeros((dimX,dimX))

D2X[0,0:2] = Coeff_Ce_1/dx
D2X[1,0:3] = Coeff_Ce_2/dx
D2X[2,0:5] = Coeff_Ce_4/dx
D2X[3,0:7] = Coeff_Ce_6/dx
for i in range(4,dimX-3):
    D2X[i,i-3:i+4] = Coeff_Ce_6/dx

D2X[dimX-3,dimX-5:dimX] = Coeff_Ce_4/dx
D2X[dimX-2,dimX-3:dimX] = Coeff_Ce_2/dx
D2X[dimX-1,dimX-2:dimX] = Coeff_Ce_1/dx

gamma = 1.4 

C_me = dt/gamma
C_inlet = dt/dx*VarZin


def _project_params_inplace(xv):
    xv = np.asarray(xv, float)
    # optionally constrain a,b to a reasonable box
    xv[i_a] = np.clip(xv[i_a], -1.0,  10.0)
    xv[i_b] = np.clip(xv[i_b], -5.0,  5.0)
    return xv




