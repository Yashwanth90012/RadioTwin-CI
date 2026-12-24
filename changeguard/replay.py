"""Portable evidence. Read JSON only, never execute bundle contents."""
from dataclasses import asdict
import json
from collections import Counter
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from .network import Event, Network
from .study import canonical, compare, sha
from .streets import routes


def bundle(path: Path, scenario: dict, original: list[Event], reduced: list[Event],
           policy: str, manifest: dict, provenance: dict) -> None:
    plan = manifest["plan"]
    parts = {"scenario":scenario, "experiment":manifest,
             "policies":dict(baseline="always",candidate=policy),
             "provenance":provenance,
             "events":[asdict(e) for e in reduced], "original_events":[asdict(e) for e in original],
             "original":compare(scenario,original,plan,policy),
             "result":compare(scenario,reduced,plan,policy)}
    files = {k+".json":canonical(v) for k,v in parts.items()}
    files["hashes.json"] = canonical({k:sha(v) for k,v in files.items()})
    with ZipFile(path,"x",ZIP_DEFLATED) as z:
        for k,v in files.items():
            z.writestr(k,v)


def read_bundle(path: Path) -> dict:
    names = {k+".json" for k in ("scenario","experiment","policies","provenance",
                                 "events","original_events","original","result")}
    with ZipFile(path) as z:
        if (set(z.namelist())!=names|{"hashes.json"} or len(z.namelist())!=len(names)+1 or
                sum(i.file_size for i in z.infolist())>32*1024*1024):
            raise ValueError("Invalid bundle layout")
        files = {k:z.read(k) for k in names}
        if {k:sha(v) for k,v in files.items()}!=json.loads(z.read("hashes.json")):
            raise ValueError("Bundle digest mismatch")
    return {k[:-5]:json.loads(v) for k,v in files.items()}


def replay(path: Path) -> dict:
    obj = read_bundle(path)
    s,meta = obj["scenario"],obj["experiment"]
    plan = meta["plan"]
    net = Network(**plan["network"])
    if (obj["policies"]["baseline"]!="always" or meta["schema"]!=1 or
            obj["policies"]["candidate"] not in ("fixed","guarded")):
        raise ValueError("Unsupported replay")
    if Counter(map(canonical,obj["events"])) - Counter(map(canonical,obj["original_events"])):
        raise ValueError("Reduction added or modified events")
    if s["xy_m"]!=routes(net.users,net.seconds,s["mobility_seed"],s["geometry"]).tolist():
        raise ValueError("Route mismatch")
    mode = obj["policies"]["candidate"]
    for k,v in (("events","result"),("original_events","original")):
        events = [Event(**e) for e in obj[k]]
        if canonical(compare(s,events,plan,mode))!=canonical(obj[v]):
            raise ValueError(f"Replay mismatch in {v}")
    target = obj["provenance"]["target"]
    if target not in obj["result"]["failed"] or target not in obj["original"]["failed"]:
        raise ValueError("Violation not reproduced")
    reduced = [Event(**e) for e in obj["events"]]
    for i in range(len(reduced)):
        if target in compare(s,reduced[:i]+reduced[i+1:],plan,mode)["failed"]:
            raise ValueError("Redundant event")
    return dict(status="OFFLINE_REPLAY_MATCH",target=target,events=len(reduced),
                failed=obj["result"]["failed"],bundle_sha256=sha(path.read_bytes()))
