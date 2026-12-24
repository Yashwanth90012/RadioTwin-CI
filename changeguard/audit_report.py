"""Summarize an independently replayed CG-audit-01 study."""
import argparse
import csv
import json
from math import sqrt
from pathlib import Path

import numpy as np
from .audit import DEFAULT, inventory, locked
from .incident import check
from .study import table


def wilson(k,n):
    z = 1.95996398454
    m = k/n
    w = z*sqrt((m*(1-m)+z*z/(4*n))/n)
    return [round(100*(m+z*z/(2*n)+d)/(1+z*z/n),2) for d in (-w,w)]


def summarize(root: Path):
    rows = inventory(root)
    spec = locked(root)["search"]
    groups = {k:[r for r in rows if r["category"]==k] for k in ("control","panel","proposal","reduced")}
    with (root/"exit-codes.csv").open() as f:
        controls = list(csv.DictReader(f))
    check(len(controls)==len(groups["control"])==32 and
          {r["control"]:(int(r["expected"]),int(r["actual"])) for r in controls}==
          {r["name"]:(r["expected"],r["exit"]) for r in groups["control"]},"CLI verification incomplete")
    check(len(rows)==sum(map(len,groups.values())) and len(groups["panel"])==576 and
          len(groups["proposal"])==768 and all(r["exit"]<2 for r in rows if r["category"]!="control"),
          "Incomplete challenge")
    report = {"controls":{str(i):[sum(r["expected"]==str(i) and r["actual"]==str(j)
                     for r in controls) for j in range(3)] for i in range(3)}}
    panel = []
    for policy in ("fixed","guarded"):
        for load in ("all","sparse","dense","ramp","burst"):
            g = [r for r in groups["panel"] if r["policy"]==policy and load in ("all",r["load"])]
            panel.append(dict(policy=policy,load=load,n=len(g),reject=sum(r["exit"] for r in g),
                         **{k:round(float(np.mean([r["delta"][k] for r in g])),5) for k in g[0]["delta"]}))
    table(root/"panels.csv",panel)
    trial_rows = []
    vectors = {}
    for arm in ("random","guided"):
        arm_rows = [r for r in groups["proposal"] if r["arm"]==arm]
        stats = []
        for trial in range(spec["trials"]):
            g = [r for r in arm_rows if r["trial"]==trial]
            check(sorted(r["step"] for r in g)==list(range(1,spec["budget"]+1)),"Budget mismatch")
            first = min((r["step"] for r in g if r["hit"]),default=None)
            capped = first or spec["budget"]
            stats.append([int(bool(first)),capped])
            trial_rows.append(dict(arm=arm,trial=trial,seed=spec["first_seed"]+trial,
                        hits=sum(r["hit"] for r in g),first_pair=first,capped_pairs=capped))
        vectors[arm] = v = np.array(stats)
        n = int(v[:,0].sum())
        report[arm] = dict(discoveries=n,trials=len(v),wilson_pct=wilson(n,len(v)),
                     hits=sum(r["hit"] for r in arm_rows),evaluations=len(arm_rows),
                     capped_mean=float(v[:,1].mean()),median_if_hit=float(np.median(v[v[:,0]>0,1])) if n else None)
    table(root/"trials.csv",trial_rows)
    d = (vectors["guided"]-vectors["random"])*[100,1]
    rng = np.random.default_rng(spec["bootstrap_seed"])
    samples = d[rng.integers(len(d),size=(spec["resamples"],len(d)))].mean(1)
    report["guided_minus_random"] = {key:[round(float(x),3) for x in
         (d[:,i].mean(),*np.percentile(samples[:,i],[2.5,97.5]))] for i,key in enumerate(("pp","pairs"))}
    reduced = groups["reduced"]
    check(len(reduced)==sum(report[a]["discoveries"] for a in vectors),"Missing reduction")
    report["reduction"] = dict(cases=len(reduced),before=5*len(reduced),
               after=sum(r["events"] for r in reduced),deletion_tests=sum(r["tests"] for r in reduced))
    report["panels"] = panel
    (root/"summary.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(json.dumps({k:v for k,v in report.items() if k!="panels"},indent=2))


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,default=DEFAULT)
    summarize(parser.parse_args().out)
