"""Budgeted paired trials. Search over traffic only, with fixed street tracks per trial."""
from dataclasses import asdict, replace
import json
from pathlib import Path
import random
import statistics

from .network import Event,Network
from .replay import bundle
from .study import compare,frozen,maps,scenario,table,write


def draw(rng: random.Random,net: Network) -> list[Event]:
    result = []
    for _ in range(7):
        start = rng.randrange(net.seconds-3)
        result.append(Event(rng.randrange(net.users),start,
                      rng.randint(2,min(14,net.seconds-start)),rng.choice([.5,1.,2.,4.,8.])))
    return result


def mutate(previous: list[Event], rng: random.Random, net: Network) -> list[Event]:
    """Concentrate an arrival near a retained high-loss event and increase demand."""
    events = previous.copy()
    i,j = rng.sample(range(len(events)),2)
    start = max(0,min(net.seconds-3,events[j].start+rng.choice([-2,0,1])))
    events[i] = replace(events[i],start=start,duration=min(events[i].duration,net.seconds-start),
                        mbps=min(16.,events[i].mbps*2))
    return events


def reduce_events(s: dict, events: list[Event], plan: dict, mode: str, target: str):
    """Fixed-point single-event deletion. Hold geometry, all users and time fixed."""
    current,calls = events.copy(),0
    while current:
        for i in range(len(current)):
            subset = current[:i]+current[i+1:]
            calls += 1
            if subset and target in compare(s,subset,plan,mode)["failed"]:
                current = subset
                break
        else:
            break
    return current,calls


def search(root: Path,mode: str="guarded") -> None:
    plan = frozen(root)
    spec,net = plan["search"],Network(**plan["network"])
    bank = maps(root,plan)
    directory = root/mode
    directory.mkdir()
    rows,trial_rows = [],[]
    winner = None
    for trial in range(spec["trials"]):
        seed = spec["seed"]+trial
        geo = plan["geometry_seeds"][trial%len(bank)]
        s = scenario(bank,geo,seed,net)
        write(directory/f"input-{trial}.json",s)
        for strategy in ("random","guided"):
            best,best_value,first = None,-float("inf"),None
            for step in range(1,spec["budget"]+1):
                sample_seed = seed*10000+step
                rng = random.Random(sample_seed)
                events = (mutate(best,rng,net) if strategy=="guided" and best and step%4
                          else draw(rng,net))
                pair = compare(s,events,plan,mode)
                delta = pair["delta"]
                value = -delta["served_pct"] - 5*delta["p05_mbps"] + delta["interruption_ue_s"]
                if value>best_value:
                    best,best_value = events,value
                record = dict(trial=trial,geometry=geo,seed=seed,sample_seed=sample_seed,
                              strategy=strategy,step=step,score=value,failed=pair["failed"])
                rows.append(dict(**record,events=[asdict(e) for e in events],delta=delta))
                if pair["failed"]:
                    if first is None:
                        first = step
                    if winner is None or value>winner[0]:
                        winner = (value,record,s,events)
            trial_rows.append(dict(strategy=strategy,trial=trial,seed=seed,geometry=geo,
                                   budget=spec["budget"],first_pair=first,found=first is not None))
    write(directory/"attempts.json",rows)
    table(directory/"trials.csv",trial_rows)
    summary = {}
    for strategy in ("random","guided"):
        trials = [r for r in trial_rows if r["strategy"]==strategy]
        hits = [r["first_pair"] for r in trials if r["found"]]
        summary[strategy] = dict(trials=len(trials),discovery_rate=len(hits)/len(trials),
            median_first_pair_if_found=statistics.median(hits) if hits else None,
            capped_mean_pairs=statistics.mean(r["first_pair"] or spec["budget"] for r in trials),
            policy_runs=2*len(trials)*spec["budget"],
            violating_pairs=sum(bool(r["failed"]) for r in rows if r["strategy"]==strategy))
    write(directory/"summary.json",summary)
    print(json.dumps(summary))
    if winner:
        _,record,s,events = winner
        target = record["failed"][0]
        reduced,calls = reduce_events(s,events,plan,mode,target)
        provenance = dict(**record,target=target,removal_tests=calls,
                          minimality="single-event deletion for named KPI only")
        bundle(directory/"replay.zip",s,events,reduced,mode,
               json.loads((root/"manifest.json").read_bytes()),provenance)
        print(json.dumps(dict(**provenance,original=len(events),reduced=len(reduced))))
