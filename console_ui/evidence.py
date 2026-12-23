"""Read-only evidence joins. No training or raw holdout access."""
import json
from pathlib import Path
import math

KEY = ("scenario","load","pattern","policy")
LABELS = {"handovers":"Handovers", "low":"Low SINR", "missing":"Missing",
          "p05_db":"P5 SINR (dB)", "pingpong":"Ping-pongs", "reacquisitions":"Reacquisitions",
          "overlap":"Overlap cells"}


def read(path: Path):
    return json.loads(path.read_text())


def index(rows):
    result = {tuple(r[k] for k in KEY):r for r in rows}
    if not result or len(result)!=len(rows):
        raise ValueError("Empty or duplicate evidence keys")
    return result


def status(folder):
    path = folder/"checks.json"
    if not path.exists():
        return "No gate", 0, 0
    rows = index(read(path))
    if any(type(r["passed"]) is not bool for r in rows.values()):
        raise ValueError("Invalid gate flags")
    failures = sum(not r["passed"] for r in rows.values())
    return "FAIL" if failures else "PASS", failures, len(rows)


def audit(base, candidate, limits):
    a, b = [index(read(p/"metrics.json")) for p in (base,candidate)]
    checks = index(read(candidate/"checks.json"))
    if not limits or any(not math.isfinite(v) or v<0 for v in limits.values()):
        raise ValueError("Invalid current limits")
    if set(a)!=set(b) or set(b)!=set(checks):
        raise ValueError("Comparison keys differ. Inspect the original check downloads.")
    rows = {}
    for key, saved in checks.items():
        detail = []
        for field, budget in limits.items():
            x,y = a[key].get(field), b[key].get(field)
            delta = None if x is None or y is None else y-x
            passed = (delta is not None and math.isfinite(delta)
                      and (delta if field!="p05_db" else -delta)<=budget)
            detail.append({"Metric":LABELS.get(field,field),"Baseline":x,"Candidate":y,
                           "Δ":delta,"Allowed loss":budget,"Result":"PASS" if passed else "FAIL"})
        passed = a[key]["steps"]==b[key]["steps"] and all(r["Result"]=="PASS" for r in detail)
        if passed!=saved["passed"]:
            raise ValueError("Current limits or metrics disagree with saved checks. Inspect original evidence.")
        rows[key] = detail
    return rows
