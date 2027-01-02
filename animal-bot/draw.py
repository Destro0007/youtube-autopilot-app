"""Draws the 3D pictures of a video with Blender, without words on top.

    python draw.py <work folder> still <seconds>...         into <work folder>/still
    python draw.py <work folder> frames <first> <end>       into <work folder>/frames (pictures that already exist are kept)
"""
import importlib
import json
import os
import pathlib
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "sets")]
import bpy  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
from lib import *  # noqa: E402,F403

folder, mode = pathlib.Path(sys.argv[1]), sys.argv[2]
V = json.loads((folder / "video.json").read_text())
FPS = int(os.environ.get("FPS") or 24)
W = int(os.environ.get("DRAW_WIDTH") or 540)


class Cue:
    """cue("name", t) is the number of seconds since that moment in the story, or a negative number before it."""
    story = V
    times = {a["name"]: a["t"] for a in V["actions"] if a["do"] == "cue"}

    def time(self, name):
        return self.times.get(name, 1e6)

    def __call__(self, name, t):
        return t - self.time(name)


s = bpy.context.scene
s.render.engine = "CYCLES"
c = s.cycles
c.samples, c.use_adaptive_sampling = int(os.environ.get("SAMPLES") or 6), False
c.use_denoising, c.denoiser, c.denoising_quality, c.denoising_prefilter = True, "OPENIMAGEDENOISE", "FAST", "FAST"
c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transparent_max_bounces = 2, 1, 1, 10
c.use_light_tree, c.light_sampling_threshold = False, .05
c.use_fast_gi, c.fast_gi_method, c.ao_bounces, c.ao_bounces_render = True, "REPLACE", 1, 1  # four times faster, and hard to tell apart
c.caustics_reflective = c.caustics_refractive = False
c.sample_clamp_indirect = 3
s.render.use_persistent_data = True
if os.environ.get("THREADS"):
    s.render.threads_mode, s.render.threads = "FIXED", int(os.environ["THREADS"])
s.render.resolution_x, s.render.resolution_y = W, W * 16 // 9
s.render.image_settings.file_format, s.render.image_settings.quality = "JPEG", 95
s.view_settings.view_transform, s.view_settings.look = "AgX", "AgX - Medium High Contrast"
s.view_settings.exposure = .25
s.world = bpy.data.worlds.new("world")
bg = s.world.node_tree.nodes["Background"] if s.world.node_tree else None
if bg is None:
    s.world.use_nodes = True
    bg = s.world.node_tree.nodes["Background"]
bg.inputs[0].default_value = rgb("#cfe0f0")
s.world.light_settings.distance, s.world.light_settings.ao_factor = 1.5, .9
cam = add(bpy.data.objects.new("camera", bpy.data.cameras.new("camera")))
cam.data.sensor_fit, cam.data.sensor_width, cam.data.clip_start = "HORIZONTAL", 20, .03
s.camera = cam
stage = importlib.import_module(V["set"]).Set(Cue(), V["look"])

# the names of the fixes, as thick letters that hang in front of the camera
front = mat("letters", V["look"].get("accent", "#35c8ff"), .35, coat=.4, emit=.12)
deep = mat("letters-back", V["look"].get("deep", "#0a3350"), .5)
white = mat("small", "#ffffff", .35, emit=.15)
TITLES = []
for a in V["actions"]:
    if a["do"] == "title":
        g, big = empty(cam), " ".join(a["text"][1:]).split()
        size = min(.105, .33 / (.56 * max(len(x) for x in big)))
        for m, dz, grow in ((front, 0, 0), (deep, -size * .2, size * .05)):  # the letters and a dark edge behind them
            n = words3d(big, m, size, g)
            n.location.z = dz
            for o in n.children:
                o.data.offset = grow
            n = words3d(a["text"][:1], white if m is front else m, size * .5, g)
            n.location = (-.1, size * .8, dz)
            for o in n.children:
                o.data.offset = grow
        TITLES.append((a, g))
tl = light("POINT", (-.1, .12, -.2), energy=.25, size=.05, parent=cam)
ROOT = {n: [r, *r.children_recursive] for n, r in stage.roots.items()}


def place(t):
    k = next((i for i, x in enumerate(V["shots"]) if t < x["end"]), len(V["shots"]) - 1)
    S = V["shots"][k]
    q = cl((t - S["t"]) / S["dur"])
    q = mix(q, q * q * (3 - 2 * q), .6)
    a = [mix(x, y, q) for x, y in zip(S["a"], S["b"])]
    off = stage.roots[S["set"]].location
    sway = [.006 * math.sin(t * 1.1), .005 * math.sin(t * 1.4 + 1), .005 * math.sin(t * 1.25 + 2)]
    cam.location = Vector(a[:3]) + off + Vector(sway)
    aim(cam, Vector(a[3:6]) + off)
    cam.data.lens = a[6] * {"room": 1.12, "pool": .95, "home": 1.05}.get(S["set"], 1)
    for n, objs in ROOT.items():  # only the set in this shot is drawn
        for o in objs:
            if o.hide_viewport == (n == S["set"]):
                o.hide_viewport = n != S["set"]
    bg.inputs[1].default_value = {"home": .55, "room": .55, "pool": .3, "deep": .08, "ice": .25}.get(S["set"], .4) * getattr(stage, "ambient", 1)
    stage.update(S["set"], t)
    lit = False
    for a, g in TITLES:
        d = t - a["t"]
        on = 0 < d < 1.35
        show(g, on)
        lit = lit or on
        if on:
            k = spring(d, 2.4, 7) * (1 - ss(1.15, 1.35, d))
            g.scale = (max(.001, k * 24 / cam.data.lens),) * 3
            g.location = (0, -3.1 / cam.data.lens + .02 * (len(a['text']) < 3), -.5)
            g.rotation_euler = (-.12 + .05 * math.sin(d * 3), .38 * math.cos(d * 1.9), .05)
    show(tl, lit)


def shoot(t, path):
    place(t)
    s.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


if mode == "still":
    (folder / "still").mkdir(exist_ok=True)
    for t in map(float, sys.argv[3:]):
        t0 = time.time()
        shoot(t, folder / "still" / f"{t:06.2f}.jpg")
        print(f"DREW {t} in {time.time() - t0:.1f} s", flush=True)
else:  # several copies of this program can share the work: each takes the next 24 frames nobody has started
    out, marks = folder / "frames", folder / "marks"
    out.mkdir(exist_ok=True), marks.mkdir(exist_ok=True)
    first, end = int(sys.argv[3]), int(sys.argv[4])
    for a in range(first, end, 24):
        try:
            (marks / str(a)).mkdir()
        except FileExistsError:
            continue
        t0 = time.time()
        for f in range(a, min(a + 24, end)):
            if not (out / f"{f:05d}.jpg").exists():
                shoot(f / FPS, out / f"{f:05d}.jpg")
        print(f"DREW {a} in {time.time() - t0:.0f} s", flush=True)
