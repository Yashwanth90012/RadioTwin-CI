"""Build the v1 synthetic demo from scratch, without reading historical runs."""
from datetime import datetime, timezone
from importlib.metadata import distributions
import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from threadpoolctl import threadpool_limits

from radiotwin.__main__ import digest, dump, environment
from radiotwin.benchmark import evaluate, save
from radiotwin.ml import samples
from radiotwin.radio import db, scans, sinr
from radiotwin.regression import check
from synthetic import CITY, DEMO_SEED, TRAIN_SEED, POSITIONS, POWERS, SAMPLES, simulate, xml

ROOT = Path("demo-output")


def fit(power, config):
    chunks = [samples(scans(db(power)+30,axis),scans(db(sinr(power,load)),axis))
              for load in config["loads"] for axis in config["patterns"]]
    x,y = (np.concatenate(c) for c in zip(*chunks))
    return HistGradientBoostingClassifier(**config["model"]).fit(x,y)


def build(root=ROOT):
    import drjit as dr
    dr.set_thread_count(1)
    root.mkdir(exist_ok=False)
    datasets, maps = {}, {}
    seeds = {"train":TRAIN_SEED, "prism":DEMO_SEED}
    for name,seed in seeds.items():
        scene = root/f"{name}.xml"
        scene.write_text(xml(seed))
        power, overhead = simulate(seed)
        path = root/f"{name}.npz"
        np.savez_compressed(path,rss_watts=power,overhead=overhead)
        datasets[path.name] = digest(path)
        datasets[scene.name] = digest(scene)
        maps[name] = power
        print(json.dumps(dict(event="generated",layout=name,sha256=digest(path))),flush=True)
    metadata = dict(city=CITY,synthetic=True,positions=POSITIONS,powers_dbm=POWERS,frequency_hz=3.5e9,
                    seed=DEMO_SEED,samples=SAMPLES,overhead_cells=int(overhead.sum()))
    base = root/"dev"/"metrics.json"
    for run in ("dev","repeat","candidate"):
        start = datetime.now(timezone.utc).isoformat()
        out = root/run
        out.mkdir()
        config_file = Path("candidate.json" if run=="candidate" else "config.json")
        (out/"configuration.json").write_bytes(config_file.read_bytes())
        (out/"thresholds.json").write_bytes(Path("limits.json").read_bytes())
        config = json.loads((out/"configuration.json").read_text())
        model = fit(maps["train"],config)
        joblib.dump(model,out/"model.joblib")
        rows,scores = evaluate("prism",maps["prism"],model,config,out)
        save(out/"metrics",rows)
        save(out/"scores",scores)
        result = check(base,out/"metrics.json",out/"thresholds.json",out/"checks")
        hashes = {key+"_sha256":digest(out/filename) for key,filename in (
            ("model","model.joblib"),("configuration","configuration.json"),
            ("thresholds","thresholds.json"),("metrics","metrics.json"),("checks","checks.json"))}
        dump(out/"manifest.json",dict(schema=2,split="synthetic",run_id=run,baseline_id="dev",
             baseline_metrics_sha256=digest(base),dataset_sha256=datasets,started=start,
             environment=environment(),backend="llvm_ad_mono_polarized",config=config,
             packages={d.metadata["Name"]:d.version for d in distributions()},
             seeds=dict(geometry=seeds,ray_sampling=seeds,model=config["model"]["random_state"]),
             scenarios={"prism":dict(metadata=metadata,sha256=datasets["prism.npz"])},
             sources={str(p):digest(p) for p in [Path("demo.py"),Path("synthetic.py"),
                                                  *Path("radiotwin").glob("*.py")]},
             gate_exit=result,**hashes))
        if result and run!="candidate":
            raise RuntimeError(f"{run} consistency check failed")
        if run=="candidate" and not result:
            raise RuntimeError("The negative-control candidate did not fail. Inspect its checks.")


if __name__=="__main__":
    with threadpool_limits(limits=1):
        build()
