"""Optional integration checks on saved outputs only."""
import hashlib
import json
import unittest
from pathlib import Path

import numpy as np

from radiotwin.policy import metrics


@unittest.skipUnless(Path("runs/dev/manifest.json").exists(), "requires local experiment")
class Artifacts(unittest.TestCase):
    def test_overlap(self):
        rows = json.loads(Path("runs/dev/metrics.json").read_text())
        self.assertEqual({r["load"]:r["overlap"] for r in rows if r["scenario"] == "val_01"},
                         {1:0, .5:484, .25:788})

    def test_replay(self):
        for folder in Path("runs").glob("*/manifest.json"):
            rows = json.loads((folder.parent/"metrics.json").read_text())
            for r in rows:
                path = folder.parent/"{scenario}_{load}_{pattern}.npz".format(**r)
                with np.load(path) as trace:
                    actual = metrics(trace[r["policy"]], trace["sinr"])
                    for key, value in actual.items():
                        self.assertEqual(r[key], value)
                    if r["load"] == 1:
                        np.testing.assert_equal(trace["sticky"], trace["predictive"])

    @unittest.skipUnless(Path("runs/final/manifest.json").exists(), "requires saved final results")
    def test_freeze(self):
        lock = Path("runs/freeze.json")
        manifest = json.loads(Path("runs/final/manifest.json").read_text())
        self.assertEqual(manifest["freeze_sha256"], hashlib.sha256(lock.read_bytes()).hexdigest())
        frozen = json.loads(lock.read_text())
        self.assertEqual(frozen["config"], manifest["config"])
        for key, expected in (frozen["sources"] | frozen["hashes"]).items():
            self.assertEqual(hashlib.sha256(Path(key).read_bytes()).hexdigest(), expected)
