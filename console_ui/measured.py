"""Read-only historical trace viewer."""
import json
import altair as alt
import pandas as pd
import streamlit as st
from measured.source import ROOT, PINS, require, sha


def show():
    st.caption("FIELD DATA    /    OBSERVATIONAL VALIDATION")
    st.title("Measured traces")
    st.info("Historical observations and fitted estimates only. No simulated intervention, policy response or savings estimate.")
    out = ROOT/"study"
    if not (out/"manifest.json").exists():
        st.code("python -m measured fetch\npython -m measured run")
        return
    manifest = json.loads((out/"manifest.json").read_bytes())
    require(manifest["sources"]==PINS,"Source mismatch")
    kind = st.sidebar.radio("Dataset",["energy","mobility"])
    mobile = kind=="mobility"
    unit = "SINR index" if mobile else "Wh / 15 min"
    src = PINS[kind]
    st.markdown(f"[{src['title']}](https://doi.org/{src['doi']}) · CC BY 4.0")
    st.caption(", ".join(src["authors"]))
    if not mobile:
        st.caption("Same-interval load estimation · shared RU and Baseband 02 meters counted once · UTC")
    else:
        st.caption("Next report within 3 s · recorded SSB index, no dB conversion · UTC inferred from epoch")
    def checked(name):
        path = out/name
        require(sha(path.read_bytes())==manifest["outputs"][name],"Trace digest mismatch")
        return path
    df = pd.read_parquet(checked(kind+".parquet"))
    scores = pd.read_csv(checked("metrics.csv"))
    split = st.sidebar.selectbox("Test cohort",sorted(df.split.unique(),reverse=True))
    df = df[df.split==split]
    scores = scores[scores.split==split].set_index("model")
    model = st.sidebar.selectbox("Estimator",sorted(scores.index))
    df = df[df.model==model]
    v = scores.loc[model]
    st.subheader(f"Test cohort · {int(v.n):,} observations · {unit}")
    for col,key in zip(st.columns(4),["mae","rmse","bias","coverage"]):
        col.metric(key.upper() if key!="coverage" else "90% band coverage",
                   f"{v[key]:.1%}" if key=="coverage" else f"{v[key]:.3f}")
    st.caption(f"MAE bootstrap range (95%) {v.mae_lo:.2f} – {v.mae_hi:.2f} · {int(v.groups)} whole groups. "
               "Few groups limit precision. Bias = prediction minus observation.")
    group = st.sidebar.selectbox("Capture" if mobile else "Station",sorted(df.group.unique()))
    d = df[df.group==group]
    if mobile:
        ue = st.sidebar.selectbox("UE ID within capture",d.ue.value_counts().index.tolist())
        d = d[d.ue==ue]
    d = d.sort_values("time").reset_index(drop=True)
    clock = "target_time" if mobile else "time"
    st.subheader("Replay · "+group+(" / UE "+ue if mobile else ""))
    cursor = st.slider("Report number",1,len(d),min(100,len(d))) if len(d)>1 else 1
    frame = d.iloc[max(0,cursor-100):cursor].copy()
    frame["UTC"] = frame[clock].dt.strftime("%Y-%m-%d %H:%M:%S.%f")
    frame["lower"] = frame.predicted-frame.radius
    frame["upper"] = frame.predicted+frame.radius
    base = alt.Chart(frame).encode(x=alt.X("UTC:O",axis=alt.Axis(labels=False,ticks=False,title="Observation order · hover for UTC")),
                                   tooltip=["UTC","observed","predicted","lower","upper","outside"])
    band = base.mark_rule(color="#7aaadb",opacity=.45).encode(y=alt.Y("lower:Q",title=unit,scale=alt.Scale(zero=False)),y2="upper:Q")
    obs = base.mark_point(filled=True,size=40).encode(y="observed:Q",
        color=alt.condition("datum.outside",alt.value("#ff856d"),alt.value("#4ddac6")))
    pred = base.mark_tick(color="#f3cd70",thickness=2).encode(y="predicted:Q")
    st.altair_chart((band+obs+pred).properties(height=270),width="stretch")
    st.caption("Teal dots = measured · gold ticks = predictions · blue bars = calibration band · coral dots = misses. "
               "Each step is one observed sample. Gaps are compressed.")
    st.dataframe(frame.tail(1),hide_index=True)
    st.subheader("Prediction misses in replay window")
    misses = frame[frame.outside]
    if len(misses):
        st.dataframe(misses[["UTC","observed","predicted","lower","upper"]],hide_index=True,height=155)
    else:
        st.caption("No observations outside the calibrated interval in this window.")
    if mobile:
        ho = pd.read_parquet(checked("events.parquet"))
        subset = ho[(ho.group==group)&(ho.ue==ue)&ho.time.between(frame.time.min(),frame.target_time.max())]
        st.caption(f"{len(subset)} handover indications matching capture, UE token and visible time span. Success is unknown.")
        if len(subset):
            st.dataframe(subset[["time","ue","has_source","has_target"]],hide_index=True)
    with st.expander("Model comparison and provenance"):
        st.dataframe(scores)
        st.json(manifest,expanded=False)
    st.download_button("Download replay CSV",frame.to_csv(index=False),"observational-window.csv","text/csv")
    st.download_button("Download provenance",(out/"manifest.json").read_bytes(),"manifest.json")
