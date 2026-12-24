"""Small arithmetic contract tests only. Real archive integration requires a local study."""
from importlib.util import find_spec
import json
import unittest

from measured.source import PINS,ROOT,sha,verify

FULL = all(find_spec(k) for k in ("pandas","pyarrow","sklearn"))
if FULL:
    import numpy as np
    import pandas as pd
    from measured.traces import BB,KEY,LOAD,RADIO,RU,aggregate,examples
    from measured.study import FEATURES,metrics


@unittest.skipUnless(FULL,"requires full CPU dependencies")
class Measured(unittest.TestCase):
    def test_meters(self):
        a = pd.DataFrame([["A",0,1,10,40,1,2],["A",0,2,20,40,3,4]],columns=KEY+[RU,BB]+LOAD[:2])
        b = a.rename(columns=dict(zip(LOAD[:2],LOAD[2:])))
        result,_ = aggregate(a,b)
        self.assertEqual(result.observed.tolist(),[70])
        self.assertEqual(result.load_mb.tolist(),[20])
        with self.assertRaises(ValueError):
            aggregate(a,b.assign(**{RU:20}))
        with self.assertRaises(ValueError):
            aggregate(a,b.iloc[:1])
        b.loc[1,LOAD[-1]] = np.nan
        self.assertTrue(aggregate(a,b)[0].empty)

    def test_order(self):
        d = pd.DataFrame({"group":"A","ue":"1","time":pd.to_datetime([0,1,2,3,10],unit="s",utc=True),
                          RADIO[0]:[30,40,50,60,70],RADIO[1]:1,RADIO[2]:2})
        result = examples(d)
        self.assertEqual(result.observed.tolist(),[50,60])
        self.assertEqual(result.previous.tolist(),[30,40])
        d.loc[2,RADIO[0]] = 80
        np.testing.assert_array_equal(result[FEATURES["mobility"]].iloc[0],examples(d)[FEATURES["mobility"]].iloc[0])
        d.loc[2,"group"] = "B"
        d.loc[3,"group"] = "B"
        self.assertTrue(examples(d).empty)

    def test_accounting(self):
        d = pd.DataFrame(dict(group=["a","b"],observed=[1,2],predicted=[3,1],radius=[1,1]))
        m = metrics(d)
        self.assertEqual((m["mae"],m["bias"],m["coverage"]),(1.5,.5,.5))
        self.assertAlmostEqual(m["rmse"],np.sqrt(2.5))

    @unittest.skipUnless((ROOT/"study"/"manifest.json").exists(),"local measured archives required")
    def test_evidence(self):
        out = ROOT/"study"
        m = json.loads((out/"manifest.json").read_bytes())
        self.assertEqual(m["sources"],PINS)
        self.assertEqual(verify(ROOT),m["raw_sha256"])
        for k,v in m["outputs"].items():
            self.assertEqual(sha((out/k).read_bytes()),v)
        for k,v in m["code"].items():
            self.assertEqual(sha((ROOT.parent/"measured"/k).read_bytes()),v)
        energy = pd.read_parquet(out/"energy.parquet")
        self.assertTrue(energy.time.ge("2023-10-20").all())
        self.assertEqual(set(energy[energy.split=="new_sites"].group),set(m["profile"]["held_sites"]))
        self.assertFalse(set(energy[energy.split=="future"].group)&set(m["profile"]["held_sites"]))
        mob = pd.read_parquet(out/"mobility.parquet")
        self.assertEqual(set(mob.group),{"4","5","6"})
        self.assertTrue((mob.target_time>mob.time).all())
        p = mob[mob.model=="persistence"]
        self.assertTrue((p.predicted==p[RADIO[0]]).all())
        for _,r in pd.read_csv(out/"metrics.csv").iterrows():
            df = energy if r.task=="energy" else mob
            f = df[(df.split==r.split)&(df.model==r.model)]
            e = f.predicted.to_numpy()-f.observed.to_numpy()
            np.testing.assert_allclose([len(e),np.abs(e).mean(),np.sqrt(np.mean(e**2)),e.mean()],
                                       [r.n,r.mae,r.rmse,r.bias])
