"""Out-of-sample estimation with whole-group uncertainty and chronological calibration."""
from importlib.metadata import version
import json
from pathlib import Path
import platform

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LinearRegression

from .source import PINS, require, sha, verify
from .traces import LOAD, RADIO, energy, mobility

SEED = 4301
FEATURES = {"energy":LOAD+["sectors"],"mobility":RADIO+["previous","interval"]}


def metrics(df):
    """Resample stations or capture files, retaining all observations in each draw."""
    error = df.predicted-df.observed
    sums = pd.DataFrame(dict(group=df.group,absolute=error.abs(),squared=error**2,
                             signed=error,n=1)).groupby("group").sum().to_numpy()
    def reduce(a):
        x,y,z,n = a.T
        return np.stack([x/n,np.sqrt(y/n),z/n],axis=1)
    rng = np.random.default_rng(SEED)
    sampled = sums[rng.integers(len(sums),size=(2000,len(sums)))].sum(1)
    bounds = np.percentile(reduce(sampled),[2.5,97.5],axis=0)
    stats = {"n":len(error),"groups":len(sums),"coverage":float((error.abs()<=df.radius).mean()),
             "radius":df.radius.iloc[0]}
    for j,key in enumerate(["mae","rmse","bias"]):
        stats[key] = reduce(sums.sum(0,keepdims=True))[0,j]
        stats[key+"_lo"],stats[key+"_hi"] = bounds[:,j]
    return stats


def evaluate(kind,df):
    train = df[df.split=="train"]
    test = df[~df.split.isin(["train","unused"])]
    cal = test.split=="cal"
    require(train.time.max()<test.time.min() and test[cal].time.max()<test[~cal].time.min(),"Time leakage")
    cols = FEATURES[kind]
    x,y,q = train[cols],train.observed,test[cols]
    require(np.isfinite(x).all().all() and np.isfinite(q).all().all(),"Nonfinite features")
    if kind=="energy":
        preds = {"mean":np.full(len(q),y.mean())}
        keep = ["load_mb","radio_wh","baseband_wh","sectors"]
    else:
        key = RADIO[0]
        cutoff = x[key].median()
        levels = y.groupby(x[key]>=cutoff).mean()
        preds = {"persistence":q[key],"threshold":(q[key]>=cutoff).map(levels)}
        keep = ["ue","target_time","cell",key]
    preds["linear"] = LinearRegression().fit(x,y).predict(q)
    model = HistGradientBoostingRegressor(max_iter=100,max_leaf_nodes=15,learning_rate=.08,
                                          early_stopping=False,random_state=SEED)
    preds["boosted"] = model.fit(x,y).predict(q)
    rows,outputs = [],[]
    for name,p in preds.items():
        work = test[["split","group","time","observed"]+keep].copy()
        work["predicted"] = np.asarray(p)
        work["model"] = name
        err = (work.predicted-work.observed).abs()
        require(np.isfinite(err).all(),"No prediction")
        work["radius"] = err[cal].quantile(.9,interpolation="higher")
        work["outside"] = err>work.radius
        for split,part in work[~cal].groupby("split"):
            rows.append(dict(task=kind,split=split,model=name,**metrics(part)))
        outputs.append(work[~cal])
    return rows,pd.concat(outputs,ignore_index=True)


def plot(d,kind,path):
    from matplotlib.figure import Figure
    from matplotlib.dates import DateFormatter
    fig = Figure(figsize=(11,5),layout="constrained")
    a,b = fig.subplots(1,2)
    for ax,split in zip([a,b],d.split.unique()):
        s = d[(d.split==split)&(d.model=="boosted")]
        if kind=="mobility":
            s = s[s.group==s.group.min()]
            s = s[s.ue==s.ue.value_counts().index[0]]
            a.scatter(s.target_time,s.observed,s=8,label="Observed")
            a.scatter(s.target_time,s.predicted,s=6,label="Predicted")
            a.xaxis.set_major_formatter(DateFormatter("%H:%M"))
            a.set(title="First test capture · most sampled UE ID",ylabel="Serving SINR index",xlabel="Target time (UTC inferred)")
            a.legend()
            for name,p in d.groupby("model"):
                b.plot(p.groupby("group").apply(lambda f:(f.observed-f.predicted).abs().mean()),"o-",label=name)
            b.set(title="Next report error",ylabel="MAE (index)",xlabel="Held-out capture")
            b.legend()
        else:
            ax.scatter(s.load_mb,s.observed,s=4,alpha=.25,label="Observed")
            ax.scatter(s.load_mb,s.predicted,s=4,alpha=.25,label="Boosted")
            ax.set(title=split.replace("_"," ").title(),xlabel="Reported UL + DL (MB / 15 min)",ylabel="RU + Baseband 02 (Wh / 15 min)")
            ax.legend()
    fig.savefig(path,dpi=140)


def run(root: Path,out: Path):
    hashes = verify(root)
    meta,rows = {},[]
    out.mkdir(parents=True,exist_ok=False)
    for kind in ("energy","mobility"):
        if kind=="energy":
            df = energy(root,meta)
        else:
            df,events = mobility(root,meta)
            events.to_parquet(out/"events.parquet",index=False)
        meta[kind+"_splits"] = df.groupby("split").size().to_dict()
        results,trace = evaluate(kind,df)
        rows.extend(results)
        trace.to_parquet(out/(kind+".parquet"),index=False)
        plot(trace,kind,out/(kind+".png"))
    scores = pd.DataFrame(rows)
    scores.to_csv(out/"metrics.csv",index=False)
    manifest = dict(schema="observational-1",sources=PINS,raw_sha256=hashes,profile=meta,
        units=dict(energy="Wh per 15 min",load="MB per 15 min",mobility="SSB SINR report index",
                   timestamp="UTC (mobility epoch ns inferred, publish/report us inferred)"),
        features=FEATURES,seed=SEED,python=platform.python_version(),
        versions={k:version(k) for k in ("numpy","scikit-learn","pandas","pyarrow","matplotlib")},
        code={p.name:sha(p.read_bytes()) for p in sorted(Path(__file__).parent.glob("*.py"))},
        outputs={p.name:sha(p.read_bytes()) for p in sorted(out.iterdir())})
    (out/"manifest.json").write_text(json.dumps(manifest,indent=2,allow_nan=False,ensure_ascii=False)+"\n")
    print(scores[["split","model","n","groups","mae","rmse","bias","coverage"]].round(4).to_string(index=False))
