"""Local-only demonstration extension to ChangeGuard. Run from project root."""
import json,subprocess
from pathlib import Path
import pandas as pd
import streamlit as st
from engine import fresh,discover
from console_ui.guard import street_map,affected,timeline
from release_evidence import calibration

st.set_page_config(page_title="ChangeGuard",layout="wide")
st.html("""<style>
.stMainBlockContainer{padding:3.2rem 4rem 1rem;max-width:1460px}
[data-testid=stSidebar]{background:#101e2e}
[data-testid=stSidebar] label{padding:7px 0}
[data-testid=stMetric]{background:#112337;padding:14px 18px;border-radius:10px}
[data-testid=stMetricValue]{color:#74edda;font-weight:600}
h1{font-size:2.2rem!important;letter-spacing:-1px}
.rtab{width:100%;border-collapse:collapse;background:#0f1e30;font-size:18px}
.rtab td,.rtab th{padding:12px 17px;text-align:right;border-bottom:1px solid #273c50;font-variant-numeric:tabular-nums}
.rtab th{color:#a6c0d4;background:#172c40;font-size:16px}
.rtab td:first-child,.rtab th:first-child{text-align:left}
.rtab .fail{color:#ff9b87;background:#281f28}
.rtab .pass{color:#65e0c9}
.rtab .sel{background:#154246}
</style>""")
st.sidebar.markdown("## :green[◈]　RadioTwin CI")
st.sidebar.caption("v2　 /　 LOCAL RESEARCH")
page=st.sidebar.radio("Workspace",["New simulation","Street replay","KPI comparison","Failure discovery","Reduced replay","Energy validation","SDK verification"],label_visibility="collapsed")
st.sidebar.divider()
st.sidebar.warning("Research candidate  ·  Security release on hold")
S=st.session_state
def header(a,b):
    st.caption("CHANGEGUARD    /    "+a)
    st.title(b)
def metrics(items):
    for c,(a,b) in zip(st.columns(len(items)),items):
        c.metric(a,b)
def table(header,items):
    html='<table class="rtab"><tr>'+''.join('<th>'+h+'</th>' for h in header)+'</tr>'
    for cls,values in items:
        html+=f'<tr class="{cls}">'+''.join(f'<td>{v}</td>' for v in values)+'</tr>'
    st.html(html+'</table>')
if page=="New simulation":
    header("SYNTHETIC    /    CPU","Prism District")
    st.write("Run the existing Sionna RT engine on original geometry. Compare both policies on the same arrivals and paths.")
    metrics([("Geometry seed","2101"),("Traffic seed","401"),("Users","10"),("Duration","48 s")])
    a,b=st.columns(2)
    a.selectbox("Baseline",["Always on"])
    mode=b.selectbox("Candidate",["Fixed threshold","Guarded sleep"])
    shock=st.toggle("Inject traffic burst")
    if shock:
        st.info("Seconds 24–29 inclusive   •   +10 Mb/s per user   •   +100 Mb/s in total")
    else:
        st.caption("Seeded background arrivals only")
    st.caption("3.5 GHz   /   18 Mb/s per cell   /   3 s wake delay   /   5 s quiet window for guarded sleep")
    if st.button("Run paired simulation",type="primary"):
        progress=st.progress(0,"Creating a new output directory")
        data,dest,pin=fresh(lambda n,msg:progress.progress(n,msg),"guarded" if mode=="Guarded sleep" else "fixed",shock)
        S.last=data
        S.clock=18
        S.running=False
        st.success(f"Saved {dest.name}   •   {len(data['events'])} arrivals   •   {len(data['pair']['failed'])} KPI violations")
        st.caption("Paired evidence   /   SHA-256   "+pin)
