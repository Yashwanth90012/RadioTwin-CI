"""Check both synthetic cameras. Archived views require explicit --archive."""
import sys
import numpy as np
from console_ui.scene import compose, frame
from pathlib import Path
import json

archive = "--archive" in sys.argv
if archive and Path("generated/layout0_17.npz").exists():
    with np.load("generated/layout0_17.npz") as source:
        grid = source["cell_centers"]
        print(grid[0,0],grid[0,-1],grid[-1,0])
        np.testing.assert_allclose(grid[:,:,0], np.tile(np.arange(-98,100,4),(50,1)))
        np.testing.assert_allclose(grid[:,:,1], np.tile(np.arange(-98,100,4)[:,None],(1,50)))
cases = [("dev","layout0_17"), ("dev","layout2_17"), ("final","test_01")] if archive else [("dev","prism")]
for run, name in cases:
    root = Path("runs" if archive else "demo-output")/run
    if not (root/"manifest.json").exists():
        if not archive:
            raise FileNotFoundError("Run python demo.py first")
        continue
    meta = json.loads((root/"manifest.json").read_text())["scenarios"][name]["metadata"]
    for top in [False,True]:
        with np.load(root/f"{name}_0.5_rows.npz") as f:
            im, project, _ = compose(meta["city"], top, "Best SINR", f, None, .45)
            render = frame(im,project,meta["positions"],[project(-86,2),project(90,2)],project(-38,2))
            assert np.asarray(render).std() > 20
            print(meta["city"],top,render.size)
