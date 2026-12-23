from pathlib import Path
from hashlib import sha256
import numpy as np
import pandas as pd
import streamlit as st

from .evidence import LABELS, audit, index, read, status

POLICIES = {"strongest":"#82b9ff", "hysteresis":"#fac471", "reactive":"#c1a1ff",
            "sticky":"#ff91aa", "predictive":"#43ddc4"}


def cards(items):
    for col,(label,value) in zip(st.columns(len(items)),items):
        col.metric(label,value,border=True)


def gate_summary(runs):
    with st.container(border=True):
        st.subheader("Regression history")
        for name, folder in runs.items():
            try:
                flag,n,total = status(folder)
                color = {"FAIL":"red","PASS":"green"}.get(flag,"gray")
                detail = f"{n} failed / {total} checks" if total else "No saved checks"
                if name=="dev":
                    detail += " · self-check"
                st.markdown(f":{color}-badge[{flag}]　 **{name}**　 {detail}")
            except (KeyError,ValueError,OSError,TypeError):
                st.warning(f"{name} · invalid saved evidence")


def overview(runs, manifest, meta, current, subset):
    st.title("Wireless regression console")
    st.write("Explore urban coverage, compare handover policies and inspect saved regression evidence.")
    pred = current.loc["predictive"]
    cards([("Healthy overlap · cells",int(pred.overlap)), ("Predictive · switches",int(pred.handovers)),
           ("Low SINR · steps",int(pred.low)), ("Missing · steps",int(pred.missing))])
    left,right = st.columns([1.15,1])
    with left.container(border=True):
        st.subheader("Scenario profile")
        st.markdown(f"**{meta['city'].title()}**　 ·　 {meta['frequency_hz']/1e9:g} GHz　 ·　 Seed {meta['seed']}")
        st.caption(f"Sionna RT {manifest['environment']['sionna-rt']}  /  LLVM CPU baseline  /  4 m cells")
        towers = pd.DataFrame(meta["positions"], columns=["X (m)","Y (m)","Z (m)"])
        towers["Power (dBm)"] = meta["powers_dbm"]
        towers.index = [f"T{i+1}" for i in range(len(towers))]
        st.dataframe(towers,width="stretch")
    with right:
        gate_summary(runs)
    st.subheader("Saved policy results")
    st.caption(f"{int(pred.steps):,} grid samples per policy · Low means finite SINR below 0 dB. Missing estimates are counted separately.")
    policy_table(current)
    st.caption("Full interference leaves at most one healthy tower. Partial-load forecasts can improve tail SINR at the cost of more switching.")


def policy_table(current):
    fields = ["handovers","p05_db","low","missing","pingpong","reacquisitions"]
    st.dataframe(current[fields].rename(columns=LABELS).rename_axis("Policy"),
                 column_config={"P5 SINR (dB)":st.column_config.NumberColumn(format="%.3f")},
                 width="stretch")


