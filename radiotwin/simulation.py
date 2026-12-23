"""CPU reference generator. Existing files are never overwritten."""
import json
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np


@dataclass(frozen=True)
class Scenario:
    city: str
    positions: tuple[tuple[float, float, float], ...]
    powers_dbm: tuple[float, ...]
    frequency_hz: float
    seed: int
    samples: int = 1_000_000


def generate(spec: Scenario, path: Path) -> None:
    if spec.city not in {"munich", "florence"}:
        raise ValueError("Development geometry outside allowlist")
    import mitsuba as mi
    mi.set_variant("llvm_ad_mono_polarized")
    import sionna.rt as rt
    scene = rt.load_scene(getattr(rt.scene, spec.city))
    scene.frequency = spec.frequency_hz
    scene.bandwidth = 20e6
    scene.tx_array = scene.rx_array = rt.PlanarArray(
        num_rows=1, num_cols=1, pattern="iso", polarization="V")
    for i, (pos, power) in enumerate(zip(spec.positions, spec.powers_dbm, strict=True)):
        scene.add(rt.Transmitter(name=f"tower_{i}", position=list(pos), power_dbm=power))
    rm = rt.RadioMapSolver()(scene=scene, max_depth=3, samples_per_tx=spec.samples,
                             cell_size=[4, 4], center=[0, 0, 1.5], size=[200, 200],
                             orientation=[0, 0, 0], seed=spec.seed)
    centers = rm.cell_centers.numpy()
    # Upward first hit: overhead geometry, including roofs and bridges.
    xyz = centers.reshape(-1, 3).T.copy()
    ray = mi.Ray3f(mi.Point3f(xyz), mi.Vector3f(0, 0, 1))
    covered = scene.mi_scene.ray_test(ray).numpy().reshape(centers.shape[:2])
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as out:
        np.savez_compressed(out, rss_watts=rm.rss.numpy(), cell_centers=centers,
                            overhead=covered, metadata=json.dumps(asdict(spec)))
    print(json.dumps(dict(event="generated", path=str(path), overhead=int(covered.sum()))), flush=True)


def layouts() -> dict[str, Scenario]:
    configs = [
        ("munich", ((-85, 50, 60), (20, -80, 55), (65, 65, 60)), (32, 29, 31), 3.5e9),
        ("munich", ((55, 5, 55), (-45, -80, 60), (-60, 70, 55)), (30, 33, 29), 3.7e9),
        ("florence", ((-60, -60, 60), (70, -30, 60), (0, 80, 60)), (30, 30, 32), 3.5e9),
    ]
    return {f"layout{i}_{seed}": Scenario(*config, seed)
            for i, config in enumerate(configs) for seed in (17, 83)}


if __name__ == "__main__":
    for name, spec in layouts().items():
        dest = Path("generated") / f"{name}.npz"
        if not dest.exists():
            generate(spec, dest)
