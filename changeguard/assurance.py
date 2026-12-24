"""Verify study-1 evidence independently of its stored decisions. No file writes."""
from dataclasses import asdict
from itertools import product
import csv
import json
from pathlib import Path
import random
import statistics

import numpy as np
from synthetic import POSITIONS, POWERS, SAMPLES, xml
from .network import MODES, Network, arrivals, run, traffic
from .replay import read_bundle, replay
from .search import draw, mutate
from .study import CONFIG, canonical, compare, scenario, sha


def require(ok: bool, reason: str):
    if not ok:
        raise ValueError(reason)


def same(left, right, reason: str):
    require(canonical(left)==canonical(right),reason)


def load(path: Path):
    return json.loads(path.read_bytes())


def check_manifest(root: Path):
    manifest = load(root/"manifest.json")
    expected = {"synthetic.py","radiotwin/radio.py"} | {
        f"changeguard/{s}.py" for s in ("network","streets","study","search","replay")}
    require(set(manifest["sources"])==expected and manifest["schema"]==1 and
            manifest["baseline"]=="always" and manifest["policies"]==list(MODES) and
            manifest["config_sha256"]==sha(CONFIG.read_bytes()),"Invalid study manifest")
    return manifest


def validate_legacy(root: Path, plan: dict, mode: str, attempts: list[dict]):
    manifest = check_manifest(root)
    net = Network(**plan["network"])
    bank = {}
    for g in plan["geometry_seeds"]:
        path = root/f"map-{g}.npz"
        meta = load(path.with_suffix(".json"))
        same(meta,dict(geometry=g,ray_seed=g,sha256=sha(path.read_bytes()),
             xml_sha256=sha(xml(g).encode()),positions=POSITIONS,powers_dbm=POWERS,
             samples_per_tx=SAMPLES,frequency_hz=3.5e9),"Map identity mismatch")
        with np.load(path,allow_pickle=False) as z:
            p,h = z["power"],z["overhead"]
            require(p.shape==(3,50,50) and h.shape==(50,50) and np.isfinite(p).all()
                    and (p>=0).all() and p.any(),"Invalid map")
            bank[g] = p,h,meta
    with (root/"benchmark.csv").open() as file:
        metrics = {(int(r["geometry"]),int(r["traffic_seed"]),r["shock"],r["policy"]):r
                   for r in csv.DictReader(file)}
    cases = list(product(bank,plan["traffic_seeds"],(False,True)))
    panels = load(root/"panels.json")
    require(len(panels)==len(cases),"Missing paired benchmarks")
    for panel,(g,seed,shock) in zip(panels,cases):
        expected = scenario(bank,g,seed,net)
        events = traffic(seed,net,shock)
        same(panel["scenario"],expected,"Input mismatch")
        same(panel["events"],[asdict(e) for e in events],"Event mismatch")
        require(panel["shock"] is shock,"Traffic mismatch")
        for policy in MODES:
            r = run(np.array(expected["watts"]),arrivals(events,net),net,policy)
            same(panel["policies"][policy],r,"Benchmark does not replay")
            row = metrics[g,seed,str(shock),policy]
            require(all(float(row[k])==v for k,v in r["metrics"].items()),"Benchmark summary mismatch")
    spec = plan["search"]
    folder = root/mode
    records = iter(attempts)
    winner = None
    trials,summary = [],{}
    for trial in range(spec["trials"]):
        seed = spec["seed"]+trial
        g = plan["geometry_seeds"][trial%len(bank)]
        s = scenario(bank,g,seed,net)
        same(load(folder/f"input-{trial}.json"),s,"Search inputs changed")
        for strategy in ("random","guided"):
            top,score,first = None,-float("inf"),None
            for step in range(1,spec["budget"]+1):
                row = next(records)
                sample_seed = seed*10000+step
                rng = random.Random(sample_seed)
                events = mutate(top,rng,net) if strategy=="guided" and top and step%4 else draw(rng,net)
                pair = compare(s,events,plan,mode)
                d = pair["delta"]
                value = -d["served_pct"]-5*d["p05_mbps"]+d["interruption_ue_s"]
                same(row,dict(trial=trial,geometry=g,seed=seed,sample_seed=sample_seed,
                     strategy=strategy,step=step,score=value,failed=pair["failed"],
                     events=[asdict(e) for e in events],delta=d),"Search does not replay")
                if value>score:
                    top,score = events,value
                if pair["failed"]:
                    first = first or step
                    if winner is None or value>winner[0]:
                        winner = value,row,s
            trials.append(dict(strategy=strategy,trial=trial,seed=seed,geometry=g,budget=spec["budget"],
                               first_pair=first if first else "",found=first is not None))
    with (folder/"trials.csv").open() as file:
        same(list(csv.DictReader(file)),[{k:str(v) for k,v in row.items()} for row in trials],
             "Trial summary mismatch")
    for strategy in ("random","guided"):
        group = [t for t in trials if t["strategy"]==strategy]
        hits = [t["first_pair"] for t in group if t["found"]]
        summary[strategy] = dict(trials=len(group),discovery_rate=len(hits)/len(group),
            median_first_pair_if_found=statistics.median(hits) if hits else None,
            capped_mean_pairs=statistics.mean(t["first_pair"] or spec["budget"] for t in group),
            policy_runs=2*len(group)*spec["budget"],
            violating_pairs=sum(bool(r["failed"]) for r in attempts if r["strategy"]==strategy))
    same(load(folder/"summary.json"),summary,"Discovery summary mismatch")
    archive = folder/"replay.zip"
    if winner:
        replay(archive)
        obj = read_bundle(archive)
        same(obj["experiment"],manifest,"Experiment mismatch")
        same(obj["scenario"],winner[2],"Winner input mismatch")
        same(obj["original_events"],winner[1]["events"],"Winner events mismatch")
        require(obj["policies"]["candidate"]==mode and
                obj["provenance"]["target"]==winner[1]["failed"][0],"Winner policy mismatch")
    else:
        require(not archive.exists(),"Unexplained counterexample")
