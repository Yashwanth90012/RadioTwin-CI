import importlib.util
import unittest


@unittest.skipUnless(importlib.util.find_spec("pandas"),"requires console dependencies")
class OfflineGate(unittest.TestCase):
    def test_incomplete_never_passes(self):
        import pandas as pd
        from changeguard.gate import verdict
        plan = dict(geometry_seeds=[3],traffic_seeds=[4],max_loss={"served_pct":2})
        rows = pd.DataFrame([dict(geometry=3,traffic_seed=4,policy=p,shock=s,served_pct=90.,
                                  failed=None) for p in ("always","fixed","guarded") for s in (True,False)])
        self.assertEqual(verdict(rows,plan,"guarded"),(0,2))
        with self.assertRaises(ValueError):
            verdict(rows.iloc[:-1],plan,"guarded")
        rows.loc[4,"served_pct"]=75
        with self.assertRaises(ValueError):
            verdict(rows,plan,"guarded")
        rows.loc[4,"failed"]="served_pct"
        self.assertEqual(verdict(rows,plan,"guarded"),(1,2))
