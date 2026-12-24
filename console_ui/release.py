"""Evidence boundaries for an offline operator review."""
import pandas as pd
import streamlit as st

from bridge import OUT, PLAN
from release_evidence import calibration,policy

ERRORS = (OSError,ValueError,KeyError,IndexError,TypeError,StopIteration,ArithmeticError)


def show():
    st.caption("CHANGEGUARD    /    RESEARCH CANDIDATE    /    OFFLINE")
    st.title("Operator review")
    st.markdown(":orange-badge[RELEASE HOLD]　 Dependency advisory and rights approval outstanding.")
    st.caption("A model fit cannot override a replay breach or establish a policy benefit.")
    with st.container(border=True):
        st.markdown(":red-badge[HYPOTHETICAL]　 **Policy gate · guarded versus always-on**")
        try:
            doc,raw,decision = policy()
        except ERRORS as exc:
            st.warning(f"INSUFFICIENT EVIDENCE · Cannot verify incident. {exc}")
            st.code("python -m changeguard.audit verify")
        else:
            r = doc["result"]
            st.error("REJECT · Reduced synthetic replay breached "+", ".join(decision["failed"]))
            table = []
            for k in decision["failed"]:
                table.append({"KPI":k,"Always-on":r["baseline"]["metrics"][k],
                   "Guarded":r["candidate"]["metrics"][k],"Loss":-r["delta"][k],
                   "Limit":doc["limits"][k],"Loss unit":doc["units"][k]})
            st.dataframe(pd.DataFrame(table),hide_index=True)
            st.caption("40 s simulation · "+PLAN["incident"]+" · Inspect affected UEs in Reliability Audit.")
            st.download_button("Download verified incident",raw,PLAN["incident"]+".json")
    try:
        d = calibration()
    except ERRORS as exc:
        st.warning(f"INSUFFICIENT EVIDENCE · Cannot verify measured calibration. {exc}")
        st.code("python -m measured fetch\npython -m measured run\npython bridge.py")
        return
    st.markdown(":blue-badge[MEASURED]　 [Zenodo Dataset 01](https://doi.org/10.5281/zenodo.17815388) · Lehoczký et al. · CC BY 4.0")
    st.caption("Three shared sector radios + Baseband 02 · 15 minutes · historical load and energy. Source and study digests verified.")
    split = st.sidebar.radio("Calibration cohort",["new_sites","future"],
             format_func=lambda s:"Unfamiliar stations" if s=="new_sites" else "Later observations")
    st.markdown(":green-badge[CALIBRATED]　 **Exploratory aggregate estimates**")
    m = next(x for x in d["metrics"] if x["split"]==split and x["model"]=="estimate_wh")
    q = pd.read_csv(OUT/"scores.csv").query("split == @split")
    if m["withheld"]==m["n"]:
        st.warning("INSUFFICIENT EVIDENCE · No station calibration history. All estimates are diagnostic only.")
    else:
        st.info(f'{m["withheld"]} observations withheld for load support. Remaining estimates are for descriptive review only.')
    intervals = pd.DataFrame(d["intervals"]).query("split == @split").drop(columns="split")
    for col,title,val in zip(st.columns(4),["Intervals","Stations","MAE · Wh","Withheld"],
                             [m["n"],m["sites"],round(m["mae"],2),m["withheld"]]):
        col.metric(title,val)
    intervals[["coverage","worst_station"]] *= 100
    st.dataframe(intervals.rename(columns={"method":"90% interval","coverage":"Coverage (%)",
        "worst_station":"Worst station (%)","width_wh":"Full width (Wh)"}).round(2),hide_index=True)
    st.caption("All rows scored, including withheld cases. Wider bands can mask poor transfer at individual stations.")
    station = st.sidebar.selectbox("Station",sorted(q.group.unique()))
    site = q[q.group==station].copy()
    site["time"] = pd.to_datetime(site.time)
    st.subheader("Observed and fitted equipment energy · Wh / 15 min")
    st.line_chart(site.set_index("time")[["observed","estimate_wh"]],color=["#64b7ff","#53e5c1"],height=230)
    st.caption("Review source samples and forecast misses in Measured traces. Station-specific fit is unavailable for unfamiliar sites.")
    with st.expander("Withheld observations and reasons"):
        st.dataframe(site[site.withheld_reason.notna()],hide_index=True)
    st.markdown(":red-badge[HYPOTHETICAL]　 **900-second all-on sensitivity check**")
    st.caption("Illustrative three-cell simulator and aggregate reference at matching numeric MB only. No verified mapping or policy savings.")
    st.dataframe(pd.DataFrame(d["hypothetical"])[["served_mb","illustrative_wh","exploratory_reference_wh","status"]],hide_index=True)
    st.caption("Watt coefficients remain illustrative. Report contains ±25% all-on sensitivity cases.")
    st.download_button("Download calibration report",(OUT/"report.json").read_bytes(),"aggregate-01.json")
