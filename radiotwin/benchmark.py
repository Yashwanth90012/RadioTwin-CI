import csv
import json
from pathlib import Path
from time import perf_counter_ns

import numpy as np
from sklearn.base import ClassifierMixin

from .ml import calibration, eligible, features
from .policy import MODES, decide, metrics
from .radio import db, scans, sinr


def save(path: Path, rows: list[dict]) -> None:
    path.with_suffix(".json").write_text(json.dumps(rows, indent=2, allow_nan=False))
    with path.with_suffix(".csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def evaluate(name: str, p: np.ndarray, model: ClassifierMixin, config: dict,
             out: Path) -> tuple[list[dict], list[dict]]:
    rows, scores = [], []
    for load in config["loads"]:
        grid = db(sinr(p, load))
        overlap = int(((grid >= 0).sum(0) >= 2).sum())
        if load == 1 and overlap:
            raise ValueError("Full load overlap")
        for pattern in config["patterns"]:
            key = dict(scenario=name, load=load, pattern=pattern)
            r, s = scans(db(p)+30, pattern), scans(grid, pattern)
            risk = np.full_like(r, np.nan)
            mask = eligible(r, s)
            x = features(r, s)[mask]
            latency = None
            if len(x):
                start = perf_counter_ns()
                prediction = model.predict_proba(x)[:, 1]
                latency = (perf_counter_ns()-start)/1e6
                risk[mask] = prediction
            keep = mask[:, :-1]
            y = ~(s[:, 1:][keep] >= 0)
            for estimator, prob in (("model", risk[:, :-1][keep]),
                                    ("persistence", (s[:, :-1][keep] < 0).astype(float))):
                scores.append(dict(**key, estimator=estimator, **calibration(y, prob)))
            choices = {}
            for mode in MODES:
                c = decide(r, s, risk, mode, **config["policy"])
                choices[mode] = c
                rows.append(dict(**key, policy=mode, overlap=overlap, **metrics(c, s),
                                 inference_batch_ms=latency if mode == "predictive" else None,
                                 forecasts=len(x) if mode == "predictive" else None))
            np.savez_compressed(out/f"{name}_{load}_{pattern}.npz", grid=grid, rss=db(p)+30,
                                sinr=s, risk=risk, **choices)
    return rows, scores
