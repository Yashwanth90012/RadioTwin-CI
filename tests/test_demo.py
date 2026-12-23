"""Synthetic source and local replay checks, independent of archived runs."""
from hashlib import sha256
import json
from pathlib import Path
import unittest
from xml.etree import ElementTree

import numpy as np

from console_ui.evidence import audit, status
from synthetic import TRAIN_SEED, DEMO_SEED, CITY, xml

ROOT = Path("demo-output")


class Demo(unittest.TestCase):
    def test_original_geometry(self):
        text = xml(DEMO_SEED)
        self.assertEqual(sha256(text.encode()).hexdigest(),
                         "6c49bfde8dca29c2182123315bf983848a336a1720be2babfb93d4a43862192d")
        self.assertNotEqual(text,xml(TRAIN_SEED))
        tree = ElementTree.fromstring(text)
        self.assertGreater(len(tree.findall("shape")),60)
        self.assertTrue(all(s.get("type")=="cube" for s in tree.findall("shape")))
        self.assertFalse(tree.findall(".//include"))
        self.assertFalse(tree.findall(".//*[@name='filename']"))

    @unittest.skipUnless(ROOT.is_dir(),"generate with python demo.py")
    def test_demo_evidence(self):
        for name,seed in [("prism",DEMO_SEED),("train",TRAIN_SEED)]:
            self.assertEqual((ROOT/f"{name}.xml").read_text(),xml(seed))
            with np.load(ROOT/f"{name}.npz") as data:
                power = data["rss_watts"]
                self.assertEqual(power.shape,(3,50,50))
                self.assertTrue((power >= 0).all() and (power > 0).any())
                self.assertTrue(0 < data["overhead"].sum() < 2500)
        for name in ("dev","repeat","candidate"):
            folder = ROOT/name
            m = json.loads((folder/"manifest.json").read_text())
            self.assertEqual(m["split"],"synthetic")
            self.assertEqual(m["scenarios"]["prism"]["metadata"]["city"],CITY)
            self.assertEqual(set(m["dataset_sha256"]),{"prism.npz","train.npz","prism.xml","train.xml"})
            for file,checksum in m["dataset_sha256"].items():
                self.assertEqual(sha256((ROOT/file).read_bytes()).hexdigest(),checksum)
            checks = audit(ROOT/"dev",folder,json.loads((folder/"thresholds.json").read_text()))
            self.assertEqual(len(checks),30)
            self.assertEqual(status(folder)[0],"FAIL" if name=="candidate" else "PASS")
            self.assertEqual(m["gate_exit"],int(name=="candidate"))
