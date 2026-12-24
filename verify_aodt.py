"""Explicit opt-in SDK contract test using only the external 1.6 asset descriptor."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json

from changeguard.aodt import AODT16

backend = AODT16(Path("../aodt-reference/client/examples/example_client_assets.yml"),
                 "test_data/maps/tokyo")
with TemporaryDirectory() as d:
    for use_channels,seed,slots in ((False,17,12),(True,37,24)):
        result = backend.export(Path(d)/str(seed),seed,use_channels,slots)
        if result["simulation_verified"] or result["config"]!="CONFIG_VALIDATED":
            raise RuntimeError("Invalid configuration-only state")
        print(json.dumps(result))
