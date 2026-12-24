import json
import unittest
from copy import deepcopy

from changeguard.challenge import controls
from changeguard.incident import PLAN, assess, compute, digest, document, verify
from changeguard.study import canonical


class Audit(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads(PLAN.read_bytes())
        self.limits = self.plan["max_loss"]
        self.cases = {name:spec for name,_,spec in controls(self.plan)}

    def doc(self,label):
        spec = self.cases[label]
        return document(spec,self.limits,compute(spec,self.limits))

    def test_controls(self):
        for label in ("safe_sleep","identity","starvation","wake_loss"):
            doc = self.doc(label)
            raw = canonical(doc)
            bad = verify(raw,digest(raw))["failed"]
            self.assertEqual(bool(bad),label in ("starvation","wake_loss"))
            if label=="safe_sleep":
                self.assertLess(doc["result"]["delta"]["energy_wh"],0)
                self.assertEqual(doc["result"]["delta"]["served_pct"],0)
            if label=="starvation":
                self.assertEqual(doc["result"]["delta"]["missing_ue_s"],16)
                self.assertEqual(doc["result"]["delta"]["low_ue_s"],0)

    def test_integrity(self):
        doc = self.doc("identity")
        raw = canonical(doc)
        for pin in (None,"",digest(raw+b" ")):
            with self.assertRaises(ValueError):
                verify(raw,pin)
        for key,value in (("limits",{}),("units",{}),("plan_sha256","wrong")):
            changed = canonical({**doc,key:value})
            with self.assertRaises(ValueError):
                verify(changed,digest(changed))

    def test_replay(self):
        doc = self.doc("wake_loss")
        doc["result"]["candidate"]["timeline"][0]["watts"][0] += .01
        raw = canonical(doc)
        with self.assertRaisesRegex(ValueError,"do not reproduce"):
            verify(raw,digest(raw))

    def test_insufficient(self):
        raw = canonical(self.doc("no_demand"))
        with self.assertRaisesRegex(ValueError,"No offered"):
            verify(raw,digest(raw))
        for value in (None,float("nan"),-1,float("inf"),True):
            with self.assertRaises(ValueError):
                assess(self.limits,{**self.limits,"energy_wh":value},self.limits)

    def test_invalid(self):
        for field,v in (("policy","typo"),("xy_m",[]),("watts",[])):
            with self.assertRaises(ValueError):
                compute({**self.cases["identity"],field:v},self.limits)
        for field,v in (("duration",0),("ue",9),("start",-1),("mbps",-2)):
            spec = deepcopy(self.cases["safe_sleep"])
            spec["events"][0][field] = v
            with self.assertRaises(ValueError):
                compute(spec,self.limits)

    def test_limits(self):
        a = dict.fromkeys(self.limits,25.)
        for key,limit in self.limits.items():
            sign = -1 if key in ("p05_mbps","served_pct") else 1
            for offset,expected in ((0,[]),(1e-8,[key]),(-1,[])):
                b = {**a,key:25+sign*(limit+offset)}
                self.assertEqual(assess(a,b,self.limits),expected)
