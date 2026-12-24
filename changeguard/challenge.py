"""Held-out analytical microcell layouts. No access to study-1 maps or policies' future demand."""
from dataclasses import asdict
from itertools import product
import random

import numpy as np

from .incident import compute
from .network import Event


def layout(kind: str, seed: int, network: dict) -> dict:
    """Distinct site graphs with closed block routes and deterministic log-distance powers."""
    rng = random.Random(seed)
    sites = {"avenue":[(-144,0),(0,0),(144,0)],
             "triangle":[(-83,-52),(83,-52),(0,95)],
             "diagonal":[(-108,-100),(0,0),(110,98)]}[kind]
    sites = np.array([[x+rng.randint(-9,9),y+rng.randint(-9,9)] for x,y in sites])
    tracks = []
    for user in range(network["users"]):
        w = 10+user//3*6
        h = w if kind=="triangle" else w+4 if kind=="avenue" else w-3
        loop = [(x,-h) for x in range(-w,w,2)]+[(w,y) for y in range(-h,h,2)]
        loop += [(x,h) for x in range(w,-w,-2)]+[(-w,y) for y in range(h,-h,-2)]
        phase = rng.randrange(len(loop))
        tracks.append(sites[user%3]+np.array([loop[(t+phase)%len(loop)] for t in range(network["seconds"])]))
    xy = np.stack(tracks,axis=1)
    if not (np.abs(np.diff(xy,axis=0)).sum(-1)==2).all():
        raise ValueError("Broken synthetic route")
    separation = xy[:,:,None,:]-sites[None,None,:,:]
    distance = np.sqrt(18**2+(separation**2).sum(-1))
    watts = 1.e-9*(30/distance)**3.1
    return dict(topology=kind,geometry_seed=seed,sites_m=sites.tolist(),network=network,
                xy_m=xy.tolist(),watts=watts.tolist())


def workload(kind: str, seed: int) -> list[Event]:
    rng = random.Random(seed)
    if kind=="sparse":
        return [Event(i,rng.randrange(26),6,rng.uniform(.2,1.5)) for i in (0,4,8)]
    if kind=="dense":
        return [Event(i,0,40,rng.uniform(5.,13.)) for i in range(9)]
    if kind=="ramp":
        return [Event(i,5*j,5,(1+j if i%2 else 8-j)*rng.uniform(.3,1.2))
                for j in range(8) for i in range(9)]
    if kind=="burst":
        start = rng.randrange(11,29)
        return [Event(0,0,40,1.)]+[Event(i,start,5,rng.uniform(6.,16.)) for i in range(9)]
    raise ValueError(kind)


def scenario(scene, policy, events, **metadata):
    return dict(**scene,policy=policy,events=[asdict(e) for e in events],**metadata)


def panels(plan):
    c = plan["challenge"]
    for kind,g,profile in product(c["topologies"],c["geometry_seeds"],c["profiles"]):
        scene = layout(kind,g,{**plan["network"],**profile})
        for load,t,m in product(c["loads"],c["traffic_seeds"],c["candidates"]):
            yield scenario(scene,m,workload(load,t),load=load,traffic_seed=t)


def controls(plan):
    """Labels follow analytically isolated links, before running the simulator."""
    for seed in plan["controls"]["seeds"]:
        scene = layout("triangle",seed,plan["network"])
        for name,expected in plan["controls"]["expected"].items():
            power = np.zeros((40,9,3))
            power[:,0,1 if name in ("starvation","wake_loss") else 0] = 1.e-8
            mode = {"identity":"always","starvation":"fixed"}.get(name,"guarded")
            events = [] if name=="no_demand" else [Event(0,12,16,1.)]
            if name=="identity":
                power = np.asarray(scene["watts"])
                events = workload("burst",seed)
            yield name,expected,scenario({**scene,"watts":power.tolist()},mode,events,control=name)


def proposal(scene,trial,arm,step,prior,plan):
    spec = plan["search"]
    seed = (spec["first_seed"]+trial)*1000+step
    rng = random.Random(seed)
    bound = spec["gap_max"]
    gap = [rng.randint(0,bound) for _ in range(2)]
    if arm=="guided" and prior is not None and step%5:
        gap = prior.copy()
        index = rng.choice([i for i in (0,1) if gap[i]<bound] or [0,1])
        gap[index] = min(gap[index]+1,bound)
    # Independent changes to the early stop and late restart of the third session.
    end,start = 16-gap[0],16+gap[1]
    events = [Event(0,0,40,.5),Event(1,0,40,.5),Event(2,0,end,4.),
              Event(2,start,40-start,15.),Event(3,rng.randint(25,33),4,.25)]
    case = scenario(scene,spec["candidate"],events,trial=trial,proposal_seed=seed,gap=gap)
    result = compute(case,plan["max_loss"])
    score = sum(gap)-result["delta"]["served_pct"]
    return case,result,score


def minimize(case,plan):
    target = plan["search"]["target"]
    tests = 0
    while True:
        events = case["events"]
        for i in range(len(events)):
            subset = events[:i]+events[i+1:]
            if not subset:
                continue
            tests += 1
            smaller = {**case,"events":subset}
            result = compute(smaller,plan["max_loss"])
            if target in result["failed"]:
                case = smaller
                break
        else:
            return case,tests


def searches(plan):
    spec = plan["search"]
    for trial in range(spec["trials"]):
        scene = layout(plan["challenge"]["topologies"][trial%3],spec["first_seed"]+trial,
                       {**plan["network"],"quiet_s":spec["quiet_s"]})
        for arm in ("random","guided"):
            best,top = -float("inf"),None
            for step in range(1,spec["budget"]+1):
                case,result,score = proposal(scene,trial,arm,step,top,plan)
                if score>best:
                    best,top = score,case["gap"]
                yield trial,arm,step,case,result,score
