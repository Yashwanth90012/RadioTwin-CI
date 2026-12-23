import json
from pathlib import Path

import numpy as np

NOISE = 1.380649e-23 * 293 * 20e6
TRAIN = ("train_01", "train_02", "train_03")


def fspl(distance_m: float, frequency_hz: float) -> float:
    return float(20*np.log10(4*np.pi*distance_m*frequency_hz/299792458))


def sinr(power: np.ndarray, load: float, noise: float = NOISE) -> np.ndarray:
    p = np.asarray(power, dtype=np.float64)
    if not 0 <= load <= 1 or not np.isfinite(noise) or noise <= 0 or np.any(p < 0):
        raise ValueError("Check load, noise and received watts")
    other = np.stack([np.delete(p, i, axis=0).sum(axis=0) for i in range(len(p))])
    return p / (noise + load*other)


def db(x: np.ndarray) -> np.ndarray:
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(np.isfinite(x) & (x > 0), 10*np.log10(x), np.nan)


def read(path: Path, split: str) -> tuple[np.ndarray, dict]:
    from .simulation import layouts
    allowed = {"train": TRAIN, "dev": ("val_01", *layouts()), "test": ("test_01",)}
    if path.stem not in allowed[split]:
        raise ValueError(f"Forbidden {split} scenario {path}")
    with np.load(path, allow_pickle=False) as data:
        meta = json.loads(str(data["metadata"]))
        expected = "etoile" if split == "test" else "munich"
        if path.stem in layouts():
            expected = layouts()[path.stem].city
        if meta["city"] != expected:
            raise ValueError("Geometry split mismatch")
        centers = data["cell_centers"]
        p = data["rss_watts"].astype(float)
        if p.shape != (3, 50, 50) or centers.shape != (50, 50, 3):
            raise ValueError("Expected three 50x50 tower maps")
        for axis in (0, 1):
            if not np.allclose(np.linalg.norm(np.diff(centers, axis=axis), axis=-1), 4):
                raise ValueError("Nonadjacent grid samples")
        if "overhead" in data:
            meta["overhead_cells"] = int(data["overhead"].sum())
        return p, meta


def scans(grid: np.ndarray, pattern: str) -> np.ndarray:
    # Shape [scan, time, tower]. Reverse each track independently.
    if pattern not in ("rows", "columns"):
        raise ValueError(pattern)
    g = grid if pattern == "rows" else grid.swapaxes(1, 2)
    tracks = g.transpose(1, 2, 0)[:, 3:48]
    return np.concatenate([tracks, tracks[:, ::-1]])