if page in ["KPI comparison","Street replay"]:
    if "last" not in S:
        st.info("Run a simulation first.")
        st.stop()
    data=S.last
    r=data["pair"]
    mode=data["mode"].title()
    a,b=[r[k]["metrics"] for k in ("baseline","candidate")]
    st.sidebar.caption("Prism District  /  2101 · 401")
    st.sidebar.write("Always on  →  "+mode)
    st.sidebar.write("Burst enabled" if data["shock"] else "Background only")
    if page=="Street replay":
        header("SYNTHETIC    /    SAVED CPU RUN","Street replay")
        l,c,h=st.columns([1,1,3])
        if l.button("Pause" if S.running else "Play 2×",type="primary"):
            S.running=not S.running
            st.rerun()
        if c.button("Burst onset",disabled=not data["shock"]):
            S.running=False
            S.clock=24
        h.caption("Replay at 2× when playing   •   Coral markers indicate affected users")
        @st.fragment(run_every=.5 if S.running else None)
        def show():
            t=S.clock
            aa,bb=[r[k]["timeline"] for k in ("baseline","candidate")]
            row=bb[t]
            left,right=st.columns([1,1.38])
            left.image(street_map(data["scenario"],t,row,affected(aa[t],row)),width="stretch")
            with right:
                def state(x):
                    return "SLEEP" if x<0 else (f"WAKE · {x} s" if x>0 else "ON")
                st.markdown("　 ".join(f"**T{i+1}** :{'orange' if v else 'green'}-badge[{state(v)}]" for i,v in enumerate(row["state"])))
                timeline(bb,aa,t)
                active=[v for v,q in zip(row["sinr_db"],row["demand"]) if q>0 and v is not None]
                sinr=f"{min(active):.1f} dB" if active else "—"
                st.markdown(f"**{t} s**   /   Demand **{sum(row['demand']):g}**   /   Served **{sum(row['served']):.1f} Mb/s**   /   Min SINR **{sinr}**")
            if S.running:S.clock=(t+1)%48
        show()
    else:
        header("SYNTHETIC    /    PAIRED RESULTS","Policy comparison")
        choice=st.radio("Focus",["Service","Modeled energy","Quality","Gate violations"],horizontal=True,label_visibility="collapsed")
        fail=r["failed"]
        if fail:st.error(f"REJECT   /   {len(fail)} limits exceeded   •   loss measured against always-on   •   48 seconds")
        else:st.success("No violation for this pair")
        labels={"served_pct":"Served demand (%)","rejected_mbit":"Rejected (Mbit)","energy_wh":"Modeled energy (Wh)","p05_mbps":"P5 rate (Mb/s)","handovers":"Handovers","low_ue_s":"Low SINR (UE·s)","missing_ue_s":"Missing (UE·s)","interruption_ue_s":"Interrupted (UE·s)"}
        items=[]
        for i,(k,n) in enumerate(labels.items()):
            limit=data["limits"].get(k)
            loss=r["delta"][k]*(-1 if k in ("served_pct","p05_mbps") else 1)
            result="FAIL" if k in fail else "PASS" if limit is not None else "Report"
            sel=(i<2 and choice=="Service" or i==2 and choice=="Modeled energy" or i>=3 and choice=="Quality")
            cls="fail" if k in fail else "pass" if choice=="Gate violations" else "sel" if sel else ""
            if sel:cls="sel"
            items.append((cls,[n,f"{a[k]:.2f}",f"{b[k]:.2f}",f"{loss:+.2f}",("—" if limit is None else str(limit)+(" pp" if k=="served_pct" else "")),result]))
        table(["KPI","Always on",mode,"Loss","Max loss","Gate"],items)
        st.caption("Positive loss indicates degradation. P5 uses active UE-seconds. Finite SINR below 0 dB is counted separately from missing estimates.")
if page=="Failure discovery":
    header("SYNTHETIC    /    CG-AUDIT-01","Counterexample search")
    st.write("Engineered quiet window   •   40 seconds   •   9 users   •   target loss above 2 percentage points of served demand")
    metrics([("Geometry seed","19101"),("Random budget","16 pairs"),("Guided budget","16 pairs")])
    if st.button("Search and reduce",type="primary"):
        with st.spinner("Running 32 comparisons and testing deletions…"):
            S.search=discover()
    if "search" in S:
        rows,bundle,pin,count,calls,counts=S.search
        items=[]
        for arm in ["random","guided"]:
            hits=[x["step"] for x in rows if x["arm"]==arm and x["hit"]]
            items.append(("sel" if arm=="guided" else "",[arm.title(),16,hits[0] if hits else "No hit",len(hits),str(counts[arm])+" / 24"]))
        table(["Search","Pairs","First hit","Hits on this seed","Frozen trials with a hit"],items)
        st.caption("Guidance favors longer idle gaps. Repeated proposals may reproduce the same failure. Other scenarios can behave differently.")
        reduced=json.loads(bundle)["scenario"]
        st.success(f"Guided trial 00   /   {count} arrivals → {len(reduced['events'])}   •   {calls} deletion tests   •   violation reproduced")
        st.caption("Single-event deletion for one target   /   incident guided-00-06-reduced   /   SHA-256 "+pin[:20]+"…")
        st.download_button("Download verified JSON",bundle,"guided-00-06-reduced.json","application/json",on_click="ignore")
