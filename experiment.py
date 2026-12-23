"""Public development CLI. Keep the archived experiment-1 engine byte-identical."""
import argparse
import json
import re
from importlib.metadata import distributions
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

from radiotwin.__main__ import DATA, TRAIN, digest, dump, run
from radiotwin.regression import check


def inputs(folder: Path, manifest: dict) -> dict:
    hashes = {key: value for key, value in manifest["sources"].items() if key.endswith(".npz")}
    rays = {}
    for name in TRAIN:
        path = DATA / f"{name}.npz"
        with np.load(path, allow_pickle=False) as archive:
            rays[name] = json.loads(str(archive["metadata"]))["seed"]
    for name, entry in manifest["scenarios"].items():
        parent = DATA if name == "val_01" else Path("generated")
        hashes[str(parent / f"{name}.npz")] = entry["sha256"]
        rays[name] = entry["metadata"]["seed"]
    return dict(dataset_sha256=hashes, seeds=dict(
        model=manifest["config"]["model"]["random_state"], ray_sampling=rays),
        metrics_sha256=digest(folder/"metrics.json"))


def identifier(name: str) -> Path:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", name) or name == "final":
        raise ValueError("Choose a development run ID, excluding final")
    return Path("runs") / name


def develop(name: str, config: Path, limits: Path, baseline: str | None) -> int:
    out = identifier(name)
    base = identifier(baseline) if baseline else out
    if out.exists() or out.is_symlink():
        raise FileExistsError(f"Choose a new run ID. Refusing to replace {out}")
    if baseline and not (base/"manifest.json").is_file():
        raise FileNotFoundError("Baseline manifest unavailable")
    # Snapshot exact input bytes before running. The engine creates its output
    # exclusively and writes only to that new directory.
    conf, thresholds = config.read_bytes(), limits.read_bytes()
    json.loads(conf)
    json.loads(thresholds)
    prior = digest(base/"metrics.json") if baseline else None
    with threadpool_limits(limits=1):
        run(False, out, config)
    path = out/"manifest.json"
    manifest = json.loads(path.read_text())
    if manifest["config"] != json.loads(conf):
        raise ValueError("Configuration changed during execution")
    (out/"configuration.json").write_bytes(conf)
    (out/"thresholds.json").write_bytes(thresholds)
    manifest.update(schema=2, run_id=name, baseline_id=base.name,
                    baseline_metrics_sha256=prior or digest(out/"metrics.json"),
                    configuration_sha256=digest(out/"configuration.json"),
                    thresholds_sha256=digest(out/"thresholds.json"),
                    packages={d.metadata["Name"]:d.version for d in distributions()},
                    driver_sha256=digest(Path(__file__)), backend="llvm_ad_mono_polarized",
                    **inputs(out, manifest))
    prior_manifest = json.loads((base/"manifest.json").read_text())
    if (prior_manifest["split"] != "dev" or
            inputs(base, prior_manifest)["dataset_sha256"] != manifest["dataset_sha256"]):
        raise ValueError("Baseline and current dataset hashes differ")
    if baseline and prior_manifest.get("metrics_sha256", prior) != prior:
        raise ValueError("Baseline metrics changed since generation")
    result = check(base/"metrics.json", out/"metrics.json", out/"thresholds.json", out/"checks")
    if digest(base/"metrics.json") != manifest["baseline_metrics_sha256"]:
        raise ValueError("Baseline changed during evaluation")
    manifest.update(checks_sha256=digest(out/"checks.json"), gate_exit=result)
    temporary = out/"manifest.tmp"
    dump(temporary, manifest)
    temporary.replace(path)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", help="New run ID under runs/")
    parser.add_argument("--baseline", help="Existing run ID. Without this, perform a self-check")
    parser.add_argument("--config", type=Path, default=Path("config.json"))
    parser.add_argument("--limits", type=Path, default=Path("limits.json"))
    args = parser.parse_args()
    raise SystemExit(develop(args.name, args.config, args.limits, args.baseline))
