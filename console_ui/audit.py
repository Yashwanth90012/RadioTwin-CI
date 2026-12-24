"""Read-only inspection of one locally pinned audit case at a time."""
import json
import pandas as pd
import streamlit as st

from changeguard.audit import DEFAULT, inventory
from changeguard.incident import verify

STATUS = ["PASS","REJECT","INSUFFICIENT EVIDENCE"]


def show():
    st.caption("CHANGEGUARD   /   CG-AUDIT-01     •     SYNTHETIC   /   OFFLINE")
    st.title("Reliability audit")
    try:
        rows = inventory(DEFAULT)
        if not rows:
            raise ValueError("No cases")
    except (OSError,ValueError,KeyError,TypeError):
        st.warning("INSUFFICIENT EVIDENCE · Missing or changed study inventory. Verify the local study.")
        st.code("python -m changeguard.audit verify")
        return
    selection = st.sidebar.radio("Recorded outcome",STATUS,index=1)
    options = sorted((r for r in rows if r["exit"]==STATUS.index(selection)),
                     key=lambda r:r["category"]!="reduced")
    if not options:
        st.info("No cases in this group.")
        return
    category = st.sidebar.selectbox("Evidence family",list(dict.fromkeys(r["category"] for r in options)))
    cases = {r["name"]:r for r in options if r["category"]==category}
    name = st.sidebar.selectbox("Incident",list(cases))
    pin = cases[name]["sha256"]
    st.sidebar.caption("Only the selected case is rechecked here. The index includes deliberate faults and repeated search attempts.")
    st.sidebar.caption("Local digests check integrity. Keep trusted copies separately.")
    st.markdown(f"**{category.title()}**　 /　 `{name}`　 /　 Always-on comparator")
    try:
        raw = (DEFAULT/"incidents"/(name+".json")).read_bytes()
        check = verify(raw,pin)
        if bool(check["failed"])!=bool(cases[name]["exit"]) or selection==STATUS[2]:
            raise ValueError("Recorded outcome disagrees with replay")
    except (OSError,KeyError,ValueError,IndexError,ArithmeticError,TypeError) as error:
        reason = "Missing incident file" if isinstance(error,OSError) else str(error)
        st.warning(f"INSUFFICIENT EVIDENCE  ·  Withhold decision  ·  {reason}")
        st.write("Affected UEs and KPI deltas cannot be verified. Restore the original evidence and compare against the trusted digest.")
        st.code(pin)
        st.download_button("Download diagnostic",json.dumps(dict(name=name,expected_sha256=pin,
                           reason=reason,recommendation="WITHHOLD")),name+"-diagnostic.json")
        return
    doc = json.loads(raw)
    result,s = doc["result"],doc["scenario"]
    a,b = [result[k]["timeline"] for k in ("baseline","candidate")]
    failed = check["failed"]
    if failed:
        st.error("REJECT  ·  "+", ".join(failed))
    else:
        st.success("PASS  ·  Eligible for lab review on this case only")
    st.caption(f"{s['topology'].title()}  •  {s['policy']} candidate  •  seed {s['geometry_seed']}  •  "
               f"{s['network']['capacity_mbps']} Mb/s per cell  •  {s['network']['wake_s']} s wake delay")
    impacts = []
    for x,y in zip(a,b):
        for i,(v,w) in enumerate(zip(x["served"],y["served"])):
            if not y["demand"][i]:
                continue
            issues = []
            if v>w+1e-10:
                issues.append("service loss")
            if y["demand"][i] and y["sinr_db"][i] is None and x["sinr_db"][i] is not None:
                issues.append("missing")
            elif y["sinr_db"][i] is not None and y["sinr_db"][i]<0<= (x["sinr_db"][i] if x["sinr_db"][i] is not None else -1):
                issues.append("low SINR")
            t = x["t"]
            if t and y["cell"][i]>=0 and b[t-1]["cell"][i]>=0 and y["cell"][i]!=b[t-1]["cell"][i]:
                if min(a[t-1]["cell"][i],x["cell"][i])<0 or a[t-1]["cell"][i]==x["cell"][i]:
                    issues.append("extra switch")
            if issues:
                px,py = s["xy_m"][t][i]
                impacts.append({"Time (s)":t,"UE":i,"Observation":", ".join(issues),
                                "Loss (Mb/s)":max(0,v-w),"x (m)":px,"y (m)":py})
    left,right = st.columns([1.45,1])
    with left:
        st.subheader("Offered and served traffic · Mb/s")
        chart = pd.DataFrame({"Offered":[sum(t["demand"]) for t in a],
                 "Always-on":[sum(t["served"]) for t in a],"Candidate":[sum(t["served"]) for t in b]})
        st.line_chart(chart,x_label="Elapsed time (s)",color=["#55dec3","#ff987f","#94acdd"],height=245)
    with right:
        st.subheader("Affected UEs · candidate regressions")
        if impacts:
            st.dataframe(pd.DataFrame(impacts),hide_index=True,height=215)
        else:
            st.caption("No additional service loss, low or missing estimate, or extra switch observed.")
        st.caption("Active UEs only. IDs start at zero. Locations use synthetic local coordinates.")
    st.subheader("Acceptance limits")
    table = []
    for k,unit in doc["units"].items():
        v,w = [result[key]["metrics"][k] for key in ("baseline","candidate")]
        table.append({"KPI":k,"Baseline":v,"Candidate":w,"Δ candidate":w-v,
                      "Max loss":doc["limits"][k],"Loss unit":unit,"Gate":"REJECT" if k in failed else "PASS"})
    st.dataframe(pd.DataFrame(table),hide_index=True,width="stretch")
    st.caption("Lower service % or p05 throughput counts as loss. For all other limits an increase counts as loss. Energy is modeled.")
    st.download_button("Download incident JSON",raw,name+".json","application/json",on_click="ignore")
    st.code(f"python -m changeguard.gate --incident {name}.json --sha256 {pin}")
