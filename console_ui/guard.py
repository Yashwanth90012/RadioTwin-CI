"""Replay and inspection only. No network or deployment controls."""
from pathlib import Path
import json

import altair as alt
import pandas as pd
from PIL import Image, ImageDraw, ImageFont
import streamlit as st

from changeguard.replay import read_bundle
from changeguard.gate import decide
from hashlib import sha256
from zipfile import BadZipFile
from changeguard.study import ROOT, differences, frozen
from synthetic import POSITIONS, boxes

LABEL = dict(served_pct="Served (%)",p05_mbps="P5 UE-second (Mb/s)",p05_user_mbps="P5 UE mean (Mb/s)",
             low_ue_s="Low SINR (UE·s)",missing_ue_s="Missing (UE·s)",
             interruption_ue_s="Interrupted (UE·s)",handovers="Handovers",
             energy_wh="Energy (Wh)",rejected_mbit="Rejected (Mbit)",
             served_mbit="Served (Mbit)",offered_mbit="Offered (Mbit)")
COLORS = ["#45dfc5","#80adff","#ffb55b"]


def affected(a,b):
    return [i for i,d in enumerate(a["demand"]) if d and (
        (b["low"][i] and not a["low"][i]) or (b["missing"][i] and not a["missing"][i])
        or b["served"][i]+1e-8<a["served"][i])]


def street_map(s,t,b,loss):
    img = Image.new("RGB",(760,680),"#0b1727")
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype("DejaVuSans.ttf",20)
    def xy(x,y):
        return round(380+3.5*x),round(340-3.5*y)
    for x,y,z,w,d,h in boxes(s["geometry"]):
        if z==h/2:
            draw.rounded_rectangle([xy(x-w/2,y+d/2),xy(x+w/2,y-d/2)],5,"#243b52","#334c66")
    for j,(x,y,_) in enumerate(POSITIONS):
        u,v = xy(x,y)
        draw.rectangle((u-19,v-17,u+19,v+17),COLORS[j] if b["state"][j]==0 else "#77818f")
        draw.text((u,v),f"T{j+1}",font=font,anchor="mm",fill="#0a1422")
    for i,(x,y) in enumerate(s["xy_m"][t]):
        u,v = xy(x,y)
        color = "#ff776b" if i in loss else "#48e7c5" if b["demand"][i] else "#90a2b8"
        if t:
            draw.line([xy(*r[i]) for r in s["xy_m"][max(0,t-5):t+1]],color,4)
        draw.circle((u,v),11,color,"white",2)
        draw.text((u+10,v-20),f"U{i}",font=font,fill=color,stroke_width=3,stroke_fill="#081523")
    draw.rectangle([0,640,760,680],"#0a1525")
    draw.text((12,648),f"Prism  /  local metres       t = {t:02d} s        north ↑",font=font)
    draw.line([570,660,696,660],"white",4)
    draw.text((625,635),"36 m",font=font,anchor="mm",stroke_width=2,stroke_fill="#081523")
    return img


def timeline(rows,baseline,t):
    data = pd.DataFrame([dict(second=r["t"],Demand=sum(r["demand"]),Always=sum(a["served"]),
                               Candidate=sum(r["served"])) for a,r in zip(baseline,rows)])
    series = data.melt("second",var_name="Signal",value_name="Mbps")
    axis = alt.X("second:Q",title="Time (s)",scale=alt.Scale(domain=[0,len(rows)],nice=False))
    line = alt.Chart(series).mark_line(interpolate="step-after",strokeWidth=2.5).encode(
        x=axis,y=alt.Y("Mbps:Q",title="Mb/s"),
        color=alt.Color("Signal:N",legend=alt.Legend(orient="bottom",title=None),
            scale=alt.Scale(domain=["Demand","Always","Candidate"],range=["#fec975","#86afff","#51e2c8"])),
        strokeDash=alt.StrokeDash("Signal:N",sort=["Demand","Always","Candidate"]),
        tooltip=["Signal","second","Mbps"])
    cursor = alt.Chart(pd.DataFrame({"second":[t]})).mark_rule(color="white").encode(x=axis)
    st.altair_chart((line+cursor).properties(height=228),width="stretch")
    states = pd.DataFrame([dict(cell=f"T{k+1}",second=r["t"],end=r["t"]+1,
               state="ON" if v==0 else "ASLEEP" if v<0 else "WAKING",watts=r["watts"][k])
               for r in rows for k,v in enumerate(r["state"])])
    bars = alt.Chart(states).mark_rect().encode(x=axis,x2="end:Q",
        y=alt.Y("cell:N",title=None),color=alt.Color("state:N",legend=alt.Legend(orient="bottom",title=None),
        scale=alt.Scale(domain=["ON","ASLEEP","WAKING"],range=["#38c7ae","#4c617a","#f4b15d"])),
        tooltip=["second","cell","state","watts"])
    st.altair_chart((bars+cursor).properties(height=190),width="stretch")


