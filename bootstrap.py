"""Generate missing training and diagnostic maps only. Never generate the holdout."""
from pathlib import Path
from radiotwin.simulation import Scenario, generate

for name, powers in zip(("train_01", "train_02", "train_03", "val_01"),
                        [(30,30,30), (26,34,30), (34,26,30), (28,32,32)]):
    dest = Path(f"data/scenarios/{name}.npz")
    if not dest.exists():
        generate(Scenario("munich", ((8.5,21,55), (-70,-60,55), (75,-65,55)),
                          powers, 3.5e9, 42), dest)
