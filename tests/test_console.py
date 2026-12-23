"""Check dashboard evidence against saved outputs independently of the runner."""
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from sklearn.metrics import average_precision_score

from console_ui.evidence import audit, index, read, status


class Console(unittest.TestCase):
    def test_unknown_is_not_pass(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            self.assertEqual(status(root), ("No gate",0,0))
            for value in ([],[dict(scenario="x",load=1,policy="a",pattern="rows",passed="False")]):
                (root/"checks.json").write_text(json.dumps(value))
                with self.assertRaises(ValueError):
                    status(root)

    @unittest.skipUnless(Path("runs/dev/manifest.json").exists(),"local runs only")
    def test_saved_panels(self):
        for manifest in Path("runs").glob("*/manifest.json"):
            folder = manifest.parent
            with (folder/"metrics.csv").open() as file:
                csv_rows = list(csv.DictReader(file))
            rows = read(folder/"metrics.json")
            self.assertEqual(len(rows),len(csv_rows))
            for row,stored in zip(rows,csv_rows,strict=True):
                for k,v in row.items():
                    self.assertEqual(stored[k],str(v) if v is not None else "")
            panels = index(rows)
            for score in read(folder/"scores.json"):
                name,load,axis = (score[k] for k in ("scenario","load","pattern"))
                with np.load(folder/f"{name}_{load}_{axis}.npz") as trace:
                    s = trace["sinr"]
                    mask = np.isfinite(s[:,3:-1])
                    y = ~(s[:,4:][mask]>=0)
                    pred = trace["risk"][:,3:-1][mask] if score["estimator"]=="model" else (
                        s[:,3:-1][mask]<0).astype(float)
                    self.assertEqual(score["n"],len(y))
                    self.assertAlmostEqual(score["brier"],np.square(y-pred).mean())
                    self.assertAlmostEqual(score["ap"],average_precision_score(y,pred))
                    count,err = 0,0
                    for bucket in score["reliability"]:
                        hit = np.clip(np.floor(pred*10),0,9)==bucket["bin"]
                        count += hit.sum()
                        self.assertEqual(hit.sum(),bucket["n"])
                        self.assertAlmostEqual(y[hit].mean(),bucket["observed"])
                        self.assertAlmostEqual(pred[hit].mean(),bucket["forecast"])
                        err += abs((y[hit]-pred[hit]).sum())
                    self.assertEqual(len(y),count)
                    self.assertAlmostEqual(err/count,score["ece"])
                    if score["estimator"]!="model":
                        continue
                    overlap = np.count_nonzero((trace["grid"]>=0).sum(axis=0)>1)
                    for policy in ("strongest","reactive","sticky","predictive","hysteresis"):
                        r = panels[name,load,axis,policy]
                        self.assertEqual(r["overlap"],overlap)
                        c = trace[policy]
                        i,j = np.where(c>=0)
                        q = s[i,j,c[i,j]]
                        self.assertEqual(r["steps"],c.size)
                        self.assertEqual(r["missing"],c.size-len(q))
                        self.assertEqual(r["low"],np.count_nonzero(q<0))
                        self.assertAlmostEqual(r["p05_db"],np.quantile(q,.05))
                        previous,current = c[:,:-1],c[:,1:]
                        attached = (previous>=0)&(current>=0)
                        self.assertEqual(r["handovers"],np.count_nonzero((previous!=current)&attached))
                        self.assertEqual(r["reacquisitions"],np.count_nonzero((previous<0)&(current>=0)))
                        x,z,w = c[:,:-2],c[:,1:-1],c[:,2:]
                        self.assertEqual(r["pingpong"],np.count_nonzero((x==w)&(x!=z)&(x>=0)&(z>=0)))

    @unittest.skipUnless(Path("runs/candidate/checks.json").exists(),"local gates only")
    def test_comparisons(self):
        for run in ("dev","candidate","repeat"):
            folder = Path("runs")/run
            details = audit(Path("runs/dev"),folder,read(Path("limits.json")))
            with (folder/"checks.csv").open() as file:
                csv_rows = list(csv.DictReader(file))
            for row,saved in zip(csv_rows,read(folder/"checks.json"),strict=True):
                self.assertEqual(row,{k:str(v) for k,v in saved.items()})
            self.assertEqual(len(details),len(csv_rows))
            self.assertEqual(status(folder)[1],sum(r["passed"]=="False" for r in csv_rows))