@st.cache_data(show_spinner="Checking study traces and replay…",max_entries=4)
def checked_decision(root: Path, mode: str, evidence_digest: str):
    return decide(root,mode)


def show_guard(root: Path=ROOT):
    st.title("ChangeGuard")
    st.caption("OFFLINE POLICY REVIEW　 /　 Prism District · synthetic traffic · modeled service and power")
    if not (root/"benchmark.csv").is_file():
        st.info("Run the ChangeGuard freeze, benchmark and search commands in docs/CHANGEGUARD.md.")
        return
    mode = st.sidebar.radio("Sleep controller",["guarded","fixed"])
    kind = st.sidebar.radio("Evidence",["Reduced failure","Original failure","Benchmark panel"])
    try:
        plan = frozen(root)
        paths = [p for folder in (root,root/mode) for p in folder.iterdir() if p.is_file()]
        pins = [(str(p),sha256(p.read_bytes()).hexdigest()) for p in sorted(paths)]
        decision = checked_decision(root,mode,sha256(json.dumps(pins).encode()).hexdigest())
        all_rows = pd.read_csv(root/"benchmark.csv")
    except (OSError,KeyError,ValueError,TypeError,IndexError,ArithmeticError,BadZipFile,StopIteration,EOFError):
        st.warning("INSUFFICIENT EVIDENCE · Verify the study files and run the CLI gate.")
        return
    n,total = decision["failed_panels"],decision["panels"]
    if n:
        st.markdown(f":red-badge[REJECT]　 **{n} / {total} benchmark panels** breached a limit versus always-on. Offline recommendation only.")
    elif decision["recommendation"]=="REJECT":
        st.error("Reject for lab review. A search counterexample exists outside the benchmark.")
    else:
        st.markdown(":green-badge[APPROVE FOR LAB REVIEW]　 No benchmark breaches. No deployment action.")
    folder = root/mode
    bundle = folder/"replay.zip"
    if kind=="Benchmark panel":
        panels = json.loads((root/"panels.json").read_bytes())
        k = st.sidebar.selectbox("Scenario",range(len(panels)),format_func=lambda i:
              f"{panels[i]['scenario']['geometry']} / {panels[i]['scenario']['traffic_seed']} / "+
              ("Shock" if panels[i]["shock"] else "Regular"))
        panel = panels[k]
        s,events = panel["scenario"],panel["events"]
        a,b = panel["policies"]["always"],panel["policies"][mode]
    elif bundle.exists():
        obj = read_bundle(bundle)
        if obj["experiment"]["plan"]!=plan or obj["policies"]["candidate"]!=mode:
            raise ValueError("Replay does not match benchmark plan")
        reduced = kind=="Reduced failure"
        pair = obj["result" if reduced else "original"]
        a,b,s = pair["baseline"],pair["candidate"],obj["scenario"]
        events = obj["events" if reduced else "original_events"]
        st.sidebar.download_button("Download replay ZIP",bundle.read_bytes(),f"{mode}-replay.zip")
        st.sidebar.caption(f"Target · {LABEL[obj['provenance']['target']]} · {len(obj['original_events'])} → {len(obj['events'])} events")
    else:
        st.info("No saved counterexample for this controller. Select Benchmark panel.")
        return
    delta,bad = differences(a["metrics"],b["metrics"],plan["max_loss"])
    st.markdown(f"**Always-on → {mode.title()}**　 ·　 {kind}　 ·　 Geometry {s['geometry']}　 ·　 Traffic {s['traffic_seed']}")
    cols = st.columns(4)
    for col,k,unit in zip(cols,["served_pct","energy_wh","low_ue_s","missing_ue_s"],[" pp"," Wh"," UE·s"," UE·s"]):
        col.metric(LABEL[k],f"{b['metrics'][k]:.2f}",f"{delta[k]:+.2f}{unit}",
                   delta_color="normal" if k=="served_pct" else "inverse",border=True)
    aa,bb = a["timeline"],b["timeline"]
    locations = [(t,i,*s["xy_m"][t][i]) for t,(u,v) in enumerate(zip(aa,bb)) for i in affected(u,v)]
    first = locations[0][0] if locations else 0
    key = (mode,kind,s["geometry"],s["traffic_seed"],len(events))
    if st.session_state.get("guard_selection")!=key:
        st.session_state.update(guard_selection=key,guard_t=first,guard_play=False)
    l,r = st.columns([1.1,3])
    if l.button("Pause" if st.session_state.guard_play else "▶ Play counterexample" if kind!="Benchmark panel" else "▶ Play panel",
                type="primary",width="stretch"):
        st.session_state.guard_play = not st.session_state.guard_play
        if st.session_state.guard_play:
            st.session_state.guard_t = max(0,first-2)
        st.rerun()
    if not st.session_state.guard_play:
        pick = r.slider("Inspect second",0,len(bb)-1,st.session_state.guard_t,label_visibility="collapsed",
                        key=f"guard_scrub_{key}")
        st.session_state.guard_t = pick
    else:
        r.caption("Playing from two seconds before the first affected UE · 2× simulated time")

    @st.fragment(run_every=.5 if st.session_state.guard_play else None)
    def player():
        t = st.session_state.guard_t
        loss = affected(aa[t],bb[t])
        left,right = st.columns([1,1.5])
        with left:
            st.image(street_map(s,t,bb[t],loss),width="stretch")
            st.caption("Coral = affected UE · mint = other active UE · gray = idle UE. Trails show the last 5 s.")
        with right:
            timeline(bb,aa,t)
            st.caption(f"t = {t} s　 /　 affected users: "+(", ".join(f"U{i}" for i in loss) or "none"))
        if st.session_state.guard_play:
            st.session_state.guard_t = (t+1)%len(bb)
    player()
    st.subheader("Acceptance limits")
    st.caption("Δ = candidate minus always-on. Loss means a decrease in service or throughput, or an increase in any other gated KPI.")
    st.dataframe(pd.DataFrame([{"KPI":LABEL[k],"Always":a["metrics"][k],"Candidate":b["metrics"][k],
        "Δ":delta[k],"Allowed loss":plan["max_loss"].get(k),
        "Gate":"FAIL" if k in bad else "PASS" if k in plan["max_loss"] else "Report only"}
        for k in LABEL]),hide_index=True,width="stretch")
    with st.expander("Affected locations and arrival events"):
        st.caption("Locations indicate new low or missing samples or less delivered traffic. Limits apply to the complete panel.")
        st.dataframe(pd.DataFrame(locations,columns=["Second","UE","X (m)","Y (m)"]),hide_index=True)
        st.dataframe(events,hide_index=True)
    with st.expander("Benchmark and discovery evidence"):
        st.dataframe(all_rows,hide_index=True)
        st.download_button("Benchmark CSV",(root/"benchmark.csv").read_bytes(),"benchmark.csv")
        if (folder/"summary.json").exists():
            st.dataframe(pd.DataFrame(json.loads((folder/"summary.json").read_bytes())).T)
            st.download_button("Search trials",(folder/"trials.csv").read_bytes(),"trials.csv")
            st.download_button("Search events",(folder/"attempts.json").read_bytes(),"attempts.json")
        st.json(plan,expanded=False)
    st.caption("Sionna RT / LLVM · offline model only · AODT worker unavailable · no network actuation")
