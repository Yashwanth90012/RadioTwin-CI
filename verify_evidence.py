"""Offline integration audit of real ChangeGuard runs. No map regeneration."""
import csv
import json
from pathlib import Path
import random
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
from changeguard.network import Event,Network,arrivals,run
from changeguard.gate import decide
from changeguard.search import draw,mutate
from changeguard.study import ROOT,compare,frozen,sha
from changeguard.streets import validate


def check(condition,detail):
    if not condition:
        raise ValueError(detail)


def main():
    plan = frozen(ROOT)
    net = Network(**plan["network"])
    spec = plan["search"]
    panels = json.loads((ROOT/"panels.json").read_text())
    check(len(panels)==len(plan["geometry_seeds"])*len(plan["traffic_seeds"])*2,"Panel count")
    for panel in panels:
        s = panel["scenario"]
        path = np.asarray(s["xy_m"])
        validate(path,s["geometry"])
        x,y = ((path+98)//4).transpose(2,0,1)
        file = ROOT/("map-%d.npz"%s["geometry"])
        check(sha(file.read_bytes())==s["map"]["sha256"],"Map changed")
        with np.load(file) as radio:
            check(not radio["overhead"][y,x].any(),"Occupancy mismatch")
            np.testing.assert_array_equal(radio["power"][:,y,x].transpose(1,2,0),s["watts"])
        rates = arrivals([Event(**e) for e in panel["events"]],net)
        for policy,expected in panel["policies"].items():
            check(run(np.array(s["watts"]),rates,net,policy)==expected,"Benchmark mismatch")
    print(f"Replayed {len(panels)} paired benchmark panels")
    for mode in ("guarded","fixed"):
        folder = ROOT/mode
        decision = decide(ROOT,mode)
        if decision["failed_pairs"] and not (folder/"replay.zip").is_file():
            raise ValueError("Missing counterexample bundle")
        print(json.dumps(decision))
        attempts = json.loads((folder/"attempts.json").read_bytes())
        check(len(attempts)==2*spec["budget"]*spec["trials"],"Wrong search budget")
        with (folder/"trials.csv").open() as f:
            trials = list(csv.DictReader(f))
        for trial in range(spec["trials"]):
            s = json.loads((folder/f"input-{trial}.json").read_bytes())
            for strategy in ("guided","random"):
                cases = [r for r in attempts if r["trial"]==trial and r["strategy"]==strategy]
                check([r["step"] for r in cases]==list(range(1,spec["budget"]+1)),"Step gap")
                best,score = None,-float("inf")
                for case in cases:
                    rng = random.Random(case["sample_seed"])
                    events = mutate(best,rng,net) if strategy=="guided" and best and case["step"]%4 else draw(rng,net)
                    check(events==[Event(**e) for e in case["events"]],"Mutation mismatch")
                    pair = compare(s,events,plan,mode)
                    check(pair["delta"]==case["delta"] and pair["failed"]==case["failed"],"Search mismatch")
                    if case["score"]>score:
                        best,score = events,case["score"]
                first = next((str(r["step"]) for r in cases if r["failed"]),"")
                check([r["first_pair"] for r in trials if int(r["trial"])==trial and r["strategy"]==strategy]==[first],
                      "Discovery mismatch")
        print(f"Replayed {len(attempts)} search pairs for {mode}")
        if (folder/"replay.zip").exists():
            with TemporaryDirectory() as tmp:
                dst = Path(tmp)
                for package in ("radiotwin","changeguard"):
                    (dst/package).mkdir()
                    for p in Path(package).glob("*.py"):
                        shutil.copy(p,dst/package)
                shutil.copy("synthetic.py",dst)
                shutil.copy(folder/"replay.zip",dst)
                subprocess.run([sys.executable,"-m","changeguard","replay","--bundle","replay.zip"],
                               cwd=dst,check=True)


if __name__=="__main__":
    main()
