"""Cross-check alternating passes, then average the supported points in 10 mm cells."""
import math
from itertools import islice
from pathlib import Path
from tempfile import TemporaryDirectory

from scan_processing import rotated_rows


def _check(cancel):
    if cancel.is_set():
        raise InterruptedError("STOP")


def supported_rows(scan, cancel, batch=65536):
    """Bound memory independently of scan duration, including dense near returns.

    Partition each pass parity into half-metre X strips on disk. A query block
    checks every opposite strip intersecting its radius, including the seams.
    A point only needs one supporting sample in the opposite group.
    """
    import numpy as np
    from scipy.spatial import cKDTree

    def chunks(path):
        with path.open("rb") as src:
            while True:
                _check(cancel)
                rows = np.fromfile(src, dtype=np.float64, count=4*batch).reshape(-1,4)
                if not rows.size:
                    break
                yield rows

    counts = [0, 0]
    with TemporaryDirectory(dir=scan.path) as tmp:
        files = [{}, {}]
        rows = rotated_rows(scan, cancel, with_pass=True)
        while True:
            block = np.array(list(islice(rows, batch)), dtype=float)
            if not block.size:
                break
            passes = block[:,4].astype(np.int32)
            if np.any((passes<1) | (passes>scan.meta["passes"])):
                raise ValueError("Chybné číslo průjezdu")
            sections = np.floor(block[:,0]*2).astype(np.int64)
            for group in (0, 1):
                mask = (passes-1)%2 == group
                counts[group] += int(mask.sum())
                for key in np.unique(sections[mask]):
                    path = files[group].setdefault(key, Path(tmp)/f"{group}_{key}.bin")
                    with path.open("ab") as out:
                        block[mask & (sections==key),:4].tofile(out)
        if not min(counts):
            raise ValueError("Outdoor potřebuje body z obou skupin průjezdů.")
        supported = 0
        for group in (0, 1):
            for path in files[group].values():
                for block in chunks(path):
                    xyz = block[:,:3]
                    radius = np.maximum(.020, .015*np.linalg.norm(xyz,axis=1))
                    left = math.floor(2*np.min(xyz[:,0]-radius))
                    right = math.floor(2*np.max(xyz[:,0]+radius))
                    keep = np.zeros(len(block), dtype=bool)
                    for key in range(left,right+1):
                        ref = files[1-group].get(key)
                        if ref is None:
                            continue
                        for other in chunks(ref):
                            ids = np.flatnonzero(~keep & (xyz[:,0]+radius>=key/2)
                                                 & (xyz[:,0]-radius<=(key+1)/2))
                            if not ids.size:
                                break
                            tree = cKDTree(other[:,:3])
                            for start in range(0,len(ids),8192):
                                _check(cancel)
                                ix = ids[start:start+8192]
                                dist = tree.query(xyz[ix], distance_upper_bound=radius[ix].max()+1e-10)[0]
                                keep[ix] = dist<=radius[ix]
                    supported += int(keep.sum())
                    yield from block[keep].tolist()
        scan.meta["outdoor"] = dict(group_points=counts, supported_points=supported,
                                    min_radius_m=.020, relative_radius=.015,
                                    grouping="odd_even_turns" if scan.meta.get("one_way") else "odd_even_passes")

