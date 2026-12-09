"""Run any script of the repository with c^2 outside the gradient (Eq. 2.4).

    python acoustic_solver_outside/runs/with_outside.py parameter_ekf/runs/run_ekf.py --mach 0.15 ...

The script is executed as it is. Only the solver module it imports is replaced by
acoustic_solver_outside/src/acoustic_solver_variable_c_mach.py, so the truth, the filter's
forecast model and every ESN training duct use the outside form.
"""
import importlib.util
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

NAME = "acoustic_solver.src.acoustic_solver_variable_c_mach"


def install():
    spec = importlib.util.spec_from_file_location(
        NAME, ROOT / "acoustic_solver_outside" / "src" / "acoustic_solver_variable_c_mach.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[NAME] = mod
    spec.loader.exec_module(mod)
    if mod.MachConfig().c2_placement != "outside":
        raise RuntimeError("the outside solver did not load")
    return mod


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    install()
    script = ROOT / sys.argv[1]
    sys.argv = [str(script)] + sys.argv[2:]
    runpy.run_path(str(script), run_name="__main__")
