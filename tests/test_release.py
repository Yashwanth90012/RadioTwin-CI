import json
import tempfile
import unittest
from pathlib import Path

from experiment import identifier
from radiotwin.regression import check


class Release(unittest.TestCase):
    def test_identifiers(self):
        self.assertEqual(identifier("dev"),Path("runs/dev"))
        for value in ("final","../dev","/tmp","", "run/sub"):
            with self.assertRaises(ValueError):
                identifier(value)

    def test_gate_exit(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            row = dict(scenario="smoke",policy="sticky",pattern="rows",load=1,steps=10,p05_db=1)
            paths = [root/f"{name}.json" for name in ("baseline","candidate","limits")]
            for p,obj in zip(paths,([row],[dict(row,p05_db=.8)],{"p05_db":.1})):
                p.write_text(json.dumps(obj))
            self.assertEqual(check(*paths,root/"checks"),1)
            self.assertEqual(check(paths[0],paths[0],paths[2],root/"self"),0)

    def test_future_manifests(self):
        from radiotwin.__main__ import digest
        found = False
        for path in Path("runs").glob("*/manifest.json"):
            m = json.loads(path.read_text())
            if m["schema"]!=2:
                continue
            found = True
            for key,filename in (("configuration","configuration.json"),("thresholds","thresholds.json"),
                                 ("metrics","metrics.json"),("checks","checks.json")):
                self.assertEqual(m[key+"_sha256"],digest(path.parent/filename))
            self.assertEqual(m["baseline_metrics_sha256"],digest(identifier(m["baseline_id"])/"metrics.json"))
            self.assertEqual(len(m["dataset_sha256"]),10)
            for filename,expected in m["dataset_sha256"].items():
                self.assertEqual(digest(Path(filename)),expected)
            self.assertEqual(len(m["seeds"]["ray_sampling"]),10)
            self.assertEqual(m["seeds"]["model"],m["config"]["model"]["random_state"])
            self.assertIn("numpy",m["packages"])
        if not found:
            self.skipTest("requires a schema-2 development run")
