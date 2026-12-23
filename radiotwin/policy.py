import numpy as np

MODES = ("strongest", "hysteresis", "reactive", "sticky", "predictive")


def decide(r: np.ndarray, s: np.ndarray, risk: np.ndarray, mode: str,
           margin_db: float, dwell: int, switch_cost: float) -> np.ndarray:
    """Vectorize across independent tracks, maintaining causal state per track."""
    if mode not in MODES or dwell < 1 or switch_cost < 0 or margin_db < 0:
        raise ValueError("Invalid policy")
    n, steps, _ = r.shape
    rows = np.arange(n)
    out = np.full((n, steps), -1, int)
    cell = np.full(n, -1)
    pending = cell.copy()
    count = np.zeros(n, int)
    for t in range(steps):
        a, b, prob = r[:, t], s[:, t], risk[:, t]
        valid = np.isfinite(a) & np.isfinite(b)
        good = valid & (b >= 0)
        best = np.where(valid, a, -np.inf).argmax(1)
        quality = np.where(valid, b, -np.inf).argmax(1)
        attached = (cell >= 0) & valid[rows, cell]
        if mode == "strongest":
            cell = best
        elif mode in ("hysteresis", "reactive"):
            challenge = attached & (best != cell) & (a[rows, best]-a[rows, cell] > margin_db)
            count = np.where(challenge, np.where(best == pending, count+1, 1), 0)
            pending = np.where(challenge, best, -1)
            change = ~attached | (count >= dwell)
            cell = np.where(change, best, cell)
            if mode == "reactive":
                rescue = ~good[rows, cell] & good.any(1)
                cell = np.where(rescue, quality, cell)
                change |= rescue
            count[change], pending[change] = 0, -1
        else:
            stay = attached & good[rows, cell]
            fallback = np.where(stay, cell, quality)
            if mode == "predictive":
                known = np.all(~good | (np.isfinite(prob) & (prob >= 0) & (prob <= 1)), axis=1)
                choice = np.where(good, prob, np.inf).argmin(1)
                improve = prob[rows, cell] - prob[rows, choice] > switch_cost
                cell = np.where(stay & known & improve, choice, fallback)
            else:
                cell = fallback
        cell = np.where(valid.any(1), cell, -1)
        out[:, t] = cell
    return out


def metrics(c: np.ndarray, s: np.ndarray) -> dict:
    q = np.take_along_axis(s, c[..., None], axis=2)[..., 0]
    q[c < 0] = np.nan
    finite = q[np.isfinite(q)]
    a, b = c[:, :-1], c[:, 1:]
    ho = (a >= 0) & (b >= 0) & (a != b)
    return dict(steps=c.size, handovers=int(ho.sum()),
                reacquisitions=int(((a < 0) & (b >= 0)).sum()),
                low=int((finite < 0).sum()), missing=int(c.size-finite.size),
                p05_db=float(np.percentile(finite, 5)) if finite.size else None,
                pingpong=int((ho[:, :-1] & ho[:, 1:] & (c[:, :-2] == c[:, 2:])).sum()))
