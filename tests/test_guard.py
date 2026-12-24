import json
from pathlib import Path
import unittest
import numpy as np
from changeguard.network import Network, Event, arrivals, run, traffic, MODES
from changeguard.streets import routes,validate
from changeguard.study import differences

PLAN = json.loads(Path("guard.json").read_text())
NET = Network(**PLAN["network"])


class Guard(unittest.TestCase):
    def test_routes(self):
        p = routes(10,48,44,2101)
        np.testing.assert_array_equal(p,routes(10,48,44,2101))
        with self.assertRaises(ValueError):
            validate(np.array([[[2,2],[6,2]],[[6,2],[2,2]]]),2101)
        with self.assertRaises(ValueError):
            validate(np.array([[[6,6]],[[6,10]]]),2101)

    def test_capacity(self):
        d = arrivals(traffic(1,NET,True),NET)
        for mode in MODES:
            r = run(np.full((*d.shape,3),1e-9),d,NET,mode)
            for row in r["timeline"]:
                for c in range(3):
                    total = sum(x for x,k in zip(row["served"],row["cell"]) if k==c)
                    self.assertLessEqual(total,NET.capacity_mbps+1e-9)
                    if row["state"][c]!=0:
                        self.assertEqual(total,0)
            m = r["metrics"]
            self.assertAlmostEqual(m["served_mbit"]+m["rejected_mbit"],m["offered_mbit"])

    def test_wake_and_causality(self):
        power = np.zeros((48,10,3))
        power[:,:,1] = 1e-9
        d = arrivals([Event(1,10,10,4)],NET)
        for mode in ("fixed","guarded"):
            r = run(power,d,NET,mode)
            self.assertEqual([x["state"][1] for x in r["timeline"][9:14]],[-1,3,2,1,0])
            self.assertEqual(r["metrics"]["missing_ue_s"],3)
            self.assertEqual(r["metrics"]["low_ue_s"],0)
            self.assertEqual(r["metrics"]["interruption_ue_s"],3)
            quiet = run(power,d*0,NET,mode)
            self.assertEqual(quiet["timeline"][:10],r["timeline"][:10])

    def test_loss_direction(self):
        _,failed = differences(dict(served_pct=99,low_ue_s=1),dict(served_pct=96,low_ue_s=7),
                               dict(served_pct=2,low_ue_s=6))
        self.assertEqual(failed,["served_pct"])
