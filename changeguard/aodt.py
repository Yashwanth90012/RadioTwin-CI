"""Optional NVIDIA AODT 1.6 config-only interface. Never constructs a worker client."""
import argparse
from enum import Enum
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
from typing import Protocol


class Status(str,Enum):
    CONFIG_VALIDATED = "CONFIG_VALIDATED"
    WORKER_UNAVAILABLE = "WORKER_UNAVAILABLE"
    SIMULATION_VERIFIED = "SIMULATION_VERIFIED"


class Backend(Protocol):
    api_version: str
    def export(self, destination: Path, seed: int, channels: bool, slots: int) -> dict: ...


class AODT16:
    api_version = "1.6.0"

    def __init__(self, assets: Path, scene: str):
        if version("aodt-client")!=self.api_version:
            raise RuntimeError("This exporter requires aodt-client 1.6.0")
        if not assets.is_file() or not scene.strip():
            raise ValueError("Supply the external reference asset config and a worker scene identifier")
        self.assets,self.scene = assets,scene

    def export(self, destination: Path, seed: int=17, channels: bool=False, slots: int=12) -> dict:
        from aodt_client.config import SimConfig, SimMode, DBTable, Panel, AntennaElement, Nodes, Position
        from aodt_client.config import S3Config
        from omegaconf import OmegaConf
        if not (0<=seed<2**31 and 1<=slots<=10000):
            raise ValueError("Invalid seed or timeline")
        config = SimConfig(self.scene,SimMode.EM,str(self.assets.resolve()))
        config.set_simulation_id(f"changeguard_{seed}")
        # Inert local-only placeholders required by the 1.6 serializer.
        dummy = "UNCONFIGURED"
        storage = S3Config(bucket="changeguard-disabled",provider="s3compatible",
                           endpoint_url="https://storage.invalid",access_key=dummy,secret_key=dummy)
        config.set_s3_config(storage)
        config.set_num_batches(1)
        config.set_timeline(slots_per_batch=slots,realizations_per_slot=1)
        config.set_seed(seed)
        if channels:
            config.add_tables_to_db(DBTable.CIRS)
            config.add_tables_to_db(DBTable.CFRS)
            config.enable_parquet_export(timesteps_per_file=100)
            config.add_parquet_s3_config(storage)
        for ru in (True,False):
            panel = Panel.create_panel(
                antenna_elements=[AntennaElement.ThreeGPP38901 if ru else AntennaElement.InfinitesimalDipole],
                frequency_mhz=3600,vertical_spacing=.5,vertical_num=1,horizontal_spacing=.5,
                horizontal_num=2 if ru else 1,dual_polarized=True,roll_first=0,roll_second=90)
            (config.set_default_panel_ru if ru else config.set_default_panel_ue)(panel)
        for k in (1,2):
            ru = Nodes.create_ru(ru_id=k,frequency_mhz=3600,radiated_power_dbm=38.,fft_size=4096,scs_khz=30.)
            ru.set_position(Position.cartesian(k*30.,20.,0.))
            ru.set_height(18.)
            config.add_ru(ru)
            ue = Nodes.create_ue(ue_id=k,radiated_power_dbm=23.)
            for x in (12.,24.,36.):
                ue.add_waypoint(Position.cartesian(x,k*6.,0.),speed=1.5)
            config.add_ue(ue)
        destination.mkdir(mode=0o700,parents=True,exist_ok=False)
        file = destination/"scenario.yml"
        OmegaConf.save(config.to_dict(),file)
        loaded = SimConfig.from_yaml_file(str(file))
        before,after = config.to_dict(),loaded.to_dict()
        # v1.6 serializes the opt-in table set in unspecified order.
        for value in (before,after):
            tables = sorted(value["db"]["opt_in_tables"])
            if tables != (["cfrs","cirs"] if channels else []):
                raise ValueError("Channel selection mismatch")
            value["db"]["opt_in_tables"] = tables
        attrs = after["sim"]["Scenario"]["update"][0]["attributes"]
        if (attrs["sim_seed"],attrs["sim_slots_per_batch"],attrs["sim_batches"],
            attrs["sim_samples_per_slot"],attrs["sim_is_seeded"]) != (seed,slots,1,1,True):
            raise ValueError("Seed or timing mismatch")
        if any(len(ue["waypoints"])!=3 for ue in after["sim"]["UEs"]["add"]):
            raise ValueError("Missing UE waypoint")
        if sorted(loaded.get_ru_ids())!=[1,2] or sorted(loaded.get_ue_ids())!=[1,2]:
            raise ValueError("RU/UE IDs changed during round-trip")
        if before!=after:
            print("Different sections:",[k for k in before if before[k]!=after.get(k)])
            raise ValueError("Round-trip mismatch")
        report = dict(api=self.api_version,config=Status.CONFIG_VALIDATED,worker=Status.WORKER_UNAVAILABLE,
                      simulation_verified=False,rus=[1,2],ues=[1,2],slots=slots,seed=seed,channels=channels,
                      yaml_sha256=hashlib.sha256(file.read_bytes()).hexdigest(),
                      assets_sha256=hashlib.sha256(self.assets.read_bytes()).hexdigest())
        (destination/"validation.json").write_text(json.dumps(report,indent=2))
        return report


if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--assets",type=Path,default=Path("../aodt-reference/client/examples/example_client_assets.yml"))
    p.add_argument("--scene",default="test_data/maps/tokyo")
    p.add_argument("--seed",type=int,default=17)
    p.add_argument("--slots",type=int,default=12)
    p.add_argument("--channels",action="store_true")
    p.add_argument("--out",type=Path,default=Path("aodt-local/config"))
    a = p.parse_args()
    print(json.dumps(AODT16(a.assets,a.scene).export(a.out,a.seed,a.channels,a.slots)))
