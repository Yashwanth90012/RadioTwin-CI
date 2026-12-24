"""Versioned experiment inputs and paired comparisons."""
import csv
from dataclasses import asdict
import hashlib
import json
from pathlib import Path

import numpy as np

from synthetic import POSITIONS, POWERS, SAMPLES, simulate, xml
from .network import Event, MODES, Network, arrivals, run, traffic
from .streets import routes, validate

ROOT = Path("guard-output")
CONFIG = Path("guard.json")


def canonical(obj) -> bytes:
    return json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False).encode()


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def write(path: Path, obj) -> None:
    with path.open("xb") as f:
        f.write(canonical(obj))


def table(path: Path, rows: list[dict]) -> None:
    with path.open("x",newline="") as f:
        w = csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def frozen(root: Path) -> dict:
    manifest = json.loads((root/"manifest.json").read_bytes())
    if (sha(CONFIG.read_bytes())!=manifest["config_sha256"] or
            manifest["plan"]!=json.loads(CONFIG.read_bytes())):
        raise ValueError("Threshold plan changed. Use a fresh output directory.")
    for path,value in manifest["sources"].items():
        if sha(Path(path).read_bytes())!=value:
            raise ValueError(f"Source changed: {path}")
    return manifest["plan"]


def freeze(root: Path) -> None:
    import platform
    from importlib.metadata import version
    root.mkdir(parents=True,exist_ok=False)
    plan = json.loads(CONFIG.read_bytes())
    Network(**plan["network"])
    if not plan["max_loss"] or any(not np.isfinite(v) or v<0 for v in plan["max_loss"].values()):
        raise ValueError("Invalid thresholds")
    from datetime import datetime, timezone
    files = ["synthetic.py","radiotwin/radio.py",*["changeguard/"+f+".py" for f in
             ("network","streets","study","search","replay")]]
    write(root/"manifest.json",dict(schema=1,plan=plan,config_sha256=sha(CONFIG.read_bytes()),
          frozen=datetime.now(timezone.utc).isoformat(),python=platform.python_version(),
          sources={p:sha(Path(p).read_bytes()) for p in files},
          packages={k:version(k) for k in ("numpy","mitsuba","drjit","sionna-rt")},
          baseline="always",policies=MODES,backend="Sionna RT / LLVM CPU",status="OFFLINE_MODEL"))


def maps(root: Path, plan: dict) -> dict:
    import drjit as dr
    dr.set_thread_count(1)
    result = {}
    for seed in plan["geometry_seeds"]:
        p = root/f"map-{seed}.npz"
        stamp = p.with_suffix(".json")
        if not p.exists():
            power,overhead = simulate(seed)
            with p.open("xb") as handle:
                np.savez_compressed(handle,power=power,overhead=overhead)
            write(stamp,dict(geometry=seed,ray_seed=seed,sha256=sha(p.read_bytes()),
                  xml_sha256=sha(xml(seed).encode()),positions=POSITIONS,powers_dbm=POWERS,
                  samples_per_tx=SAMPLES,frequency_hz=3.5e9))
        meta = json.loads(stamp.read_bytes())
        if meta["geometry"]!=seed or sha(p.read_bytes())!=meta["sha256"]:
            raise ValueError("Map hash or seed mismatch")
        with np.load(p) as m:
            result[seed] = (m["power"],m["overhead"],meta)
    return result


def scenario(bank: dict, geometry: int, seed: int, net: Network) -> dict:
    path = routes(net.users,net.seconds,seed+100000,geometry)
    power,mask,meta = bank[geometry]
    x,y = ((path+98)//4).transpose(2,0,1)
    if mask[y,x].any():
        raise ValueError("Route intersects overhead mask")
    return dict(geometry=geometry,traffic_seed=seed,mobility_seed=seed+100000,
                map=meta,xy_m=path.tolist(),watts=power[:,y,x].transpose(1,2,0).tolist())


def differences(base: dict, candidate: dict, limits: dict) -> tuple[dict,list]:
    diff = {k:None if base[k] is None or v is None else v-base[k] for k,v in candidate.items()}
    failures = []
    for k,tolerance in sorted(limits.items()):
        d = diff[k]
        if d is None:
            continue
        loss = -d if k in ("served_pct","p05_mbps") else d
        if loss>tolerance+1e-10:
            failures.append(k)
    return diff,failures


def compare(s: dict, events: list[Event], plan: dict, candidate: str) -> dict:
    net = Network(**plan["network"])
    rates = arrivals(events,net)
    p = np.array(s["watts"])
    a,b = (run(p,rates,net,m) for m in ("always",candidate))
    delta,failed = differences(a["metrics"],b["metrics"],plan["max_loss"])
    return dict(baseline=a,candidate=b,delta=delta,failed=failed)


def benchmark(root: Path) -> None:
    plan = frozen(root)
    net = Network(**plan["network"])
    bank = maps(root,plan)
    results,records = [],[]
    for geometry in bank:
        for seed in plan["traffic_seeds"]:
            s = scenario(bank,geometry,seed,net)
            for shock in (False,True):
                events = traffic(seed,net,shock)
                rates = arrivals(events,net)
                policy_results = {m:run(np.array(s["watts"]),rates,net,m) for m in MODES}
                records.append(dict(scenario=s,events=[asdict(e) for e in events],shock=shock,
                                    policies=policy_results))
                for mode,r in policy_results.items():
                    _,bad = differences(policy_results["always"]["metrics"],r["metrics"],plan["max_loss"])
                    results.append(dict(geometry=geometry,traffic_seed=seed,shock=shock,policy=mode,
                                        **r["metrics"],failed="|".join(bad)))
    write(root/"panels.json",records)
    table(root/"benchmark.csv",results)
    for m in MODES:
        rows = [r for r in results if r["policy"]==m]
        print(json.dumps(dict(policy=m,panels=len(rows),failed=sum(bool(r["failed"]) for r in rows),
              **{k:float(np.mean([r[k] for r in rows])) for k in records[0]["policies"][m]["metrics"]})))
