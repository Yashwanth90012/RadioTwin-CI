from pathlib import Path
from dataclasses import asdict
import json, hashlib,tempfile
from changeguard.study import frozen,ROOT,Network,scenario,traffic,compare,maps,canonical
from changeguard.audit import locked,inventory
from changeguard.challenge import searches,minimize
from changeguard.incident import compute,verify,document

DIR=Path("rc-output/film")
def save(folder,name,data):
    raw=canonical(data)
    (folder/name).write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()

def fresh(progress,mode="guarded",shock=True):
    plan=frozen(ROOT)
    plan["geometry_seeds"]=[2101]
    dest=Path(tempfile.mkdtemp(prefix="prism-",dir=DIR))
    progress(10,"Building Prism District  •  geometry 2101")
    save(dest,"inputs.json",dict(plan=plan,seed=401,candidate=mode,burst=shock))
    progress(22,"Sionna RT on LLVM  •  tracing three transmitters")
    bank=maps(dest,plan)
    progress(68,"Validating street paths  •  10 users")
    net=Network(**plan["network"])
    s=scenario(bank,2101,401,net)
    events=traffic(401,net,shock)
    progress(80,"Evaluating paired service and energy")
    r=compare(s,events,plan,mode)
    progress(94,"Replaying both policies and checking evidence")
    if r!=compare(s,events,plan,mode):raise ValueError("Replay mismatch")
    data=dict(scenario=s,events=[asdict(e) for e in events],pair=r,mode=mode,limits=plan["max_loss"],shock=shock)
    pin=save(dest,"paired.json",data)
    progress(100,"Paired run complete  •  deterministic replay matched")
    return data,dest,pin

def discover():
    path=Path("audit-output")
    plan=locked(path)
    records=inventory(path)
    if hashlib.sha256((path/"index.json").read_bytes()).hexdigest()!="f60457fec19a6724eb7b127178baf59a46a05277bfc5b35ee6a06eef216e83d8":raise ValueError("Unexpected challenge")
    bank={r['name']:r for r in records}
    rows=[]
    sample=None
    for trial,arm,step,spec,res,score in searches(plan):
        if trial>0:break
        key=f"{arm}-00-{step:02}"
        if hashlib.sha256(canonical(document(spec,plan["max_loss"],res))).hexdigest()!=bank[key]["sha256"]:raise ValueError("Search drift")
        hit="served_pct" in res["failed"]
        rows.append(dict(arm=arm,step=step,loss=-res["delta"]["served_pct"],hit=hit))
        if hit and sample is None:sample=spec
    reduced,calls=minimize(sample,plan)
    bundle=canonical(document(reduced,plan["max_loss"],compute(reduced,plan["max_loss"])))
    pin=bank["guided-00-06-reduced"]["sha256"]
    verify(bundle,pin)
    counts={arm:len({r["trial"] for r in records if r["category"]=="proposal" and r["arm"]==arm and r["hit"]}) for arm in ["random","guided"]}
    return rows,bundle,pin,len(sample["events"]),calls,counts

if __name__=="__main__":
    data,folder,pin=fresh(print)
    print(folder,pin)
    for k in ["baseline","candidate"]:print(data["pair"][k]["metrics"])
    print(data["pair"]["failed"])
    print([(r['t'],r['state'],round(sum(r['demand']),1),round(sum(r['served']),1)) for r in data["pair"]["candidate"]["timeline"][18:30]])
    print(discover()[2:])
