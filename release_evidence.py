"""Read-only verification against externally reviewable study digests."""
import json
from pathlib import Path

from bridge import OUT, PLAN, inputs, measured_identity
from changeguard.audit import inventory
from changeguard.incident import verify
from measured.source import require, sha

REPORT_SHA = "ddc64d9a8dc06aac49f44426b8f8d9b5702a4f7d34401bfb739bda186e241ec7"


def calibration(root=OUT):
    raw = (root/"report.json").read_bytes()
    require(sha(raw)==REPORT_SHA,"Calibration report differs from reviewed reference")
    data = json.loads(raw)
    require(data["inputs"]==inputs(),"Calibration inputs or implementation changed")
    measured_identity()
    require(sha((root/"scores.csv").read_bytes())==data["scores_sha256"],"Scored observations changed")
    return data


def policy(root=Path("audit-output")):
    require(sha((root/"index.json").read_bytes())==PLAN["audit_index_sha256"],"Policy index changed")
    row = next(x for x in inventory(root) if x["name"]==PLAN["incident"])
    raw = (root/"incidents"/(row["name"]+".json")).read_bytes()
    result = verify(raw,row["sha256"])
    require(result["failed"] and result["recommendation"]=="REJECT","Unexpected replay decision")
    return json.loads(raw),raw,result


if __name__=="__main__":
    print("Exploratory calibration verified",calibration()["counts"])
    print(policy()[2])