def gate(runs, run):
    st.title("Regression Gate")
    st.caption("Whole experiment · one check per scenario, interference load, scan axis and policy")
    folder = runs[run]
    flag,failed,total = status(folder)
    if not total:
        st.info("No checks saved for this experiment. Select repeat or candidate if available.")
        gate_summary(runs)
        return
    saved = read(folder/"manifest.json")
    modern = saved.get("schema")==2
    expected = saved["baseline_id"] if modern else "dev"
    if modern and expected not in runs:
        st.warning("Recorded baseline is unavailable.")
        return
    baseline = st.sidebar.selectbox("Baseline", list(runs),index=list(runs).index(expected) if expected in runs else 0,
                                    disabled=modern,key=f"baseline_{run}")
    base = runs[baseline]
    limits = folder/"thresholds.json" if modern else Path("limits.json")
    if modern:
        for key,path in [("thresholds",limits),("configuration",folder/"configuration.json"),
                         ("baseline_metrics",base/"metrics.json"),("metrics",folder/"metrics.json"),
                         ("checks",folder/"checks.json")]:
            if sha256(path.read_bytes()).hexdigest()!=saved[key+"_sha256"]:
                raise ValueError(f"Recorded {key} digest mismatch")
    left,right = [read(p/"manifest.json") for p in (base,folder)]
    if baseline==run:
        st.warning("Self-comparison. This checks consistency only.")
    a,b = [m["config"]["policy"]["switch_cost"] for m in (left,right)]
    st.markdown(f"**{baseline}**　 →　 **{run}**　　 ·　　 Switching cost　 **{a:g} → {b:g}**")
    columns = st.columns(4)
    with columns[0].container(key=f"gate_{flag}"):
        st.metric("Saved verdict",flag,border=True)
    for col,title,value in zip(columns[1:],["Checks","Passed","Failed"],[total,total-failed,failed]):
        col.metric(title,value,border=True)
    checks = index(read(folder/"checks.json"))
    with st.expander("Download evidence and inspect run metadata"):
        for col, (root,file) in zip(st.columns(4),[(folder,"checks.csv"),(folder,"checks.json"),
                                                   (base,"metrics.csv"),(folder,"metrics.json")]):
            path = root/file
            if path.is_file():
                col.download_button(f"{root.name} / {file}",path.read_bytes(),f"{root.name}-{file}",
                                    mime="text/csv" if file.endswith("csv") else "application/json")
        for col,root,m in zip(st.columns(2),[base,folder],[left,right]):
            col.write(f"**{root.name}** · {m['started']}")
            col.json(m,expanded=False)
        st.download_button("Run thresholds" if modern else "Current thresholds",limits.read_bytes(),"limits.json")
    if left["scenarios"]!=right["scenarios"] or left["split"]!=right["split"]:
        st.warning("Scenario metadata or hashes differ. Saved verdict applies only to the original comparison.")
        return
    details = audit(base, folder, read(limits))
    st.caption("Rechecked against recorded baseline and saved thresholds. Evidence hashes verified." if modern
               else "Rechecked against current limits.json. Historical checks omit the threshold file and baseline ID.")
    failed_keys = [k for k,r in checks.items() if not r["passed"]]
    if failed:
        counts = pd.Series([r["Metric"] for k in failed_keys for r in details[k] if r["Result"]=="FAIL"]).value_counts()
        st.markdown(":red-badge[FAILED METRICS]　 "+"　 ·　 ".join(f"**{m}** × {n}" for m,n in counts.items()))
    for col,load in zip(st.columns(len(right["config"]["loads"])),right["config"]["loads"]):
        flags = [v["passed"] for k,v in checks.items() if k[1]==load]
        if flags:
            col.caption(f"{load:g}× load　 ·　 {flags.count(False)} of {len(flags)} failed")
            col.html(f'<div style="background:#2db7a8;height:6px;border-radius:4px;overflow:hidden">'
                     f'<div style="background:#ff8279;height:6px;width:{100*flags.count(False)/len(flags)}%"></div></div>')
    if not failed:
        st.success(f"All {total} saved comparisons agree with the selected baseline and current limits.")
    st.subheader("Check inspector")
    show_all = st.checkbox("Include passing checks",value=not failed,disabled=not failed)
    keys = list(checks) if show_all else failed_keys
    key = st.selectbox("Comparison",keys,format_func=lambda k:
        f"{k[0]}    /    {k[1]:g}× interference    /    {k[2]}    /    {k[3]}",
        label_visibility="collapsed")
    if checks[key]["reason"]:
        st.markdown(f":red-badge[FAIL]　 {checks[key]['reason']}")
    df = pd.DataFrame(details[key])
    for field in ("Δ","Allowed loss","Candidate","Baseline"):
        df[field] = [("—" if pd.isna(v) else f"{v:.6f}" if m=="P5 SINR (dB)" else f"{v:g}")
                     for m,v in zip(df.Metric,df[field])]
    st.dataframe(df.style.map(lambda v:"color: #ff948b" if v=="FAIL" else "color: #54dcc5",
                              subset=["Result"]),hide_index=True,width="stretch")
    st.caption("Δ = candidate − baseline. A decrease in P5 SINR or an increase in event counts is a loss.")
    with st.expander("All saved check reasons"):
        st.dataframe(pd.DataFrame(checks.values()),hide_index=True,width="stretch")


