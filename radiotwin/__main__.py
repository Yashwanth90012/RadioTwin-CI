import argparse
import hashlib
import json
import platform
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

import joblib
from threadpoolctl import threadpool_limits

from .benchmark import evaluate, save
from .ml import train
from .radio import TRAIN, read
from .regression import check
from .simulation import layouts

DEV = Path("runs/dev")
LOCK = Path("runs/freeze.json")
FINAL = Path("runs/final")
DATA = Path("data/scenarios")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(path: Path, obj: dict) -> None:
    path.write_text(json.dumps(obj, indent=2, sort_keys=True, allow_nan=False))


def environment() -> dict:
    return dict(python=platform.python_version(), **{k: version(k) for k in
                ("numpy", "scikit-learn", "joblib", "scipy", "sionna-rt", "mitsuba", "drjit")})


def sources() -> dict:
    files = [*Path("radiotwin").glob("*.py"), *(DATA/f"{n}.npz" for n in TRAIN)]
    return {str(f): digest(f) for f in sorted(files)}


def freeze() -> None:
    manifest = json.loads((DEV/"manifest.json").read_text())
    if manifest["sources"] != sources() or manifest["environment"] != environment():
        raise ValueError("Development sources or runtime changed")
    files = [DEV/f for f in ("manifest.json", "model.joblib", "metrics.json", "scores.json")]
    if manifest["model_sha256"] != digest(files[1]):
        raise ValueError("Model changed")
    with LOCK.open("x") as f:
        json.dump(dict(schema=1, hashes={str(p): digest(p) for p in files},
                       config=manifest["config"], sources=sources(), environment=environment(),
                       frozen=datetime.now(timezone.utc).isoformat()), f, indent=2)


def run(final: bool, out: Path, config_path: Path) -> None:
    if final:
        lock = json.loads(LOCK.read_text())
        if (lock["sources"] != sources() or lock["environment"] != environment() or
                any(digest(Path(k)) != v for k, v in lock["hashes"].items())):
            raise ValueError("Frozen inputs changed")
        config = lock["config"]
        model_path = DEV/"model.joblib"
        model = joblib.load(model_path)
        paths = [DATA/"test_01.npz"]
        out = FINAL
    else:
        config = json.loads(config_path.read_text())
        paths = [DATA/"val_01.npz", *(Path(f"generated/{k}.npz") for k in layouts())]
        model_path = out/"model.joblib"
    out.mkdir(parents=True, exist_ok=False)
    if not final:
        model = train(config)
        joblib.dump(model, model_path)
    manifest = dict(schema=1, config=config, environment=environment(), sources=sources(),
                    model_sha256=digest(model_path), scenarios={}, split="test" if final else "dev",
                    freeze_sha256=digest(LOCK) if final else None,
                    started=datetime.now(timezone.utc).isoformat())
    rows, scores = [], []
    for path in paths:
        p, meta = read(path, manifest["split"])
        manifest["scenarios"][path.stem] = dict(metadata=meta, sha256=digest(path))
        metrics, calibration = evaluate(path.stem, p, model, config, out)
        rows.extend(metrics)
        scores.extend(calibration)
        print(json.dumps(dict(event="evaluated", scenario=path.stem, rows=len(metrics))), flush=True)
    save(out/"metrics", rows)
    save(out/"scores", scores)
    dump(out/"manifest.json", manifest)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["dev", "freeze", "final", "check"])
    parser.add_argument("--out", type=Path, default=DEV)
    parser.add_argument("--config", type=Path, default=Path("config.json"))
    parser.add_argument("--baseline", type=Path, default=DEV/"metrics.json")
    parser.add_argument("--candidate", type=Path, default=Path("runs/candidate/metrics.json"))
    parser.add_argument("--limits", type=Path, default=Path("limits.json"))
    args = parser.parse_args()
    with threadpool_limits(limits=1):
        if args.action == "check":
            raise SystemExit(check(args.baseline, args.candidate, args.limits, args.out/"checks"))
        elif args.action == "freeze":
            freeze()
        else:
            run(args.action == "final", args.out, args.config)


if __name__ == "__main__":
    main()
