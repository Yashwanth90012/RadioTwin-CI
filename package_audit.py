"""Export a reviewed CG-audit-01 run. Trust the index pin from outside the bundle."""
import argparse
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from changeguard.audit import DEFAULT, inventory
from changeguard.incident import check, verify


def package(root: Path, expected: str):
    rows = inventory(root)
    check(sha256((root/"index.json").read_bytes()).hexdigest()==expected,"Untrusted index")
    files = ["preregistration.json","index.json","inventory.json","exit-codes.csv",
             "panels.csv","trials.csv","summary.json"]
    for r in rows:
        path = root/"incidents"/(r["name"]+".json")
        if r.get("label")=="missing":
            check(not path.exists(),"Expected absent control")
            continue
        raw = path.read_bytes()
        if r.get("label")=="changed_bytes":
            check(raw.endswith(b" ") and sha256(raw[:-1]).hexdigest()==r["sha256"],"Invalid fault fixture")
        else:
            check(sha256(raw).hexdigest()==r["sha256"],"Incident digest mismatch")
        files.append(str(path.relative_to(root)))
    targets = {"evidence.zip":files,"incident.zip":[
        "incidents/guided-00-06.json","incidents/guided-00-06-reduced.json"]}
    for name,paths in targets.items():
        out = root/name
        with ZipFile(out,"x",compression=ZIP_DEFLATED) as z:
            for key in paths:
                z.write(root/key,key)
            z.write("audit-plan.json")
            z.write("docs/AUDIT_PROTOCOL.md")
        with ZipFile(out) as z:
            check(z.testzip() is None,"Archive integrity")
            if name=="incident.zip":
                for path in paths:
                    record = next(r for r in rows if r["name"]==Path(path).stem)
                    check("served_pct" in verify(z.read(path),record["sha256"])["failed"],"Lost violation")
        print(sha256(out.read_bytes()).hexdigest(),name)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,default=DEFAULT)
    parser.add_argument("--index-sha256",required=True)
    args = parser.parse_args()
    package(args.out,args.index_sha256)
