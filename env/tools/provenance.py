"""PROVENANCE.json for an output directory: which code, which command, when.

    from env.tools.provenance import git_state, write_provenance
    git0 = git_state()                     # at launch: the code that ran
    ...
    write_provenance(outdir, sys.argv, t_start=t0, git=git0)

A result directory without PROVENANCE.json is not citable in the thesis.
"""

import datetime
import json
import platform
import socket
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]


def _git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True,
                          text=True, check=True).stdout.strip()


def git_state():
    """HEAD sha and whether tracked files differ from it (untracked ignored)."""
    sha = _git("rev-parse", "HEAD")
    dirty = bool(_git("status", "--porcelain", "--untracked-files=no"))
    return sha, dirty


def repo_relative(arg):
    """An argument that is an absolute path inside the repository, made relative to its root
    ('/'-separated); any other argument unchanged."""
    p = Path(arg)
    if not p.is_absolute():
        return arg
    try:
        return p.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return arg


def write_provenance(outdir, argv, t_start=None, extra=None, git=None,
                     name="PROVENANCE.json"):
    """Write outdir/PROVENANCE.json. argv is sys.argv of the producing run;
    t_start (time.time() at launch) gives the wall time; git is git_state()
    taken at launch (default: now, which is wrong if the tree changed since). Paths inside
    the repository are stored relative to its root."""
    sha, dirty = git_state() if git is None else git
    argv = [repo_relative(a) for a in argv]
    prov = dict(git_sha=sha, git_dirty=dirty,
                command=" ".join([Path(sys.executable).name] + list(argv)),
                argv=list(argv),
                utc=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                python=platform.python_version(), numpy=np.__version__,
                hostname=socket.gethostname(),
                wall_seconds=None if t_start is None else round(time.time() - t_start, 2))
    if extra:
        prov.update(extra)
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / name).write_text(json.dumps(prov, indent=2))
    return prov
