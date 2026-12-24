"""Local, read-only wireless research console."""
from pathlib import Path
import sys

import pandas as pd
import streamlit as st

from console_ui.evidence import read
from console_ui.pages import benchmark, gate, overview

st.set_page_config(page_title="RadioTwin CI",layout="wide")
st.html("""<style>
.stMainBlockContainer {padding-top:3.5rem;max-width:1510px}
[data-testid="stSidebar"] {background:#101e2e}
[data-testid="stSidebar"] .stRadio label {padding:4px 0}
[data-testid="stMetric"] {background:#112337;border-color:#274156}
[data-testid="stMetricValue"] {font-weight:600;color:#d9f9f6;font-variant-numeric:tabular-nums}
h1 {letter-spacing:-1.1px;font-size:2.15rem!important}
h3 {font-size:1.14rem!important}
[data-testid="stCaptionContainer"] p, [data-testid="stCaptionContainer"] {color:#b7cbe1!important;opacity:1!important}
[data-testid="stSidebar"] [role="radiogroup"][aria-label="Workspace"] label {padding:8px 12px;border-radius:6px}
[data-testid="stSidebar"] [role="radiogroup"][aria-label="Workspace"] label:has(input:checked){background:#163c45;color:#59eed5}
.st-key-gate_FAIL [data-testid="stMetricValue"] {color:#ff9589}
.st-key-gate_PASS [data-testid="stMetricValue"] {color:#43ddc4}
@media(max-width:720px){.stMainBlockContainer{padding-inline:1rem}h1{font-size:1.7rem!important}}
</style>""")


def main():
    st.sidebar.markdown("## :green[◈]　RadioTwin CI")
    demo = "--demo" in sys.argv or ("--archive" not in sys.argv and Path("demo-output").is_dir())
    root = Path("demo-output" if demo else "runs")
    st.sidebar.caption("v2　 /　 OFFLINE RESEARCH")
    page = st.sidebar.radio("Workspace",["Overview","Operator review","Digital Twin","Benchmarks","Regression Gate","ChangeGuard","Reliability Audit","Measured traces"],
                            label_visibility="collapsed")
    st.sidebar.divider()
    if page=="Operator review":
        from console_ui.release import show
        show()
        return
    if page=="Measured traces":
        from console_ui.measured import show
        show()
        return
    if page=="Reliability Audit":
        from console_ui.audit import show
        show()
        return
    if page=="ChangeGuard":
        from console_ui.guard import show_guard
        show_guard()
        return
    runs = {p.parent.name:p.parent for p in sorted(root.glob("*/manifest.json"),
                                                  key=lambda p:p.parent.name!="dev")}
    if demo and any(read(p/"manifest.json")["split"]!="synthetic" for p in runs.values()):
        raise ValueError("Non-synthetic run in demo folder")
    if not runs:
        st.info("No saved experiments. Run python demo.py and reload to explore the fictional city.")
        return
    run = st.sidebar.selectbox("Experiment",list(runs))
    if page=="Regression Gate":
        gate(runs,run)
        return
    folder = runs[run]
    manifest = read(folder/"manifest.json")
    scenarios = manifest["scenarios"]
    if not scenarios:
        st.warning("This manifest has no scenarios.")
        return
    name = st.sidebar.selectbox("Scenario",list(scenarios))
    meta = scenarios[name]["metadata"]
    config = manifest["config"]
    loads = config["loads"]
    load = st.sidebar.radio("Interference multiplier",loads,index=loads.index(.5) if .5 in loads else 0,horizontal=True)
    pattern = st.sidebar.radio("Scan axis",config["patterns"],horizontal=True)
    st.sidebar.caption("Read-only replay  ·  Saved experiments")
    st.sidebar.json(meta,expanded=False)
    st.markdown(f":green-badge[{manifest['split'].upper()}]　 {run}　 /　 {name}　 /　 {meta['city'].title()}　 /　 {load:g}×　 /　 {pattern}")
    if page=="Digital Twin":
        from console_ui.twin import twin
        twin(folder,name,load,pattern,meta)
        return
    df = pd.read_csv(folder/"metrics.csv")
    subset = df[(df.scenario==name)&(df.pattern==pattern)]
    current = subset[subset.load==load].set_index("policy")
    if not current.index.is_unique:
        raise ValueError("Duplicate policy rows")
    if current.empty:
        st.info("No metrics for the selected panel.")
    elif page=="Overview":
        overview(runs,manifest,meta,current,subset)
    else:
        benchmark(folder,current,subset,name,load,pattern)


try:
    main()
except (KeyError,ValueError,IndexError,TypeError,OSError,RuntimeError,ImportError) as error:
    st.error(f"Unable to display this selection. Check local assets and saved files. {error}")
