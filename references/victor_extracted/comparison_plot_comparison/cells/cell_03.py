# ============================================================
# Cell 3: Helper for numeric sorting of files
# ============================================================

import re   # for numeric sorting of filenames

def numeric_key(path: Path) -> int:
    """
    Extract the first integer from the filename and use it for numeric sorting.
    Example: num_P_1.npz, num_P_10.npz -> 1, 10
    """
    m = re.search(r"(\d+)", path.stem)
    return int(m.group(1)) if m else 0
