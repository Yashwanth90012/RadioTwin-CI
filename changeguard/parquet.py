"""Fail-closed local projection of AODT v1.6 Parquet, independent of simulation."""
from pathlib import Path
import hashlib
import json
import math
import re

import pyarrow as pa
import pyarrow.parquet as pq

U,F,L = pa.uint32(),pa.float32(),pa.list_
SCHEMAS = {
    "rus":pa.schema(dict(ID=U,radiated_power=F,subcarrier_spacing=F,position=L(F))),
    "ues":pa.schema(dict(ID=U,radiated_power=F,batch_indices=L(U),
                         route_positions=L(L(L(F,3))),route_times=L(L(F)))),
    "time_info":pa.schema(dict(time_idx=U,batch_idx=U,slot_idx=U,symbol_idx=U)),
    "cfrs":pa.schema(dict(time_idx=U,ru_id=U,ue_id=U,ru_ant_el=L(U,3),ue_ant_el=L(U,3),
                         cfr_re=L(F),cfr_im=L(F))),
    "cirs":pa.schema(dict(time_idx=U,ru_id=U,ue_id=U,ru_ant_el=L(U,3),ue_ant_el=L(U,3),
                         cir_re=L(F),cir_im=L(F),cir_delay=L(F)))
}
UNITS = {"power":"W","spacing":"Hz","route_time":"s","position":"stage",
         "height_reference":"absolute_ellipsoid","channel":"complex_coefficients","cir_delay":"s"}


def require(value: bool, why: str) -> None:
    if not value:
        raise ValueError(why)


def read_results(folder: Path, expected_yaml_sha256: str) -> dict:
    """One local file per table. No network, credential handling or verification promotion."""
    meta = json.loads((folder/"provenance.json").read_bytes())
    require(meta["sdk_version"]=="1.6.0" and meta["source"] in ("SYNTHETIC_FIXTURE","WORKER_UNVERIFIED")
            and bool(meta["scene_id"]) and bool(meta["run_id"]), "Missing provenance")
    require(bool(re.fullmatch("[a-f0-9]{64}",expected_yaml_sha256))
            and meta["yaml_sha256"]==expected_yaml_sha256,"Configuration mismatch")
    require(meta["units"]==UNITS,"Wrong units or reference frame")
    scale = meta["meters_per_unit"]
    require(math.isfinite(scale) and scale>0,"Bad map scale")
    bounds = meta["bounds_m"]
    require(len(bounds)==3 and all(math.isfinite(a) and math.isfinite(b) and a<b for a,b in bounds),
            "Invalid stage bounds")
    def point(xyz):
        require(len(xyz)==3 and all(math.isfinite(x) and lo<=x*scale<=hi
                for x,(lo,hi) in zip(xyz,bounds)),"Coordinate out of stage bounds")
        return [v*scale for v in xyz]
    data = {}
    for name,schema in SCHEMAS.items():
        path = folder/(name+".parquet")
        require(not path.is_symlink() and path.stat().st_size<128*1024**2,"Invalid local shard")
        payload = path.read_bytes()
        require(hashlib.sha256(payload).hexdigest()==meta["sha256"][name],"Parquet hash mismatch")
        file = pq.ParquetFile(pa.BufferReader(payload))
        require(0<file.metadata.num_rows<=1000000,"Empty or oversized table")
        for f in schema:
            require(file.schema_arrow.get_field_index(f.name)>=0 and
                    file.schema_arrow.field(f.name).type==f.type,f"Wrong {name}.{f.name} type")
        data[name] = file.read(columns=schema.names).to_pylist()
    times = {}
    for row in data["time_info"]:
        i = row["time_idx"]
        require(None not in row.values() and i not in times,"Missing or duplicate time")
        times[i] = (row["batch_idx"],row["slot_idx"],row["symbol_idx"])
    clock = [times[i] for i in sorted(times)]
    require(clock==sorted(set(clock)),"Ambiguous time order")
    ids = {}
    for name in ("rus","ues"):
        ids[name] = {r["ID"] for r in data[name]}
        require(None not in ids[name] and len(ids[name])==len(data[name]),"Duplicate or null ID")
        for row in data[name]:
            require(math.isfinite(row["radiated_power"]) and row["radiated_power"]>=0,"Invalid watts")
    positions = {}
    for row in data["rus"]:
        require(math.isfinite(row["subcarrier_spacing"]) and row["subcarrier_spacing"]>0,"Invalid Hz")
        positions[row["ID"]] = point(row["position"])
    routes = {}
    for row in data["ues"]:
        batches = row["batch_indices"]
        require(batches and len(set(batches))==len(batches),"Missing or duplicate UE batch")
        for batch,pts,ts in zip(batches,row["route_positions"],row["route_times"],strict=True):
            require(batch in {t[0] for t in clock} and len(pts)==len(ts)>0 and
                    all(math.isfinite(t) and t>=0 for t in ts) and ts==sorted(set(ts)),"Invalid route time")
            routes.setdefault(row["ID"],{})[batch] = list(zip(ts,map(point,pts)))
    for channel in ("cfr","cir"):
        seen = set()
        for r in data[channel+"s"]:
            require(r["time_idx"] in times and r["ru_id"] in positions and r["ue_id"] in routes and
                    times[r["time_idx"]][0] in routes[r["ue_id"]],"Orphan channel record")
            key = (r["time_idx"],r["ru_id"],r["ue_id"],*r["ru_ant_el"],*r["ue_ant_el"])
            require(key not in seen and None not in key,"Duplicate or invalid antenna key")
            seen.add(key)
            real,imag = r[channel+"_re"],r[channel+"_im"]
            require(len(real)==len(imag)>0 and all(math.isfinite(x) for x in real+imag),
                    "Invalid complex samples")
            if channel=="cir":
                require(len(r["cir_delay"])==len(real) and
                        all(math.isfinite(x) and x>=0 for x in r["cir_delay"]),"Invalid CIR delays")
    return dict(source=meta["source"],simulation_verified=False,run_id=meta["run_id"],
                ru_positions_m=positions,ue_routes_m=routes,time_info=times,cfrs=data["cfrs"],cirs=data["cirs"])


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("folder",type=Path)
    parser.add_argument("--yaml-sha256",required=True)
    args = parser.parse_args()
    result = read_results(args.folder,args.yaml_sha256)
    print(json.dumps({k:len(v) if isinstance(v,(list,dict)) else v for k,v in result.items()}))
