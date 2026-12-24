"""Offline one-second fluid traffic model. All powers and timings are illustrative."""
from dataclasses import dataclass
import random
from typing import Literal

import numpy as np

from radiotwin.radio import NOISE, db

Mode = Literal["always", "fixed", "guarded"]
MODES = ("always","fixed","guarded")


@dataclass(frozen=True)
class Network:
    seconds: int
    users: int
    wake_s: int
    capacity_mbps: float
    bandwidth_mhz: float
    awake_w: float
    sleep_w: float
    waking_w: float
    service_w: float
    threshold_mbps: float
    quiet_s: int
    reserve_db: float

    def __post_init__(self):
        if not all(np.isfinite(x) for x in vars(self).values()) or min(vars(self).values())<0:
            raise ValueError("Finite nonnegative network settings required")
        if min(self.wake_s,self.quiet_s,self.capacity_mbps,self.bandwidth_mhz,self.users)<1 or self.seconds<32:
            raise ValueError("Invalid timing, capacity or population")


@dataclass(frozen=True)
class Event:
    ue: int
    start: int
    duration: int
    mbps: float


def traffic(seed: int, net: Network, shock: bool) -> list[Event]:
    rng = random.Random(seed)
    events = [Event(i,rng.randrange(6),rng.randint(6,14),rng.choice([.5,1.,3.]))
              for i in range(net.users)]
    events += [Event(i,rng.randrange(18,net.seconds-9),rng.randint(3,9),rng.choice([1.,2.,4.]))
               for i in range(net.users)]
    if shock:
        events += [Event(i,net.seconds//2,6,10.) for i in range(net.users)]
    return events


def arrivals(events: list[Event], net: Network) -> np.ndarray:
    rates = np.zeros((net.seconds,net.users))
    for e in events:
        stop = e.start+e.duration
        if not (0<=e.ue<net.users and 0<=e.start<stop<=net.seconds and
                np.isfinite(e.mbps) and e.mbps>0):
            raise ValueError("Invalid traffic event")
        rates[e.start:stop,e.ue] += e.mbps
    return rates


def link(power: np.ndarray, active: np.ndarray) -> np.ndarray:
    """Worst-case full power from every other ON or waking cell."""
    p = np.where(active,power,0.)
    other = np.stack([p[:,1]+p[:,2],p[:,0]+p[:,2],p[:,0]+p[:,1]],axis=1)
    return p/(NOISE+other)


def run(power: np.ndarray, rates: np.ndarray, net: Network, mode: Mode) -> dict:
    if mode not in MODES or power.shape!=(net.seconds,net.users,3) or rates.shape!=power.shape[:2]:
        raise ValueError("Unsupported policy or input dimensions")
    power = np.asarray(power,dtype=np.float64)
    if not np.isfinite(power).all() or (power<0).any() or not np.isfinite(rates).all() or (rates<0).any():
        raise ValueError("Invalid power or demand")
    # State 0 = ON, -1 = ASLEEP, positive = seconds of wake delay remaining.
    state = np.zeros(3,int)
    quiet = np.zeros(3,int)
    previous = np.zeros(3)
    old = np.full(net.users,-1)
    history = []
    for t,(p,demand) in enumerate(zip(power,rates)):
        busy = demand>0
        best = p.argmax(1)
        offered = np.bincount(best,weights=demand,minlength=3)
        forecast = offered + np.maximum(0.,offered-previous)*net.wake_s
        previous = offered
        quiet = np.where(offered>0,0,quiet+1)
        if mode!="always":
            need = offered>=net.threshold_mbps if mode=="fixed" else forecast>0
            if mode=="guarded" and forecast.sum()>.75*net.capacity_mbps:
                need[:] = True
            for c in (1,2):  # T1 is an always-on coverage anchor
                if state[c]==-1 and need[c]:
                    state[c] = net.wake_s
                elif state[c]==0 and not need[c]:
                    if mode=="guarded":
                        if quiet[c]<net.quiet_s:
                            continue
                        backup = state==0
                        backup[c] = False
                        q = np.where(backup,link(p,state!=-1),0.).max(1)
                        if (q[busy]<10**(net.reserve_db/10)).any():
                            continue
                    state[c] = -1
        ratio = np.where(state==0,link(p,state!=-1),0.)
        peak = ratio.max(1)
        cell = np.where(busy & (peak>0),ratio.argmax(1),-1)
        missing = busy & (cell<0)
        low = busy & (peak>0) & (peak<1)
        switches = (old>=0)&(cell>=0)&(cell!=old)
        old = cell
        served = np.zeros(net.users)
        utilization = np.zeros(3)
        for c in range(3):
            ids = cell==c
            if not ids.any():
                continue
            # Proportional airtime scaling, with both radio and backhaul limits.
            achievable = np.minimum(net.capacity_mbps,net.bandwidth_mhz*np.log2(1+peak[ids]))
            airtime = demand[ids]/achievable
            scale = max(1.,airtime.sum(),demand[ids].sum()/net.capacity_mbps)
            served[ids] = demand[ids]/scale
            utilization[c] = airtime.sum()/scale
        watts = np.where(state<0,net.sleep_w,np.where(state>0,net.waking_w,
                         net.awake_w+net.service_w*utilization))
        history.append(dict(t=t,state=state.tolist(),watts=watts.tolist(),cell=cell.tolist(),
            demand=demand.tolist(),served=served.tolist(),low=low.tolist(),missing=missing.tolist(),
            handover=switches.tolist(),sinr_db=[float(x) if np.isfinite(x) else None for x in db(peak)]))
        state = np.where(state>0,state-1,state)
    service = np.array([r["served"] for r in history])
    busy = rates>0
    # Each active UE has equal weight here, independent of its session duration.
    active = busy.sum(axis=0)
    means = service.sum(axis=0)[active>0]/active[active>0]
    def count(field):
        return int(np.sum([r[field] for r in history]))
    metrics = dict(offered_mbit=float(rates.sum()),served_mbit=float(service.sum()),
        rejected_mbit=float((rates-service).sum()),
        served_pct=float(100*service.sum()/rates.sum()) if busy.any() else None,
        p05_mbps=float(np.percentile(service[busy],5)) if busy.any() else None,
        p05_user_mbps=float(np.percentile(means,5)) if means.size else None,
        interruption_ue_s=int((busy&(service==0)).sum()),low_ue_s=count("low"),
        missing_ue_s=count("missing"),handovers=count("handover"),
        energy_wh=float(np.sum([r["watts"] for r in history])/3600))
    return dict(metrics=metrics,timeline=history)
