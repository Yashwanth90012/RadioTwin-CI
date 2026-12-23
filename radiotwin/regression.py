import json
import math
from pathlib import Path

from .benchmark import save

KEY = ("scenario", "load", "pattern", "policy")


def compare(base: list[dict], candidate: list[dict], limits: dict) -> list[dict]:
    def index(rows):
        table = {tuple(r[k] for k in KEY): r for r in rows}
        if not table or len(table) != len(rows):
            raise ValueError("Empty or duplicate scenario/load/pattern/policy keys")
        return table
    left, right = index(base), index(candidate)
    if not limits or any(not math.isfinite(v) or v < 0 for v in limits.values()):
        raise ValueError("Expected nonnegative finite thresholds")
    checks = []
    for key in sorted(left.keys() | right.keys()):
        a, b = left.get(key), right.get(key)
        reasons = []
        if not a or not b:
            reasons.append("Missing baseline or candidate row")
        elif a["steps"] != b["steps"]:
            reasons.append("Different scan lengths")
        else:
            for metric, tolerance in limits.items():
                x, y = a.get(metric), b.get(metric)
                if x is None or y is None or not all(map(math.isfinite, (x, y))):
                    reasons.append(f"{metric} unavailable")
                elif (x-y if metric == "p05_db" else y-x) > tolerance:
                    reasons.append(f"{metric} {x:g} -> {y:g}, allowed degradation {tolerance:g}")
        checks.append(dict(zip(KEY, key), passed=not reasons, reason=" | ".join(reasons)))
    return checks


def check(base: Path, candidate: Path, limits: Path, out: Path) -> int:
    rows = compare(*(json.loads(p.read_text()) for p in (base, candidate, limits)))
    save(out, rows)
    failures = [r for r in rows if not r["passed"]]
    print(json.dumps(dict(event="regression", total=len(rows), failures=len(failures),
                          first=failures[:1])))
    return int(bool(failures))
