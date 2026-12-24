"""Fabricated schema fixtures only. No worker observations or RF results."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest


@unittest.skipUnless(importlib.util.find_spec("pyarrow"),"requires pyarrow")
class Parquet(unittest.TestCase):
    def setUp(self):
        from changeguard.parquet import UNITS
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.yaml = hashlib.sha256(b"synthetic fixture config").hexdigest()
        self.meta = dict(source="SYNTHETIC_FIXTURE",sdk_version="1.6.0",scene_id="fixture",
                         run_id="fixture",yaml_sha256=self.yaml,units=dict(UNITS),meters_per_unit=.5,
                         bounds_m=[[-20,20],[-20,20],[0,100]],sha256={})
        self.rows = dict(rus=dict(ID=1,radiated_power=2.,position=[0.,0.,12.],subcarrier_spacing=30000.),
            ues=dict(ID=9,radiated_power=.1,batch_indices=[0],route_positions=[[[1.,2.,3.]]],
                     route_times=[[.25]]),
            time_info=dict(time_idx=1,batch_idx=0,slot_idx=0,symbol_idx=0),
            cirs=dict(time_idx=1,ru_id=1,ue_id=9,ru_ant_el=[0,0,0],ue_ant_el=[0,0,0],
                      cir_re=[.125],cir_im=[0.],cir_delay=[1e-6]),
            cfrs=dict(time_idx=1,ru_id=1,ue_id=9,ru_ant_el=[0,0,0],ue_ant_el=[0,0,0],
                      cfr_re=[.125],cfr_im=[0.]))

    def fixture(self):
        from changeguard.parquet import SCHEMAS,pa,pq,read_results
        for name,row in self.rows.items():
            file = self.root/(name+".parquet")
            pq.write_table(pa.Table.from_pylist([row],schema=SCHEMAS[name]),file)
            self.meta["sha256"][name] = hashlib.sha256(file.read_bytes()).hexdigest()
        (self.root/"provenance.json").write_text(json.dumps(self.meta))
        return read_results(self.root,self.yaml)

    def test_fixture(self):
        result = self.fixture()
        self.assertEqual(result["ru_positions_m"][1][-1],6.)
        self.assertFalse(result["simulation_verified"])

    def test_wrong_units(self):
        self.meta["units"]["power"]="dBm"
        self.assertRaises(ValueError,self.fixture)

    def test_invalid_delay(self):
        self.rows["cirs"]["cir_delay"]=[-1.]
        self.assertRaises(ValueError,self.fixture)

    def test_digest_mismatch(self):
        from changeguard.parquet import read_results
        self.fixture()
        (self.root/"rus.parquet").write_bytes(b"changed")
        self.assertRaises(ValueError,read_results,self.root,self.yaml)

    def test_bad_origin(self):
        self.rows["rus"]["position"][0]=2000.
        self.assertRaises(ValueError,self.fixture)

    def test_orphan_channel(self):
        self.rows["cfrs"]["time_idx"]=3
        self.assertRaises(ValueError,self.fixture)

    def test_fake_verification(self):
        self.meta["source"]="SIMULATION_VERIFIED"
        self.assertRaises(ValueError,self.fixture)
