"""One-second track samples on connected 4 m edges within Prism's streets."""
import random

import numpy as np

from synthetic import boxes

ROADS = (-70, -34, 2, 38, 74)


def validate(path: np.ndarray, geometry: int) -> None:
    """Reject any obstacle crossing or simultaneous separation below 1 metre."""
    if path.ndim != 3 or path.shape[2]!=2 or len(path)<2 or not path.shape[1]:
        raise ValueError("Expected time × UE × xy")
    if not np.isfinite(path).all() or not np.isin(path,np.arange(-70,75,4)).all():
        raise ValueError("Point outside road grid")
    delta = np.diff(path,axis=0)
    if not (np.abs(delta).sum(-1)==4).all():
        raise ValueError("Invalid speed")
    fixed = (delta==0)&np.isin(path[:-1],ROADS)
    if not fixed.any(-1).all():
        raise ValueError("Edge is not street connected")
    lo,hi = np.minimum(path[:-1],path[1:]),np.maximum(path[:-1],path[1:])
    for x,y,z,w,d,h in boxes(geometry):
        if z-h/2 <= 1.5 <= z+h/2:
            hit = (hi >= [x-w/2,y-d/2]) & (lo <= [x+w/2,y+d/2])
            if hit.all(-1).any():
                raise ValueError("Building intersection")
    i,j = np.triu_indices(path.shape[1],1)
    sep = path[:-1,i]-path[:-1,j]
    speed = delta[:,i]-delta[:,j]
    tau = np.clip(-(sep*speed).sum(-1)/np.maximum((speed**2).sum(-1),1),0,1)
    if (((sep+tau[...,None]*speed)**2).sum(-1)<1).any():
        raise ValueError("UE collision")


def routes(n: int, seconds: int, seed: int, geometry: int) -> np.ndarray:
    rng = random.Random(seed)
    tracks = []
    for _ in range(n):
        for attempt in range(500):
            xy = (rng.choice(ROADS),rng.choice(ROADS))
            points = [xy]
            while len(points)<seconds:
                x,y = points[-1]
                options = [(x+dx,y+dy) for dx,dy in ((36,0),(-36,0),(0,36),(0,-36))
                           if x+dx in ROADS and y+dy in ROADS and (x+dx,y+dy)!=xy]
                xy = (x,y)
                a,b = rng.choice(options)
                points.extend((x+k*(a-x)//9,y+k*(b-y)//9) for k in range(1,10))
            trial = np.array(points[:seconds])
            # Reject simultaneous collisions before validating the full network.
            if tracks:
                offset = np.array(tracks)-trial
                if (offset==0).all(-1).any() or ((offset[:,1:]+offset[:,:-1])==0).all(-1).any():
                    continue
            tracks.append(trial)
            break
        else:
            raise ValueError("Unable to find collision-free routes")
    path = np.stack(tracks,axis=1)
    validate(path,geometry)
    return path
