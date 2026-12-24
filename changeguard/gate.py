"""Offline recommendation. Exit 1 for a breach, 2 for insufficient evidence."""
import argparse
from itertools import product
import json
from pathlib import Path
from zipfile import BadZipFile

import numpy as np
import pandas as pd

from .study import ROOT,differences,frozen
from .assurance import check_manifest,validate_legacy


def verdict(data: pd.DataFrame, plan: dict, mode: str) -> tuple[int,int]:
    keys = ["geometry","traffic_seed","shock","policy"]
    rows = data.set_index(keys)
    expected = set(product(plan["geometry_seeds"],plan["traffic_seeds"],(False,True),
                           ("always","fixed","guarded")))
    if not rows.index.is_unique or set(rows.index)!=expected or not expected:
        raise ValueError("Incomplete benchmark. Approval withheld.")
    fields = list(plan["max_loss"])
    if not np.isfinite(rows[fields].to_numpy(dtype=float)).all():
        raise ValueError("Missing or invalid KPI. Approval withheld.")
    failures = 0
    for g,seed,shock in product(plan["geometry_seeds"],plan["traffic_seeds"],(False,True)):
        base = rows.loc[(g,seed,shock,"always")]
        cand = rows.loc[(g,seed,shock,mode)]
        _,bad = differences(base[fields].to_dict(),cand[fields].to_dict(),plan["max_loss"])
        if set(str(cand.failed).split("|") if pd.notna(cand.failed) else [])!=set(bad):
            raise ValueError("Gate decision disagrees with metrics. Approval withheld.")
        failures += bool(bad)
    return failures,len(rows)//3


def decide(root: Path,mode: str) -> dict:
    check_manifest(root)
    plan = frozen(root)
    failed,total = verdict(pd.read_csv(root/"benchmark.csv"),plan,mode)
    spec = plan["search"]
    rows = json.loads((root/mode/"attempts.json").read_bytes())
    expected = set(product(("guided","random"),range(spec["trials"]),range(1,spec["budget"]+1)))
    if len(rows)!=len(expected) or {(r["strategy"],r["trial"],r["step"]) for r in rows}!=expected:
        raise ValueError("Incomplete search")
    violations = 0
    for row in rows:
        delta = row["delta"]
        if not all(np.isfinite(delta[k]) for k in plan["max_loss"]):
            raise ValueError("Invalid search KPI")
        _,bad = differences({k:0 for k in delta},delta,plan["max_loss"])
        if bad!=row["failed"]:
            raise ValueError("Inconsistent search evidence")
        violations += bool(bad)
    validate_legacy(root,plan,mode,rows)
    return dict(policy=mode,failed_panels=failed,panels=total,failed_pairs=violations,
                pairs=len(rows),recommendation="REJECT" if failed or violations else "APPROVE_FOR_LAB_REVIEW")


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--policy",choices=("guarded","fixed"),default="guarded")
    parser.add_argument("--out",type=Path,default=ROOT)
    parser.add_argument("--incident",type=Path)
    parser.add_argument("--sha256",help="Independently retained SHA-256 of the incident")
    args = parser.parse_args()
    try:
        if args.incident:
            from .incident import verify
            result = verify(args.incident.read_bytes(),args.sha256)
        else:
            result = decide(args.out,args.policy)
    except (OSError,KeyError,ValueError,TypeError,IndexError,ArithmeticError,BadZipFile,StopIteration,EOFError) as exc:
        print(json.dumps(dict(recommendation="WITHHOLD",reason=str(exc))))
        raise SystemExit(2)
    print(json.dumps(result))
    raise SystemExit(int(result["recommendation"]=="REJECT"))