def benchmark(folder, current, subset, name, load, pattern):
    import altair as alt
    st.title("Policy benchmarks")
    st.caption("Each point represents one policy on identical synthetic scans. Prefer fewer handovers and higher tail SINR.")
    scores = pd.DataFrame([r for r in read(folder/"scores.json") if
                           (r["scenario"],r["load"],r["pattern"])==(name,load,pattern)])
    if scores.empty:
        st.info("No forecast scores saved for this selection.")
        return
    left,right = st.columns([1.15,1])
    with left.container(border=True):
        st.subheader("Pareto tradeoff")
        d = current.reset_index().dropna(subset=["p05_db"])
        if not d.empty:
            d = d.groupby(["handovers","p05_db","low","missing"],as_index=False).policy.agg(" / ".join)
            ordered = d.sort_values(["handovers","p05_db"],ascending=[True,False])
            frontier = ordered[ordered.p05_db > ordered.p05_db.cummax().shift(fill_value=-np.inf)]
            def span(s, pad):
                extra = max(.1, float(s.max()-s.min())*pad)
                return alt.Scale(domain=[float(s.min())-extra,float(s.max())+extra],nice=False,zero=False)
            axes = dict(x=alt.X("handovers:Q",title="Handovers (count)",scale=span(d.handovers,.18)),
                        y=alt.Y("p05_db:Q",title="P5 SINR (dB)",scale=span(d.p05_db,.24)))
            line = alt.Chart(frontier).mark_line(color="#9cb5c9",strokeDash=[4,4]).encode(**axes)
            points = alt.Chart(d).mark_circle(size=190,stroke="white",opacity=1).encode(
                **axes,color=alt.Color("low:Q",title="Low SINR (steps)",scale=alt.Scale(
                    domain=[0,max(1,int(d.low.max()))],range=["#30dac4","#ff805b"]),
                    legend=alt.Legend(orient="bottom",gradientLength=130)),
                tooltip=["policy","handovers","p05_db","low","missing"])
            labels = [alt.Chart(d.iloc[[i]]).mark_text(dy=(-18 if i%2==0 else 18),
                      color="#e4ecf6",fontSize=12).encode(**axes,text=alt.Text("policy:N"))
                      for i in range(len(d))]
            st.altair_chart(alt.layer(line,points,*labels).properties(height=355),width="stretch")
        else:
            st.info("No finite tail SINR estimates.")
        st.caption("Dashed line connects nondominated points. Exact ties share a label.")
    with right.container(border=True):
        st.subheader("Forecast calibration")
        bins = pd.DataFrame([dict(**b,estimator=r.estimator) for r in scores.itertuples() for b in r.reliability])
        if not bins.empty:
            diag = alt.Chart(pd.DataFrame({"p":[0,1]})).mark_line(color="#9cb5c9",strokeDash=[5,5]).encode(x="p",y="p")
            curve = alt.Chart(bins).mark_line(point=True).encode(
                x=alt.X("forecast:Q",title="Forecast risk",axis=alt.Axis(format="%")),
                y=alt.Y("observed:Q",title="Observed event rate",axis=alt.Axis(format="%")),
                color=alt.Color("estimator:N",scale=alt.Scale(domain=["model","persistence"],
                    range=["#43ddc4","#82b9ff"]),legend=alt.Legend(orient="bottom",title=None)),
                tooltip=["estimator","forecast","observed","n"])
            st.altair_chart((curve+diag).properties(height=355),width="stretch")
        st.caption("Diagonal = perfect calibration. Points represent nonempty probability bins.")
    policy_table(current)
    pred = current.loc["predictive"]
    if pd.notna(pred.inference_batch_ms):
        st.caption(f"Predictive batch · {pred.inference_batch_ms:.2f} ms for {int(pred.forecasts):,} forecasts. Batch inference excludes feature preparation and control.")
    else:
        st.caption("Batch inference timing unavailable. Timings exclude feature preparation and control.")
    st.subheader("Interference sensitivity")
    measure = st.selectbox("Compare across loads",list(LABELS),format_func=LABELS.get)
    bars = alt.Chart(subset).mark_bar().encode(
        x=alt.X("load:O",title="Interference multiplier"),xOffset="policy:N",
        y=alt.Y(measure+":Q",title=LABELS[measure]),
        color=alt.Color("policy:N",scale=alt.Scale(domain=list(POLICIES),range=list(POLICIES.values())),
                        legend=alt.Legend(orient="bottom",title=None,columns=3)),
        tooltip=["policy","load",measure])
    st.altair_chart(bars.properties(height=340),width="stretch")
    st.subheader("Forecast scores")
    st.dataframe(scores[["estimator","n","brier","ap","ece"]],hide_index=True)
    with st.expander("Reliability bins"):
        st.dataframe(bins,hide_index=True)