if page=="Reduced replay":
    from release_evidence import policy
    doc,raw,check=policy()
    if "search" in S and raw!=S.search[1]:raise ValueError("Reduced evidence differs")
    header("SYNTHETIC    /    GUIDED-00-06-REDUCED","Single-arrival replay")
    st.error("REJECT   /   Served demand and P5 throughput   •   Evidence hash and both policies verified")
    if st.button("Replay incident",type="primary"):S.reduced_t=18
    @st.fragment(run_every=.62 if "reduced_t" in S else None)
    def trace():
        t=S.get("reduced_t",20)
        aa,bb=[doc["result"][k]["timeline"] for k in ("baseline","candidate")]
        j=doc["scenario"]["events"][0]["ue"]
        metrics([("Simulation clock",f"{t} s"),("User "+str(j)+" · demand",f"{bb[t]['demand'][j]:g} Mb/s"),("Always on",f"{aa[t]['served'][j]:.2f} Mb/s"),("Guarded",f"{bb[t]['served'][j]:.3f} Mb/s")])
        timeline(bb,aa,t)
        if t<25 and "reduced_t" in S:S.reduced_t+=1
    trace()
    st.caption("Accelerated trace   /   Active UE 2   /   x and y positions recorded in incident JSON")
if page=="Energy validation":
    header("MEASURED    /    EXPLORATORY CALIBRATION","Energy versus traffic load")
    report=calibration()
    st.write("Zenodo Dataset 01   •   three shared sector radios + Baseband 02   •   15-minute intervals")
    import altair as alt
    d=pd.read_csv("rc-output/aggregate/scores.csv")
    d=d[d.split=="new_sites"]
    base=alt.Chart(d).encode(x=alt.X("load_mb:Q",title="Reported traffic (MB per 15 min)"),y=alt.Y("observed:Q",title="Equipment energy (Wh per 15 min)"))
    st.altair_chart((base.mark_circle(size=23,opacity=.42,color="#44ddc7")+base.mark_line(color="#ffbc75",strokeWidth=3).encode(y="estimate_wh:Q")).properties(height=350),width="stretch")
    st.markdown(":green[●]  Measured observations　 :orange[━]  Aggregate fit　 /　 Four unfamiliar stations · transfer withheld")
    st.caption("Lehoczký et al. (2026)   •   10.5281/zenodo.17815388   •   CC BY 4.0   •   aggregated and fitted")
if page=="SDK verification":
    header("NVIDIA AERIAL OMNIVERSE DIGITAL TWIN    /    OPTIONAL","SDK configuration check")
    st.write("Local Python client   /   YAML export and round-trip   /   no worker requests")
    if st.button("Check local SDK",type="primary"):
        p=subprocess.run([str(Path.home()/".venvs/aodt-client/bin/python"),"verify_aodt.py"],timeout=45,capture_output=True,text=True)
        if p.returncode:st.error("Configuration check unavailable")
        else:S.sdk=[json.loads(x) for x in p.stdout.splitlines()]
    if "sdk" in S:
        table(["Client","Radio IDs","UE IDs","Seed","Channels","Round-trip"],[("pass",[r["api"],str(r["rus"]),str(r["ues"]),r["seed"],str(r["channels"]),r["config"]]) for r in S.sdk])
        st.warning(S.sdk[0]["worker"]+"    /    GPU simulation unverified")
        st.caption("Offline prototype   •   Requires authorized lab validation   •   No network actuation")
