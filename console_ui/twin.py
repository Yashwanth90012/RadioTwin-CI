from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

from .scene import TOWERS, compose, frame
from .pages import POLICIES
from synthetic import CITY


def twin(folder,name,load,pattern,meta):
    st.title("Digital Twin")
    st.markdown(":orange-badge[SYNTHETIC GRID SCAN]　 No verified street route or building access. Coverage is projected through roofs at receiver height 1.5 m.")
    track = st.sidebar.slider("Grid line",0,49,25)
    reverse = st.sidebar.toggle("Reverse scan")
    idx = track + 50*reverse
    with np.load(folder/f"{name}_{load}_{pattern}.npz") as f:
        trace = {k:f[k] for k in f.files}
    left,right = st.columns([1.85,1])
    with left:
        a,b = st.columns(2)
        view = a.selectbox("View",["3D scene","Top-down"])
        layer = b.selectbox("Map layer",["Best SINR","Strongest RSS","Association","Overhead hit"])
        opacity = st.sidebar.slider("Coverage opacity",0,90,48)
        overhead = None
        if layer=="Overhead hit":
            path = folder.parent/"prism.npz" if meta["city"]==CITY else Path(f"generated/{name}.npz")
            if path.exists():
                with np.load(path) as raw:
                    overhead = raw["overhead"]
            else:
                st.info("Overhead diagnostics were not saved for this map.")
                return
        image,project,legend = compose(meta["city"],view=="Top-down",layer,trace,overhead,opacity/100)
        canvas = st.empty()
        st.caption(legend)
        if meta["city"]==CITY:
            st.caption("Prism District · Original procedural geometry · Sionna RT / Mitsuba")
        else:
            st.caption("Sionna RT / Mitsuba · [© OpenStreetMap contributors · ODbL](https://www.openstreetmap.org/copyright)")
    with right:
        st.subheader("Scan replay")
        play = st.toggle("Play continuously")
        start = st.slider("Starting sample",0,44,12)
        if st.session_state.get("previous_start")!=start:
            st.session_state.frame = start
            st.session_state.previous_start = start
        panel = st.empty()
        st.line_chart(pd.DataFrame(trace["sinr"][idx],columns=["T1","T2","T3"]),
                      color=TOWERS,height=190,y_label="SINR (dB)",x_label="Sample")
        st.caption("4 m per sample · White line = scan · Ring = current sample")
    def coords(i):
        a,b = 4*i-98,4*track-98
        return (a,b) if pattern=="rows" else (b,a)
    line = [project(*coords(i)) for i in (3,47)]

    @st.fragment(run_every=.5 if play else None)
    def replay():
        t = st.session_state.frame
        x,y = coords(47-t if reverse else 3+t)
        canvas.image(frame(image,project,meta["positions"],line,project(x,y)),width="stretch")
        entries = []
        for policy,color in POLICIES.items():
            cell = trace[policy][idx,t]
            label = f"T{cell+1}" if cell>=0 else "Missing"
            entries.append(f'<div style="display:flex;justify-content:space-between;padding:4px 0">'
                           f'<span style="color:{color}">{policy.title()}</span><b>{label}</b></div>')
        panel.html(f"<b>Sample {t:02d}</b>　 ·　 X {x} m　 Y {y} m<hr style='margin:10px 0'>"+''.join(entries))
        if play:
            st.session_state.frame = (t+1)%45
    replay()
