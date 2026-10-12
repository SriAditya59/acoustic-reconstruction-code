"""Extract Victor's notebooks as plain files: code, text output, embedded figures.

    python references/code/extract_victor_notebooks.py <victor_root>

Reads (never writes) <victor_root>; writes references/victor_extracted/<notebook>/:
    cells/cell_NN.py       every code cell, in order
    outputs.txt            every text output (stream, execute_result, error), in cell order
    fig_cellNN_K.png       every embedded image/png output, at the resolution stored
    manifest.json          cell count, per-cell output sizes, sha256 of the notebook
Notebooks: the three his READ ME files name as the ones used, his two figure notebooks,
and the two that produced thesis sections 6.1 and 6.2 (identified by T_total, M and prior).

Also parses every a/b log into references/victor_extracted/victor_ab_trajectory.csv:
    source, section, filter, t, step, a, b
BaEKF logs print "Progress: .. (step k/K)" then "a = ..", "b = .." every 2500 steps
(t = k * dt, dt = T_total / (K - 1)); EKF logs print "a_s_kf: .." / "b_s_kf: .." at the
start of each simulation unit i (t = i, i = 0 .. T_total - 1). The values are as printed
(BaEKF: 4 decimals; EKF: full precision).
"""

import base64
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "references" / "victor_extracted"
NOTEBOOKS = {
    # folder name in victor_extracted : path inside his tree
    "numsol_get_exact_impedance_copy4": "numsol/get_exact_impedance copy 4.ipynb",
    "EKF_acoustic_forcing_c_param_copy": "EKF/acoustic_forcing_c_param copy.ipynb",
    "BaEKF_ab_acoustic_forcing_c_param_convective_test":
        "BaEKF/ab_acoustic_forcing_c_param_convective_test.ipynb",
    "BaEKF_plots": "BaEKF/plots.ipynb",
    "comparison_plot_comparison": "comparison/plot_comparison.ipynb",
    "EKF_acoustic_forcing_impedance_c_param": "EKF/acoustic_forcing_impedance_c_param.ipynb",
    "BaEKF_ab_acoustic_forcing_impedance_c_param_convective":
        "BaEKF/ab_acoustic_forcing_impedance_c_param_convective.ipynb",
}
# (extracted folder, thesis section, filter, T_total) for the a/b logs
LOGS = [
    ("EKF_acoustic_forcing_impedance_c_param", "6.1", "EKF", 50.0),
    ("BaEKF_ab_acoustic_forcing_impedance_c_param_convective", "6.2", "BaEKF", 25.0),
    ("EKF_acoustic_forcing_c_param_copy", "6.3", "EKF", 20.0),
    ("BaEKF_ab_acoustic_forcing_c_param_convective_test", "6.3", "BaEKF", 20.0),
]
NUM = r"(-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)"


def parse_log(name, section, filt, T):
    text = (OUT / name / "outputs.txt").read_text(encoding="utf-8")
    rows = []
    if filt == "BaEKF":
        K = None
        # the 6.2 log prints the four impedances between Progress and a
        pat = (r"Progress: [\d.]+% \(step (\d+)/(\d+)\) \|\s*\n"
               r"(?:z_.*\n)*"
               r"a +=\s*" + NUM + r",.*\n"
               r"b +=\s*" + NUM)
        for m in re.finditer(pat, text):
            k, K = int(m.group(1)), int(m.group(2))
            rows.append(dict(step=k, t=k * T / (K - 1), a=float(m.group(3)), b=float(m.group(4))))
    else:
        pat = r"a_s_kf: " + NUM + r".*\n" + r"b_s_kf: " + NUM
        for i, m in enumerate(re.finditer(pat, text)):
            rows.append(dict(step=None, t=float(i), a=float(m.group(1)), b=float(m.group(2))))
    return [dict(source=name, section=section, filter=filt, **r) for r in rows]


def text_of(o):
    if o["output_type"] == "stream":
        return "".join(o.get("text", ""))
    if o["output_type"] == "error":
        return "ERROR %s: %s\n%s" % (o.get("ename"), o.get("evalue"),
                                     "\n".join(o.get("traceback", [])))
    return "".join(o.get("data", {}).get("text/plain", ""))


def extract(src, dst):
    raw = src.read_bytes()
    nb = json.loads(raw.decode("utf-8"))
    (dst / "cells").mkdir(parents=True, exist_ok=True)
    lines, cells = [], []
    for i, c in enumerate(nb["cells"]):
        source = "".join(c["source"])
        rec = dict(index=i, type=c["cell_type"], src_chars=len(source),
                   execution_count=c.get("execution_count"), text_chars=0, pngs=[])
        if c["cell_type"] == "code":
            (dst / "cells" / ("cell_%02d.py" % i)).write_text(source, encoding="utf-8")
        else:
            (dst / "cells" / ("cell_%02d.md" % i)).write_text(source, encoding="utf-8")
        k = 0
        for o in c.get("outputs", []):
            t = text_of(o)
            if t:
                rec["text_chars"] += len(t)
                lines.append("===== cell %d (%s) =====\n%s" % (i, o["output_type"], t.rstrip("\n")))
            png = o.get("data", {}).get("image/png")
            if png:
                name = "fig_cell%02d_%d.png" % (i, k)
                (dst / name).write_bytes(base64.b64decode(png))
                rec["pngs"].append(name)
                k += 1
        cells.append(rec)
    (dst / "outputs.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    manifest = dict(source=str(src.relative_to(src.parents[1])).replace("\\", "/"),
                    sha256=hashlib.sha256(raw).hexdigest(), n_cells=len(cells),
                    n_png=sum(len(c["pngs"]) for c in cells),
                    text_chars=sum(c["text_chars"] for c in cells), cells=cells)
    (dst / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    vroot = Path(sys.argv[1]).resolve()
    for name, rel in NOTEBOOKS.items():
        m = extract(vroot / rel, OUT / name)
        print("%-52s cells %2d  png %2d  text %7d chars" % (name, m["n_cells"], m["n_png"],
                                                             m["text_chars"]))
    rows = [r for log in LOGS for r in parse_log(*log)]
    with open(OUT / "victor_ab_trajectory.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["source", "section", "filter", "t", "step", "a", "b"])
        w.writeheader()
        w.writerows(rows)
    for log in LOGS:
        sel = [r for r in rows if r["source"] == log[0]]
        print("trajectory %-50s %4d rows, t %s..%s, last a = %s, b = %s"
              % (log[0], len(sel), sel[0]["t"], sel[-1]["t"], sel[-1]["a"], sel[-1]["b"]))


if __name__ == "__main__":
    main()
