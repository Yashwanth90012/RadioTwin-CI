"""Original parameterized blocks in local metres. No geographic inputs."""
import random

import numpy as np

CITY = "Prism District"
TRAIN_SEED, DEMO_SEED = 125, 904
POSITIONS = ((-72, 36, 48), (0, -72, 44), (72, 36, 51))
POWERS = (31, 30, 32)
SAMPLES = 300_000


def boxes(seed: int):
    """Yield box center and full extent. Streets follow multiples of 36 m."""
    rng = random.Random(seed)
    yield (0, 0, -1, 520, 520, 2)
    for i in range(-4, 4):
        for j in range(-4, 4):
            x, y = 36*i+18, 36*j+18
            if (i,j) in ((-1,0),(1,-2),(-3,-1),(2,2)):
                continue
            w, d = rng.randint(20,26), rng.randint(19,26)
            h = rng.choice([9,12,15,18,21,24])
            yield (x,y,h/2,w,d,h)
            if rng.random() < .68:
                rise = rng.choice([4,7,11,15])
                yield (x+2,y-2,h+rise/2,w-7,d-7,rise)
                h += rise
            if rng.random() < .5:
                yield (x+1,y-1,h+1.5,6,5,3)


def xml(seed: int) -> str:
    lines = ['<scene version="3.0.0">',
             '<bsdf type="itu-radio-material" id="stone">'
             '<string name="type" value="concrete"/><float name="thickness" value="0.25"/></bsdf>']
    for k,(x,y,z,w,d,h) in enumerate(boxes(seed)):
        lines.append(f'<shape type="cube" id="block_{k}"><transform name="to_world">'
                     f'<scale x="{w/2}" y="{d/2}" z="{h/2}"/>'
                     f'<translate x="{x}" y="{y}" z="{z}"/></transform>'
                     '<ref id="stone"/></shape>')
    return "\n".join([*lines,"</scene>"])


def scene_for(seed: int):
    import mitsuba as mi
    mi.set_variant("llvm_ad_mono_polarized")
    import sionna.rt as rt
    return rt.load_scene_from_string(xml(seed))


def simulate(seed: int) -> tuple[np.ndarray,np.ndarray]:
    scene = scene_for(seed)
    import mitsuba as mi
    import sionna.rt as rt
    scene.frequency = 3.5e9
    scene.bandwidth = 20e6
    scene.tx_array = scene.rx_array = rt.PlanarArray(num_rows=1,num_cols=1,pattern="iso",polarization="V")
    for i,(pos,power) in enumerate(zip(POSITIONS, POWERS, strict=True)):
        scene.add(rt.Transmitter(name=f"T{i+1}", position=list(pos), power_dbm=power))
    maps = rt.RadioMapSolver()(scene=scene,max_depth=3,samples_per_tx=SAMPLES,seed=seed,
                               center=[0,0,1.5],orientation=[0,0,0],size=[200,200],cell_size=[4,4])
    power = maps.rss.numpy().astype("float64")
    centers = maps.cell_centers.numpy()
    rays = mi.Ray3f(mi.Point3f(centers.reshape(-1,3).T.copy()),mi.Vector3f(0,0,1))
    overhead = scene.mi_scene.ray_test(rays).numpy().reshape(50,50)
    if power.shape!=(3,50,50) or not np.isfinite(power).all() or not (power>0).any():
        raise ValueError("Invalid synthetic radio map")
    return power,overhead


if __name__=="__main__":
    p, occupied = simulate(DEMO_SEED)
    print(p.shape, int(occupied.sum()), p.max())
