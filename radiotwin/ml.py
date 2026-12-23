from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import average_precision_score

from .radio import TRAIN, db, read, scans, sinr


def features(r: np.ndarray, s: np.ndarray) -> np.ndarray:
    """[scan,t,tower,12] using only measurements up to and including t."""
    def history(a):
        padded = np.pad(a, ((0, 0), (3, 0), (0, 0)), constant_values=np.nan)
        return np.lib.stride_tricks.sliding_window_view(padded, 4, axis=1)

    def others(a):
        # Match historical notebook's sort of -inf before mapping it to NaN.
        a = np.where(np.isfinite(a), a, -np.inf)
        return np.stack([np.sort(np.delete(a, i, axis=2), axis=2)
                         for i in range(a.shape[2])], axis=2)
    x = np.concatenate([history(r), history(s), others(r), others(s)], axis=-1)
    return np.where(np.isfinite(x), x, np.nan)


def eligible(r: np.ndarray, s: np.ndarray) -> np.ndarray:
    mask = np.isfinite(r) & np.isfinite(s)
    mask[:, :3] = False
    return mask


def samples(r: np.ndarray, s: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    mask = eligible(r, s)[:, :-1]
    return features(r, s)[:, :-1][mask], ~(s[:, 1:][mask] >= 0)


def train(config: dict) -> HistGradientBoostingClassifier:
    chunks = []
    for name in TRAIN:
        p, _ = read(Path(f"data/scenarios/{name}.npz"), "train")
        for load in config["loads"]:
            for pattern in config["patterns"]:
                chunks.append(samples(scans(db(p)+30, pattern), scans(db(sinr(p, load)), pattern)))
    x, y = (np.concatenate(a) for a in zip(*chunks))
    return HistGradientBoostingClassifier(**config["model"]).fit(x, y)


def calibration(y: np.ndarray, prob: np.ndarray) -> dict:
    if not len(y):
        return dict(n=0, brier=None, ap=None, ece=None, reliability=[])
    bins = np.minimum((prob*10).astype(int), 9)
    table = []
    for i in np.unique(bins):
        m = bins == i
        table.append(dict(bin=int(i), n=int(m.sum()), forecast=float(prob[m].mean()),
                          observed=float(y[m].mean())))
    return dict(n=len(y), brier=float(np.mean((prob-y)**2)),
                ap=float(average_precision_score(y, prob)) if y.any() else None,
                ece=sum(b["n"]*abs(b["forecast"]-b["observed"]) for b in table)/len(y),
                reliability=table)
