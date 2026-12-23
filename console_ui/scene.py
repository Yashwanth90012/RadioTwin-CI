"""Orthographic rendering of installed Sionna scenes via their Mitsuba intersector."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import streamlit as st
from synthetic import CITY, DEMO_SEED, scene_for

W, H = 1280, 940
TOWERS = ["#43ead3", "#baa3ff", "#ffb85e"]


def camera(top):
    a, e = (0, np.pi/2) if top else (np.radians(32), np.radians(43))
    right = np.array([np.cos(a), np.sin(a), 0])
    eye = np.array([np.sin(a)*np.cos(e), -np.cos(a)*np.cos(e), np.sin(e)])
    return right, np.cross(eye, right), eye, (4 if top else 3.75)


@st.cache_data(show_spinner="Rendering local Sionna geometry on CPU…", max_entries=6)
def terrain(city: str, top: bool):
    if city not in (CITY, "munich", "florence", "etoile"):
        raise ValueError("Unknown scene asset")
    import mitsuba as mi
    mi.set_variant("llvm_ad_mono_polarized")
    import sionna.rt as rt
    scene = scene_for(DEMO_SEED) if city==CITY else rt.load_scene(getattr(rt.scene, city))
    right, up, eye, scale = camera(top)
    sun = np.array([-.55, -.4, .73])
    result = []
    for start in range(0, H, 100):
        v, u = np.mgrid[start:min(H,start+100), :W]
        screen = ((u-W/2)[...,None]*right + (H/2-v)[...,None]*up)/scale
        origin = (screen.reshape(-1,3) + 450*eye).T.copy()
        ray = mi.Ray3f(mi.Point3f(origin), mi.Vector3f(*(-eye).tolist()))
        hit = scene.mi_scene.ray_intersect(ray)
        shadow = scene.mi_scene.ray_test(hit.spawn_ray(mi.Vector3f(*sun.tolist()))).numpy()
        valid = hit.is_valid().numpy()
        n = hit.n.numpy().T
        z = hit.p.z.numpy()
        lighting = .42 + .5*np.clip(n @ sun, 0, 1)*(1-.8*shadow) + .09*n[:,2]
        tone = np.where((z > 2)[:,None], [164,193,215], [78,103,126])
        pixels = np.where(valid[:,None], tone*lighting[:,None], [19,34,50])
        result.append(pixels.reshape(*u.shape,3).astype("uint8"))
    return np.concatenate(result)


def compose(city, top, layer, trace, overhead, opacity):
    right, up, _, scale = camera(top)
    def point(x, y, z=1.5):
        return (W/2+scale*(right @ [x,y,z]), H/2-scale*(up @ [x,y,z]))
    pixels = terrain(city, top)
    # Invert screen projection on the receiver plane. Overlay is deliberately
    # translucent and drawn through roofs, never interpreted as roof power.
    v, u = np.mgrid[:H,:W]
    a = (u-W/2)/scale
    b = ((H/2-v)/scale-1.5*up[2])/np.linalg.norm(up[:2])
    i = np.floor((a*right[0]-b*right[1]+100)/4).astype(int)
    j = np.floor((a*right[1]+b*right[0]+100)/4).astype(int)
    inside = (i>=0)&(j>=0)&(i<50)&(j<50)
    if layer == "Overhead hit":
        if overhead is None:
            raise ValueError("Overhead intersections are unavailable for this map.")
        colors = np.where(overhead[...,None], [246,161,56], [43,103,165])
        legend = "Blue = clear upward ray  ·  Amber = overhead hit"
    else:
        signal = trace["rss" if layer=="Strongest RSS" else "grid"]
        safe = np.where(np.isfinite(signal), signal, -np.inf)
        best = safe.max(0)
        if layer == "Association":
            colors = np.array([[67,234,211],[186,163,255],[255,184,94]])[safe.argmax(0)]
            legend = "T1 teal  ·  T2 violet  ·  T3 amber"
        else:
            lo, hi, unit = (-115,-55,"dBm") if layer=="Strongest RSS" else (-10,25,"dB")
            t = np.clip((best-lo)/(hi-lo),0,1)
            colors = np.stack([np.interp(t,[0,.35,.65,1],ch) for ch in
                               ([217,82,8,171],[49,94,205,249],[115,239,199,96])],axis=-1)
            legend = f"Rose {lo} → blue → teal → lime {hi} {unit}"
        colors[~np.isfinite(best)] = [28,34,43]
        legend += "  ·  Charcoal = missing"
    rgb = pixels.copy()
    rgb[inside] = (1-opacity)*pixels[inside]+opacity*colors[j[inside],i[inside]]
    image = Image.fromarray(rgb)
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype("DejaVuSans.ttf", 21)
    corners = [point(x,y) for x,y in [(-100,-100),(100,-100),(100,100),(-100,100),(-100,-100)]]
    draw.line(corners, "#d8e6f4", 2)
    for tick in (-100,-50,0,50,100):
        for x,y,label in [(tick,-107,f"{tick}"),(-109,tick,str(tick))]:
            if tick == -100 and x == -109:
                continue
            draw.text(point(x,y),label,fill="white",font=font,anchor="mm",stroke_width=3,stroke_fill="#102235")
    for x,y,label in [(0,-114,"X (m)"),(-125,0,"Y (m)")]:
        if not top and x==0:
            x,y=12,-117
        draw.text(point(x,y),label,fill="white",font=font,anchor="mm",stroke_width=3,stroke_fill="#102235")
    return image, point, legend


def frame(image, point, positions, line, sample):
    out = image.copy()
    draw = ImageDraw.Draw(out)
    font = ImageFont.truetype("DejaVuSans-Bold.ttf", 23)
    draw.line(line, "#091626", 8)
    draw.line(line, "white", 3)
    for k, (x,y,z) in enumerate(positions):
        u,v = point(x,y,z)
        draw.line([point(x,y), (u,v)], TOWERS[k], 5)
        draw.circle((u,v),10,TOWERS[k], "white", 2)
        draw.rounded_rectangle([u-34,v-58,u+34,v-15],10,"#071726", TOWERS[k], 3)
        draw.text((u,v-37),f"T{k+1}",font=font,anchor="mm",fill=TOWERS[k])
    draw.circle(sample, 13, "#061727", "white", 5)
    return out
