"""Independent KPI accounting and single-scenario evidence checks."""
from dataclasses import asdict
from hashlib import sha256
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from .network import Event, Network, arrivals, run, MODES
from .study import canonical, differences

PLAN = Path("audit-plan.json")
UNITS = {"served_pct":"percentage points","p05_mbps":"Mb/s per active UE-second",
         "low_ue_s":"UE s","missing_ue_s":"UE s","interruption_ue_s":"UE s",
         "handovers":"transitions","energy_wh":"Wh"}


def check(ok, message):
    if not ok:
        raise ValueError(message)


def number(x):
    return type(x) in (int,float) and math.isfinite(x)


def digest(raw: bytes) -> str:
    return sha256(raw).hexdigest()


def p05(values):
    ranked = sorted(values)
    frac,whole = math.modf((len(values)-1)*.05)
    i = int(whole)
    return ranked[i]*(1-frac)+ranked[min(i+1,len(ranked)-1)]*frac


def recount(rows: list[dict], net: Network) -> dict:
    """Independent scalar reduction. Does not call the simulator's metric code."""
    check(len(rows)==net.seconds,"Truncated timeline")
    total = served = energy = 0.
    missing = low = outage = switches = 0
    last = [-1]*net.users
    active = [[] for _ in last]
    for t,row in enumerate(rows):
        check(row["t"]==t and len(row["watts"])==3 and len(row["state"])==3,"Clock or cell count")
        allocated = [0.]*3
        for w in row["watts"]:
            check(number(w) and w>=0,"Invalid watts")
            energy += w/3600
        for i in range(net.users):
            d,v,c,q = (row[k][i] for k in ("demand","served","cell","sinr_db"))
            check(number(d) and number(v) and 0<=v<=d and c in (-1,0,1,2),"Invalid service")
            if c>=0:
                check(row["state"][c]==0 and d>0 and number(q),"Serving cell unavailable")
                allocated[c] += v
            else:
                check(v==0 and (not d or q is None),"Unattached service")
            if d>0:
                total += d
                served += v
                active[i].append(v)
                low += int(q is not None and q<0)
                missing += int(q is None)
                outage += int(v==0)
                switches += int(last[i]>=0 and c>=0 and last[i]!=c)
            last[i]=c
        check(max(allocated)<=net.capacity_mbps+1e-9,"Capacity violated")
    check(total>0,"No offered traffic")
    return dict(served_pct=100*served/total,served_mbit=served,offered_mbit=total,
                rejected_mbit=total-served,energy_wh=energy,low_ue_s=low,missing_ue_s=missing,
                handovers=switches,interruption_ue_s=outage,p05_mbps=p05(sum(active,[])),
                p05_user_mbps=p05([sum(x)/len(x) for x in active if x]))


def assess(base: dict, candidate: dict, limits: dict) -> list[str]:
    check(set(limits)==set(UNITS),"Unknown or absent limit")
    failed = []
    for key,limit in limits.items():
        x,y = base[key],candidate[key]
        check(all(number(v) and v>=0 for v in (x,y,limit)),"Invalid or missing KPI")
        if key=="served_pct":
            check(max(x,y)<=100+1e-8,"Percentage out of range")
        loss = x-y if key in {"served_pct","p05_mbps"} else y-x
        if loss>limit+1e-10:
            failed.append(key)
    return sorted(failed)


def compute(spec: dict, limits: dict) -> dict:
    net = Network(**spec["network"])
    check(all(type(x) is int for x in (net.seconds,net.users,net.wake_s,net.quiet_s)) and
          32<=net.seconds<=120 and 1<=net.users<=64 and spec["policy"] in MODES,"Invalid dimensions or policy")
    events = [Event(**e) for e in spec["events"]]
    for e in events:
        check(all(type(k) is int for k in (e.ue,e.start,e.duration)) and number(e.mbps),"Invalid event")
    rates = arrivals(events,net)
    power = np.asarray(spec["watts"],float)
    xy = np.asarray(spec["xy_m"],float)
    check(xy.shape==(*rates.shape,2) and np.isfinite(xy).all(),"Invalid trajectory")
    a,b = [run(power,rates,net,m) for m in ("always",spec["policy"])]
    delta,bad = differences(a["metrics"],b["metrics"],limits)
    return dict(baseline=a,candidate=b,delta=delta,failed=bad)


def document(spec: dict, limits: dict, result: dict) -> dict:
    return dict(schema="incident-1",plan_sha256=digest(PLAN.read_bytes()),scenario=spec,
                limits=limits,units=UNITS,result=result)


def verify(raw: bytes, expected: str) -> dict[str,Any]:
    check(digest(raw)==expected,"Missing independent digest or SHA-256 mismatch")
    doc = json.loads(raw)
    check(canonical(doc)==raw,"Expected canonical JSON")
    plan = json.loads(PLAN.read_bytes())
    check(doc["schema"]=="incident-1" and doc["plan_sha256"]==digest(PLAN.read_bytes()) and
          doc["limits"]==plan["max_loss"] and doc["units"]==UNITS,"Plan, units or threshold mismatch")
    s,r = doc["scenario"],doc["result"]
    net = Network(**s["network"])
    check(canonical(compute(s,doc["limits"]))==canonical(r),"Timeline or metrics do not reproduce")
    recalc = []
    for key in ("baseline","candidate"):
        independent = recount(r[key]["timeline"],net)
        check(all(math.isclose(v,r[key]["metrics"][k],abs_tol=1e-8,rel_tol=1e-10)
                  for k,v in independent.items()),"Independent accounting mismatch")
        recalc.append(independent)
    bad = assess(*recalc,doc["limits"])
    check(bad==r["failed"],"KPI decision mismatch")
    return dict(recommendation="REJECT" if bad else "APPROVE_FOR_LAB_REVIEW",
                scope="single offline scenario",failed=bad,sha256=expected)
