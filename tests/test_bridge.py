from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

FULL = find_spec("pandas") is not None
if FULL:
    import numpy as np
    import pandas as pd
    from bridge import fit,illustrative,reasons,OUT
    from release_evidence import calibration,policy


@unittest.skipUnless(FULL,"Requires console dependencies")
class Bridge(unittest.TestCase):
    def test_domains(self):
        model = dict(calibration_counts={str(i):96 for i in range(10)},x=[0,1000],support={"0":5})
        self.assertFalse(reasons(model,"1",300))
        for s,v in [("unknown",10),("1",-1),("1",1001),("1",np.nan),("1",600)]:
            self.assertTrue(reasons(model,s,v))
        self.assertTrue(reasons(model,"1",10,minutes=1))
        self.assertTrue(reasons(model,"1",10,sectors=2))
        model["calibration_counts"]["2"]=95
        self.assertTrue(reasons(model,"1",10))

    def test_training(self):
        d = pd.DataFrame(dict(sectors=3,load_mb=[1,2,3],observed=[100,130,120],split="train"))
        np.testing.assert_allclose(fit(d).predict([1,2,3]),[100,125,125])
        for split in ("cal","future","new_sites","unused"):
            with self.assertRaises(ValueError):
                fit(d.assign(split=split))

    def test_units(self):
        self.assertEqual(illustrative(0),78.75)
        self.assertEqual(illustrative(6075),110.25)

    def test_tamper(self):
        with TemporaryDirectory() as t:
            folder = Path(t)
            for file,reader in [("report.json",calibration),("index.json",policy)]:
                (folder/file).write_text("{}")
                with self.assertRaises(ValueError):
                    reader(folder)

    @unittest.skipUnless(Path("rc-output/aggregate").exists(),"Local aggregate study")
    def test_scores(self):
        d = calibration()
        q = pd.read_csv(OUT/"scores.csv")
        self.assertTrue(q.loc[q.split=="new_sites","withheld_reason"].notna().all())
        self.assertTrue(all(x["status"]=="INSUFFICIENT EVIDENCE" for x in d["hypothetical"]))
        for v in d["intervals"]:
            a = q[q.split==v["split"]]
            hits = (a.observed-a.estimate_wh).abs()<=v["width_wh"]/2+1e-10
            self.assertAlmostEqual(hits.mean(),v["coverage"])
