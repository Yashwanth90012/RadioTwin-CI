"""Parse pinned exports, retaining raw timing conventions and source missingness."""
from zipfile import ZipFile
from io import BytesIO
import json
import numpy as np
import pandas as pd

from .source import members, require, sha

RU, BB = "Radio unit energy consumption","Baseband energy consumption"
KEY = ["Base station","Timestamp","Sector"]
LOAD = [f"{g}G data volume {d}" for g in (4,5) for d in ("DL","UL")]
RADIO = ["SsbSinrResult","SsbRsrpResult","SsbRsrqResult"]


def profile(df, clock):
    t = df[clock]
    return dict(rows=len(df),start=str(t.min()),end=str(t.max()),
                backwards=int((t.diff()<pd.Timedelta(0)).sum()),
                schema={k:str(v) for k,v in df.dtypes.items()},missing=df.isna().sum().to_dict())


def aggregate(lte, nr):
    a,b = [x.set_index(KEY,verify_integrity=True).sort_index() for x in (lte,nr)]
    require(a.index.equals(b.index) and a[[RU,BB]].equals(b[[RU,BB]]),"Shared meter or key mismatch")
    d = a[[RU,BB]+LOAD[:2]].join(b[LOAD[2:]]).reset_index()
    good = np.isfinite(d[[RU,BB]+LOAD]).all(axis=1) & (d[[RU,BB]]>0).all(axis=1) & (d[LOAD]>=0).all(axis=1)
    d["bad"] = ~good
    g = d.groupby(KEY[:2])
    keep = (~g.bad.any()) & (g[BB].nunique()==1)
    result = g[LOAD].sum().assign(sectors=g.size(),radio_wh=g[RU].sum(),baseband_wh=g[BB].first())
    result = result[keep].reset_index().rename(columns={"Base station":"group","Timestamp":"time"})
    result["observed"] = result.radio_wh+result.baseband_wh
    result["load_mb"] = result[LOAD].sum(axis=1)
    return result,dict(site_ticks=len(g),excluded=int((~keep).sum()),invalid_sector_rows=int((~good).sum()),
                       baseband_conflicts=int((g[BB].nunique()>1).sum()),shared_technology_meters_equal=True)


def energy(root,meta):
    frames = []
    with ZipFile(root/"Dataset_01.zip") as z:
        for tech in ("LTE_2100","NR_1800"):
            name = "Dataset_01/Baseband_02/Dataset_01_"+tech+".csv"
            raw = z.read(name)
            df = pd.read_csv(BytesIO(raw))
            df["Timestamp"] = pd.to_datetime(df.Timestamp,utc=True,errors="raise")
            require(not df[KEY].isna().any().any() and (df.Timestamp.dt.floor("15min")==df.Timestamp).all(),"Bad PM keys")
            meta[name] = dict(**profile(df,"Timestamp"),sha256=sha(raw),sites=df["Base station"].nunique())
            frames.append(df)
    d,meta["energy_filter"] = aggregate(*frames)
    d["gap_min"] = d.groupby("group").time.diff().dt.total_seconds()/60
    meta["energy_filter"]["nonconsecutive"] = int((d.gap_min.dropna()!=15).sum())
    ids = sorted(d.group.unique(),key=lambda s:int(s.split()[1]))
    held = ids[4::5]
    future = d.time>="2023-10-20"
    d["split"] = np.select([future & d.group.isin(held),future,d.group.isin(held),d.time>="2023-10-17"],
                           ["new_sites","future","unused","cal"],default="train")
    meta["held_sites"] = held
    return d


def read_member(handle, handover: bool):
    rows = []
    for line in handle:
        r = json.loads(line)
        fields = [r["timestamp"],str(r["UE"]),r["tlpublishTime__"]]
        if handover:
            details = r["HandoverEventIndicationData"]
            rows.append(fields+[details.get("SourceNrCgi") is not None,details.get("TargetCell") is not None])
        else:
            info = r["RrcMeasurementReportResultInfo"]
            c = info["ServingCellInfo"]
            rows.append(fields+[info["Timestamp"],c["NrCgi"]["NrCellId"]]+[
                c.get(k) if c.get(k+"Present")=="true" else None for k in RADIO])
    extra = ["has_source","has_target"] if handover else ["report_us","cell"]+RADIO
    d = pd.DataFrame(rows,columns=["time","ue","publish_us"]+extra)
    d["time"] = pd.to_datetime(d.time,unit="ns",utc=True)
    require(d.time.is_monotonic_increasing and d.time.dt.year.eq(2022).all(),"Unexpected capture clock")
    for name in ("publish_us","report_us"):
        if name in d:
            diff = d.time-pd.to_datetime(d[name],unit="us",utc=True)
            require(diff.abs().max()<pd.Timedelta("1min"),"Clock scale disagreement")
    return d


def examples(d):
    """At report t predict next arriving report for this UE, conditional on continuity."""
    d = d.copy()
    require(not d.duplicated(["group","ue","time"]).any(),"Ambiguous time ordering")
    g = d.groupby(["group","ue"],sort=False)
    d["interval"] = g.time.diff().dt.total_seconds()
    d["previous"] = g[RADIO[0]].shift()
    d["target_time"] = g.time.shift(-1)
    d["observed"] = g[RADIO[0]].shift(-1)
    horizon = (d.target_time-d.time).dt.total_seconds()
    keep = d.interval.between(0,3,inclusive="right") & horizon.between(0,3,inclusive="right")
    return d.loc[keep].dropna(subset=RADIO+["previous","observed"]).copy()


def mobility(root,meta):
    reports,events = [],[]
    with ZipFile(root/"mobility.zip") as z:
        files = members(z)
        for i in range(1,7):
            for kind in ("handover_events","neigh_measurements"):
                key = f"{kind}_{i}.txt"
                ho = kind=="handover_events"
                with z.open(files[key]) as f:
                    d = read_member(f,ho)
                meta[key] = dict(**profile(d,"time"),ue_ids=d.ue.nunique())
                d["group"] = str(i)
                if ho:
                    meta[key]["missing_source_or_target"] = int((~(d.has_source & d.has_target)).sum())
                    events.append(d)
                else:
                    meta[key]["range"] = {k:[float(d[k].min()),float(d[k].max())] for k in RADIO}
                    reports.append(d)
    raw = pd.concat(reports,ignore_index=True)
    require(raw.time.is_monotonic_increasing,"Capture windows overlap")
    train = raw.group.isin(["1","2"])
    cal = raw.group=="3"
    test = ~(train|cal)
    require(set(raw.loc[test,"ue"]).isdisjoint(raw.loc[~test,"ue"]),"Test UE overlap")
    raw["split"] = np.select([train,cal & raw.ue.isin(raw.loc[train,"ue"]),cal],
                             ["train","unused","cal"],default="sessions")
    d = examples(raw)
    meta["mobility_filter"] = dict(raw=len(raw),excluded=len(raw)-len(d),
        median_horizon_s=float((d.target_time-d.time).dt.total_seconds().median()))
    return d,pd.concat(events,ignore_index=True)
