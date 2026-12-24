"""Write-once offline protocol, evidence and verification CLI."""
import argparse
from datetime import datetime, timezone
from importlib.metadata import version
import json
from pathlib import Path
import platform
import subprocess
import sys

from .challenge import controls, panels, searches, minimize
from .incident import PLAN, check, compute, digest, document, verify
from .study import canonical, write, table

DEFAULT = Path("audit-output")
FILES = [Path("changeguard")/(k+".py") for k in ("audit","challenge","incident","network",
         "study","gate","assurance")]+[Path("radiotwin/radio.py"),Path("docs/AUDIT_PROTOCOL.md"),PLAN]


def identity():
    return {str(p):digest(p.read_bytes()) for p in FILES}


def freeze(root):
    root.mkdir(exist_ok=False,parents=True)
    write(root/"preregistration.json",dict(plan=json.loads(PLAN.read_bytes()),sources=identity(),
          frozen_utc=datetime.now(timezone.utc).isoformat(),python=platform.python_version(),
          packages={n:version(n) for n in ("numpy","pandas")}))
    print("Protocol SHA-256",digest((root/"preregistration.json").read_bytes()))


def locked(root):
    manifest = json.loads((root/"preregistration.json").read_bytes())
    check(manifest["sources"]==identity() and manifest["plan"]==json.loads(PLAN.read_bytes()),
          "Protocol drift. Start a new study.")
    return manifest["plan"]


def execute(root):
    plan = locked(root)
    limits = plan["max_loss"]
    evidence = root/"incidents"
    evidence.mkdir()
    records = []
    def save(name,category,case,r,defect="",**extra):
        doc = document(case,limits,r)
        raw = canonical(doc)
        pin = digest(raw)
        file = evidence/(name+".json")
        if defect=="changed_bytes":
            raw += b" "
        if defect=="inconsistent":
            doc["result"]["candidate"]["metrics"]["served_pct"]-=1
            raw = canonical(doc)
            pin = digest(raw)
        if defect!="missing":
            with file.open("xb") as handle:
                handle.write(raw)
        try:
            decision = verify(file.read_bytes(),pin)
            code = int(bool(decision["failed"]))
            reason = ", ".join(decision["failed"])
        except (ValueError,OSError) as exc:
            code,reason = 2,"Missing file" if isinstance(exc,OSError) else str(exc)
        records.append(dict(name=name,category=category,sha256=pin,exit=code,reason=reason,**extra))
        return code

    for i,(label,expected,case) in enumerate(controls(plan)):
        name = f"{label}-{case['geometry_seed']}"
        save(name,"control",case,compute(case,limits),label,label=label,expected=expected)
    for i,case in enumerate(panels(plan)):
        r = compute(case,limits)
        save(f"panel-{i:03}","panel",case,r,policy=case["policy"],topology=case["topology"],
             geometry=case["geometry_seed"],traffic=case["traffic_seed"],load=case["load"],
             wake=case["network"]["wake_s"],capacity=case["network"]["capacity_mbps"],
             delta=r["delta"])
    hits = set()
    for trial,arm,step,case,r,score in searches(plan):
        name = f"{arm}-{trial:02}-{step:02}"
        target = plan["search"]["target"]
        hit = target in r["failed"]
        save(name,"proposal",case,r,trial=trial,arm=arm,step=step,hit=hit,score=score,gap=case["gap"])
        if hit and (trial,arm) not in hits:
            hits.add((trial,arm))
            reduced,calls = minimize(case,plan)
            save(name+"-reduced","reduced",reduced,compute(reduced,limits),
                 original=name,trial=trial,arm=arm,tests=calls,events=len(reduced["events"]))
    write(root/"index.json",records)
    write(root/"inventory.json",{k:digest((root/k).read_bytes()) for k in ("index.json","preregistration.json")})
    print("Inventory SHA-256",digest((root/"inventory.json").read_bytes()),len(records),"records")


def inventory(root):
    locked(root)
    pins = json.loads((root/"inventory.json").read_bytes())
    check(set(pins)=={"index.json","preregistration.json"} and
          all(digest((root/k).read_bytes())==v for k,v in pins.items()),"Index or protocol changed")
    records = json.loads((root/"index.json").read_bytes())
    check(len({r["name"] for r in records})==len(records),"Duplicate IDs")
    return records


def test_cli(root):
    rows = []
    for r in inventory(root):
        if r["category"]!="control":
            continue
        path = root/"incidents"/(r["name"]+".json")
        p = subprocess.run([sys.executable,"-m","changeguard.gate","--incident",str(path),
                            "--sha256",r["sha256"]],text=True,capture_output=True,timeout=60)
        result = json.loads(p.stdout)
        check(result["recommendation"]==["APPROVE_FOR_LAB_REVIEW","REJECT","WITHHOLD"][p.returncode],
              "Exit code and actual recommendation disagree")
        rows.append(dict(control=r["name"],expected=r["expected"],actual=p.returncode))
    table(root/"exit-codes.csv",rows)
    print(len(rows),"control subprocesses")
    check(all(r["expected"]==r["actual"] for r in rows),"Control misclassification")


def recheck(root):
    plan = locked(root)
    records = inventory(root)
    by_name = {r["name"]:r for r in records}
    matched = withheld = 0
    for r in records:
        file = root/"incidents"/(r["name"]+".json")
        if r.get("expected")==2:
            try:
                verify(file.read_bytes(),r["sha256"])
            except (ValueError,OSError):
                check(r["exit"]==2,"Inconsistent withholding")
                withheld += 1
                continue
            raise ValueError("Invalid evidence accepted")
        result = verify(file.read_bytes(),r["sha256"])
        check(int(bool(result["failed"]))==r["exit"],"Replay changed decision")
        matched += 1
        if r["category"]=="reduced":
            parent = by_name[r["original"]]
            case = json.loads((file.parent/(parent["name"]+".json")).read_bytes())["scenario"]
            reduced,_ = minimize(case,plan)
            check(reduced==json.loads(file.read_bytes())["scenario"],"Reduction changed")
            check(plan["search"]["target"] in result["failed"],"Target missing")
    print(json.dumps(dict(replayed=matched,withheld=withheld)))


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action",choices=("freeze","run","controls","verify"))
    parser.add_argument("--out",type=Path,default=DEFAULT)
    args = parser.parse_args()
    {"freeze":freeze,"run":execute,"controls":test_cli,"verify":recheck}[args.action](args.out)
