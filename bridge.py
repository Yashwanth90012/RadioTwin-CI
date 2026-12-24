"""Exploratory aggregate calibration. Never changes synthetic policy decisions."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression

from changeguard.network import Network, run
from measured.source import ROOT, PINS, require, sha
from measured.traces import energy

PLAN = json.loads(Path("bridge-plan.json").read_bytes())
OUT = Path("rc-output/aggregate")
CONFIG = json.loads(Path("guard.json").read_bytes())["network"]


def measured_identity():
    root = ROOT/"study"
    manifest = (root/"manifest.json").read_bytes()
    m = json.loads(manifest)
    require(m["sources"]==PINS and m["schema"]=="observational-1","Publisher inventory changed")
    # Python patch level and unrelated mobility plots may differ across machines.
    # Independently pin the original archive, parser and energy projection.
    require(m["raw_sha256"]["Dataset_01.zip"]==next(x["sha256"] for x in PINS["energy"]["files"]
            if x["filename"]=="Dataset_01.zip") and
            m["code"]["traces.py"]=="b26c84522d538b1545a8ab0e0e9462b5d2e6a28e93ed938458615f1881852873" and
            m["outputs"]["energy.parquet"]=="6df96eb4dc3ea787ea7357a530a344dff5e681c94097af527d3aa0d75bac16fe",
            "Unreviewed energy data or parser")
    for file,pin in m["code"].items():
        require(Path(file).name==file and file.endswith(".py"),"Invalid source path")
        require(sha((Path("measured")/file).read_bytes())==pin,"Measured parser changed")
    for path,pin in [(ROOT/"Dataset_01.zip",m["raw_sha256"]["Dataset_01.zip"]),
                     (root/"energy.parquet",m["outputs"]["energy.parquet"])]:
        require(sha(path.read_bytes())==pin,"Energy evidence changed")
    return m


def inputs():
    return {k:sha(Path(k).read_bytes()) for k in ("bridge-plan.json","bridge.py","guard.json",
             "changeguard/network.py","radiotwin/radio.py","measured/sources.json")}


def fit(d):
    require(len(d)>0 and set(d.split)=={"train"} and d.sectors.eq(3).all(),"Training scope violation")
    return IsotonicRegression(out_of_bounds="clip").fit(d.load_mb,d.observed)


def band(error):
    return float(np.quantile(error,PLAN["target"],method="higher"))


def calibrate(train,cal):
    require(set(cal.split)=={"cal"} and cal.sectors.eq(3).all() and
            train.time.max()<cal.time.min(),"Calibration leakage or missing calibration")
    model = fit(train)
    residual = abs(model.predict(cal.load_mb)-cal.observed)
    by_site = residual.groupby(cal.group).apply(band)
    loo = {}
    for site,d in train.groupby("group"):
        refit = fit(train[train.group!=site])
        loo[site] = band(abs(refit.predict(d.load_mb)-d.observed))
    radii = dict(pooled=band(residual),worst_site=float(by_site.max()),
                 transfer_guard=float(max(by_site.max(),max(loo.values()))))
    support = train.groupby((train.load_mb//PLAN["support_bin_mb"]).astype(int)).group.nunique()
    return dict(x=model.X_thresholds_.tolist(),y=model.y_thresholds_.tolist(),
                calibration_counts=cal.group.value_counts().to_dict(),radii=radii,
                site_p90=by_site.to_dict(),loo_p90=loo,
                support={str(k):int(v) for k,v in support.items()})


def reasons(model: dict,site: str,mb: float,minutes=15,sectors=3):
    why = []
    if minutes!=15 or sectors!=3:
        why.append("Requires three sector radios plus Baseband 02 over 15 minutes")
    counts = model["calibration_counts"]
    if sum(n>=PLAN["min_ticks"] for n in counts.values())<PLAN["min_calibration_sites"]:
        why.append("Too few calibration stations with a full day of samples")
    if counts.get(site,0)<PLAN["min_ticks"]:
        why.append("No adequate calibration history for this station")
    if not np.isfinite(mb) or not model["x"][0]<=mb<=model["x"][-1]:
        why.append("Load outside training range")
    elif model["support"].get(str(int(mb//PLAN["support_bin_mb"])),0)<PLAN["min_local_stations"]:
        why.append("Fewer than five training stations in this load bin")
    return why


def illustrative(mb):
    """All-on reference only. Ideal balanced traffic, one three-cell system."""
    fraction = np.minimum(1,np.asarray(mb)*8/(900*3*CONFIG["capacity_mbps"]))
    return 3*.25*(CONFIG["awake_w"]+fraction*CONFIG["service_w"])


def simulate(model):
    """Run complete 900-tick synthetic windows. No extrapolation from short replays."""
    net = Network(**{**CONFIG,"seconds":900,"users":9})
    p = np.full((900,9,3),1e-13)
    p[:,np.arange(9),np.arange(9)%3] = 1e-8
    rows = []
    for rate in PLAN["synthetic_per_user_mbps"]:
        r = run(p,np.full((900,9),float(rate)),net,"always")["metrics"]
        mb = r["served_mbit"]/8
        require(np.isclose(illustrative(mb),r["energy_wh"]),"Illustrative cross-check failed")
        factors = PLAN["illustrative_sensitivity_factor"]
        rows.append(dict(mbps_per_user=rate,served_mb=mb,illustrative_wh=r["energy_wh"],
             sensitivity_wh=[float(r["energy_wh"]*f) for f in factors],
             exploratory_reference_wh=float(np.interp(mb,model["x"],model["y"])),
             status="INSUFFICIENT EVIDENCE",reasons=reasons(model,"hypothetical",mb)+
             ["Synthetic served volume has no verified equipment or traffic mapping"]))
    return rows


def score(model,d):
    require(set(d.split)<={"future","new_sites"} and d.sectors.eq(3).all(),"Invalid evaluation scope")
    estimates = np.interp(d.load_mb,model["x"],model["y"])
    failures = [" | ".join(reasons(model,s,v)) for s,v in zip(d.group,d.load_mb)]
    rows = d[["group","time","split","load_mb","observed"]].assign(
        estimate_wh=estimates,illustrative_wh=illustrative(d.load_mb),withheld_reason=failures)
    metrics,intervals = [],[]
    for split,part in rows.groupby("split"):
        for k in ["estimate_wh","illustrative_wh"]:
            e = part[k]-part.observed
            metrics.append(dict(split=split,model=k,n=len(part),sites=part.group.nunique(),
                mae=float(e.abs().mean()),rmse=float(np.sqrt((e**2).mean())),bias=float(e.mean()),
                withheld=int((part.withheld_reason!="").sum())))
        err = abs(part.estimate_wh-part.observed)
        for key,radius in model["radii"].items():
            hit = err<=radius
            intervals.append(dict(split=split,method=key,width_wh=2*radius,
                coverage=float(hit.mean()),worst_station=float(hit.groupby(part.group).mean().min())))
    return rows,metrics,intervals


def build(out: Path):
    m = measured_identity()
    data = energy(ROOT,{})
    d = data[data.sectors==3]
    model = calibrate(d[d.split=="train"],d[d.split=="cal"])
    test = d[d.split.isin(["future","new_sites"])]
    require(set(test[test.split=="new_sites"].group).isdisjoint(model["loo_p90"]),"Held station leaked")
    saved = pd.read_parquet(ROOT/"study"/"energy.parquet")
    saved = saved[(saved.model=="linear")&(saved.sectors==3)]
    cols = ["group","time","split","load_mb","observed"]
    pd.testing.assert_frame_equal(test[cols].reset_index(drop=True),saved[cols].reset_index(drop=True),check_exact=True)
    rows,metrics,intervals = score(model,test)
    report = dict(plan=PLAN,inputs=inputs(),dataset=m["raw_sha256"]["Dataset_01.zip"],
        counts=d.groupby("split").size().to_dict(),model=model,metrics=metrics,intervals=intervals,
        hypothetical=simulate(model))
    out.mkdir(parents=True,exist_ok=False)
    rows.to_csv(out/"scores.csv",index=False)
    report["scores_sha256"] = sha((out/"scores.csv").read_bytes())
    raw = json.dumps(report,indent=2,sort_keys=True,allow_nan=False).encode()
    (out/"report.json").write_bytes(raw)
    print(sha(raw),out/"report.json")
    print(pd.DataFrame(metrics).to_string(index=False))
    print(pd.DataFrame(intervals).to_string(index=False))


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,default=OUT)
    build(parser.parse_args().out)
