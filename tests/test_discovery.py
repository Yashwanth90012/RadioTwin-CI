from dataclasses import asdict
import json
from pathlib import Path
import random
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

import numpy as np

from changeguard.network import Event,Network
from changeguard.replay import bundle,replay
from changeguard.search import draw,mutate,reduce_events
from changeguard.streets import routes
from changeguard.study import compare


class Discovery(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads(Path("guard.json").read_text())
        net = Network(**self.plan["network"])
        self.net = net
        power = np.zeros((net.seconds,net.users,3))
        power[:,:,1] = 1e-9
        self.s = dict(watts=power.tolist(),geometry=2101,mobility_seed=6,
                      xy_m=routes(net.users,net.seconds,6,2101).tolist())

    def test_reduction_and_replay(self):
        target = "missing_ue_s"
        original = [Event(2,11,5,3),Event(5,27,6,8)]
        reduced,_ = reduce_events(self.s,original,self.plan,"guarded",target)
        self.assertEqual(len(reduced),1)
        self.assertNotIn(target,compare(self.s,[],self.plan,"guarded")["failed"])
        with TemporaryDirectory() as folder:
            path = Path(folder)/"replay.zip"
            bundle(path,self.s,original,reduced,"guarded",dict(schema=1,plan=self.plan),dict(target=target))
            self.assertEqual(replay(path)["events"],1)
            tampered = Path(folder)/"modified.zip"
            with ZipFile(path) as src,ZipFile(tampered,"w") as dst:
                for k in src.namelist():
                    dst.writestr(k,b"[]" if k=="events.json" else src.read(k))
            with self.assertRaisesRegex(ValueError,"digest"):
                replay(tampered)

    def test_deterministic_search(self):
        prior = draw(random.Random(3),self.net)
        self.assertEqual(prior,draw(random.Random(3),self.net))
        newer = mutate(prior,random.Random(13),self.net)
        self.assertNotEqual(newer,prior)
        self.assertEqual(prior,draw(random.Random(3),self.net))

    def test_all_events(self):
        for seed in range(8):
            for mode in ("fixed","guarded"):
                r = compare(self.s,draw(random.Random(seed),self.net),self.plan,mode)
                self.assertTrue(r["baseline"]["metrics"]["served_pct"]>=r["candidate"]["metrics"]["served_pct"])
