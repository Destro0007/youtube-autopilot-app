"""The animals a new story can use. Each is modelled and painted by code, faces -y and stands on the floor. pose() moves it."""
import hashlib

from lib import *
from penguin import Penguin

CACHE = pathlib.Path(os.environ.get("ANIMAL_CACHE") or pathlib.Path.home() / ".cache" / "animal-shapes")


def skin(limbs, blend, step):
    """One smooth skin round all limbs. A limb is a list of (x, y, z, radius); limbs away from the middle are mirrored."""
    key = CACHE / (hashlib.sha1(repr((limbs, blend, step, 2)).encode()).hexdigest()[:16] + ".npz")
    if key.exists():
        d = np.load(key)
        return d["v"], d["f"]
    from skimage.measure import marching_cubes
    balls = []
    for limb in limbs:
        for side in ((1, -1) if any(abs(p[0]) > 1e-6 for p in limb) else (1,)):
            for a, b in zip(limb, limb[1:]):
                n = max(2, int(math.dist(a[:3], b[:3]) / max(.02, min(a[3], b[3]) * .28)))
                for i in range(n + 1):
                    q = [mix(x, y, i / n) for x, y in zip(a, b)]
                    balls.append((q[0] * side, *q[1:]))
    balls = np.array(balls, np.float32)
    lo, hi = (balls[:, :3] - balls[:, 3:]).min(0) - step * 4, (balls[:, :3] + balls[:, 3:]).max(0) + step * 4
    axes = [np.arange(a, b + step, step, np.float32) for a, b in zip(lo, hi)]
    field = np.full([len(a) for a in axes], 1e3, np.float32)
    for x, y, z, r in balls:  # a smooth union, worked out only near each ball
        reach = r + blend * 2.5
        s = tuple(slice(max(0, int((c - reach - a[0]) / step)), int((c + reach - a[0]) / step) + 2) for c, a in zip((x, y, z), axes))
        gx, gy, gz = np.meshgrid(*(a[q] for a, q in zip(axes, s)), indexing="ij", sparse=True)
        d, old = np.sqrt((gx - x) ** 2 + (gy - y) ** 2 + (gz - z) ** 2) - r, field[s]
        h = np.clip(.5 + .5 * (old - d) / blend, 0, 1)
        near = old < 900
        field[s] = np.where(near, old * (1 - h) + d * h - blend * h * (1 - h) * .5, d)
    v, f, _, _ = marching_cubes(field, 0, spacing=(step,) * 3)
    v += lo
    CACHE.mkdir(parents=True, exist_ok=True)
    tmp = key.with_suffix(f".{os.getpid()}.npz")
    np.savez(tmp, v=v.astype(np.float32), f=f.astype(np.int32))
    os.replace(tmp, key)
    return v, f


def hsh(p, s=0.):
    x = np.sin(p[:, 0] * 127.1 + p[:, 1] * 311.7 + p[:, 2] * 74.7 + s) * 43758.5453
    return x - np.floor(x)


def cells(p, size, seed=1):
    """Distance to the nearest and second nearest of many random points: giraffe patches and crocodile scales."""
    q, best, second = p / size, np.full(len(p), 9.), np.full(len(p), 9.)
    base = np.floor(q)
    for i in range(-1, 2):
        for j in range(-1, 2):
            for k in range(-1, 2):
                c = base + (i, j, k)
                o = c + np.stack([hsh(c, seed), hsh(c, seed + 3), hsh(c, seed + 7)], 1)
                d = np.linalg.norm(o - q, axis=1)
                second = np.where(d < best, best, np.minimum(second, d))
                best = np.minimum(best, d)
    return best, second


def col(h):
    return np.array(rgb(h)[:3])


def step_(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1)
    return (x * x * (3 - 2 * x))[:, None]


def paint_bear(p, n):
    c = col("#f4ecd8") * (1 - .25 * step_(.5, .0, p[:, 2])) + 0
    return c * (1 - step_(-1.43, -1.5, p[:, 1])) + col("#16130f") * step_(-1.43, -1.5, p[:, 1])


def paint_brown(p, n):
    c = col("#6b4327") * (1 - .45 * step_(.55, .1, p[:, 2]))
    s = step_(-1.18, -1.38, p[:, 1])
    c = c * (1 - s) + col("#a9805a") * s
    return c * (1 - step_(-1.43, -1.5, p[:, 1])) + col("#16130f") * step_(-1.43, -1.5, p[:, 1])


def paint_tiger(p, n):
    c = np.repeat(col("#e0822a")[None], len(p), 0)
    belly = step_(.1, -.55, n[:, 2])
    c = c * (1 - belly) + col("#f5ead6") * belly
    wob = .35 * np.sin(p[:, 2] * 9 + 2 * np.sin(p[:, 1] * 5)) + .25 * np.sin(p[:, 0] * 14)
    along = np.where(p[:, 2] < .42, p[:, 2] * 30, p[:, 1] * 24)
    stripe = step_(.55, .8, np.sin(along + 2.6 * wob)) * (1 - .75 * belly)
    c = c * (1 - stripe) + col("#15100c") * stripe
    muzzle = step_(-1.13, -1.2, p[:, 1]) * step_(.99, .93, p[:, 2])
    c = c * (1 - muzzle) + col("#f8f0e2") * muzzle
    nose = step_(-1.262, -1.275, p[:, 1]) * step_(.9, .93, p[:, 2])
    return c * (1 - nose) + col("#c9737a") * nose


def paint_elephant(p, n):
    c = col("#8b8580") * (.86 + .2 * hsh(np.round(p * 40))[:, None])
    return c * (1 - .3 * step_(.5, .0, p[:, 2]))


def paint_hippo(p, n):
    c = np.repeat(col("#6f6069")[None], len(p), 0)
    low = step_(.2, -.6, n[:, 2])
    return c * (1 - low) + col("#c98f8a") * low


def paint_giraffe(p, n):
    a, b = cells(p * np.array([1, 1, .9]) + .04 * np.sin(p * 11), .27)
    patch = step_(.06, .13, b - a) * step_(.55, .8, p[:, 2])
    c = col("#ecd9b0") * (1 - patch) + col("#9a5a26") * patch
    nose = step_(-1.68, -1.85, p[:, 1])
    return c * (1 - nose * .7) + col("#a98c6c") * nose * .7


def paint_croc(p, n):
    a, b = cells(p, .055)
    c = col("#566238") * (.75 + .45 * np.clip(b - a, 0, 1)[:, None])
    low = step_(.0, -.5, n[:, 2])
    c = c * (1 - low) + col("#d8cf9f") * low
    band = step_(.5, .8, np.sin(p[:, 1] * 9)) * (1 - low)
    return c * (1 - .35 * band)


def paint_shark(p, n):
    edge = .03 * np.sin(p[:, 1] * 13) + .02 * np.sin(p[:, 1] * 31 + p[:, 0] * 20)
    top = step_(-.05, .03, p[:, 2] - 1. + edge + .1)
    c = col("#f0efe8") * (1 - top) + col("#4d5b68") * top
    for i in range(5):  # the gills
        g = np.exp(-((p[:, 1] + .62 - i * .05 + .12 * (p[:, 2] - .95)) / .007) ** 2) * (np.abs(p[:, 2] - .97) < .12) * (np.abs(n[:, 0]) > .5)
        c = c * (1 - .8 * g[:, None])
    return c


# thighs and shoulders sink into the body, feet are flat and point forward
L4 = lambda x, yf, yh, top, r, foot, toe=.1: [  # noqa: E731  two pairs of legs
    [(x, yf, top, r), (x * 1.08, yf - .02, top * .5, r * .72), (x * 1.08, yf - .02, foot, foot * 1.15), (x * 1.08, yf - toe, foot * .75, foot * .9)],
    [(x, yh, top, r * 1.1), (x * 1.05, yh + .06, top * .5, r * .75), (x * 1.05, yh + .03, foot, foot * 1.15), (x * 1.05, yh - toe + .03, foot * .75, foot * .9)]]
BEAR = [[(0, .78, .84, .36), (0, .1, .88, .39), (0, -.5, .98, .38)], [(0, -.6, 1.0, .33), (0, -1.0, 1.13, .23)], [(0, -1.08, 1.17, .2), (0, -1.24, 1.12, .135), (0, -1.43, 1.08, .085)],
        *L4(.23, -.55, .72, .82, .2, .1, .14), [(.14, -1.03, 1.35, .045), (.15, -1.03, 1.385, .042)]]
SPECS = {
    "polar bear": dict(limbs=BEAR, blend=.1, step=.02, paint=paint_bear, neck=(0, -.72, 1.05), span=.3, hip=.78, feet=(-.55, .72), eye=(.125, -1.21, 1.235, .021), mouth=(0, -1.39, 1.0, .1), fur=(70, .5), h=1.45),
    "brown bear": dict(limbs=BEAR, blend=.1, step=.02, paint=paint_brown, neck=(0, -.72, 1.05), span=.3, hip=.78, feet=(-.55, .72), eye=(.125, -1.21, 1.235, .021), mouth=(0, -1.39, 1.0, .1), fur=(60, .7), h=1.45),
    "tiger": dict(limbs=[[(0, .7, .74, .25), (0, 0, .72, .265), (0, -.5, .78, .26)], [(0, -.55, .82, .21), (0, -.88, .96, .17)], [(0, -.97, 1.0, .175), (0, -1.1, .97, .125), (0, -1.2, .925, .078)], [(.05, -1.19, .905, .062), (.05, -1.2, .9, .06)],
                          *L4(.14, -.5, .64, .7, .13, .068, .1), [(.1, -.95, 1.14, .035), (.115, -.95, 1.185, .03)], [(0, .85, .8, .06), (0, 1.15, .6, .045), (0, 1.45, .5, .04), (0, 1.7, .62, .038)]],
                  blend=.07, step=.016, paint=paint_tiger, neck=(0, -.62, .86), span=.24, hip=.66, feet=(-.52, .66), eye=(.103, -1.085, 1.045, .021), mouth=(0, -1.17, .86, .075), fur=(90, .4), h=1.2),
    "elephant": dict(limbs=[[(0, .8, 1.55, .6), (0, 0, 1.65, .68), (0, -.6, 1.6, .58)], [(0, -.9, 1.85, .44), (0, -1.15, 1.95, .42)], [(0, -1.35, 1.8, .28), (0, -1.6, 1.45, .19), (0, -1.72, 1.0, .135), (0, -1.74, .55, .1), (0, -1.86, .3, .08)],
                             *L4(.36, -.6, .72, 1.2, .26, .2, .03), [(0, 1.38, 1.6, .05), (0, 1.5, 1.1, .035), (0, 1.48, .85, .05)]],
                     blend=.14, step=.034, paint=paint_elephant, neck=(0, -.85, 1.75), span=.35, hip=1.2, feet=(-.6, .72), eye=(.345, -1.4, 1.93, .032), mouth=(0, -1.45, 1.42, .08), fur=(26, 1.2), h=2.45),
    "giraffe": dict(limbs=[[(0, .5, 1.85, .33), (0, 0, 1.95, .37), (0, -.4, 2.02, .33)], [(0, -.5, 2.1, .28), (0, -.95, 2.9, .165), (0, -1.3, 3.75, .125)], [(0, -1.34, 3.86, .135), (0, -1.55, 3.76, .105), (0, -1.82, 3.62, .08)],
                            [(.19, -.42, 1.75, .17), (.19, -.43, .95, .085), (.19, -.42, .5, .062), (.19, -.43, .09, .07), (.19, -.48, .05, .065)], [(.19, .5, 1.7, .18), (.19, .58, .95, .085), (.19, .53, .5, .062), (.19, .53, .09, .07), (.19, .48, .05, .065)],
                            [(.05, -1.28, 3.97, .03), (.055, -1.26, 4.13, .028), (.055, -1.26, 4.15, .04)], [(.12, -1.25, 3.93, .035), (.24, -1.22, 3.97, .025)], [(0, .8, 1.9, .035), (0, .92, 1.3, .025), (0, .92, 1.05, .05)]],
                    blend=.08, step=.03, paint=paint_giraffe, neck=(0, -.6, 2.25), span=1.2, hip=1.65, feet=(-.42, .5), eye=(.118, -1.43, 3.87, .024), mouth=(0, -1.76, 3.53, .07), fur=(60, .3), h=4.15),
    "hippo": dict(limbs=[[(0, .75, .85, .5), (0, 0, .86, .56), (0, -.6, .88, .48)], [(0, -.8, .95, .4), (0, -1.1, 1.0, .33)], [(0, -1.25, 1.0, .29), (0, -1.55, .88, .27)], [(.13, -1.68, .88, .17), (.13, -1.7, .84, .17)], [(.14, -1.08, 1.33, .05), (.15, -1.07, 1.37, .05)],
                          *L4(.3, -.58, .66, .62, .2, .12, .07)], blend=.13, step=.027, paint=paint_hippo, neck=(0, -.8, .95), span=.3, hip=.6, feet=(-.62, .68), eye=(.2, -1.2, 1.28, .036), mouth=(0, -1.72, .72, .17), fur=(18, .5), h=1.4),
    "crocodile": dict(limbs=[[(0, .9, .3, .2), (0, 0, .32, .25), (0, -.6, .32, .2)], [(0, -.75, .33, .17), (0, -1.0, .35, .15), (0, -1.3, .31, .085), (0, -1.68, .28, .07)], [(.07, -1.0, .47, .045), (.07, -.97, .47, .045)], [(.03, -1.69, .33, .03), (.03, -1.68, .33, .03)],
                              [(0, 1.0, .28, .16), (0, 1.6, .2, .1), (.0, 2.2, .14, .05), (0, 2.7, .1, .025)],
                              [(.2, -.55, .28, .08), (.36, -.55, .2, .06), (.4, -.6, .06, .05), (.42, -.72, .035, .04)], [(.2, .75, .28, .09), (.38, .8, .2, .07), (.42, .72, .06, .055), (.44, .58, .035, .045)]],
                      blend=.07, step=.02, paint=paint_croc, neck=(0, -.7, .33), span=.2, hip=.2, feet=(-.55, .75), eye=(.088, -1.035, .492, .018), mouth=(0, -1.4, .21, .07), fur=(45, 1.6), h=.6, teeth=True),
    "shark": dict(limbs=[[(0, -1.3, 1.02, .05), (0, -1.12, 1.01, .13), (0, -.75, 1., .235), (0, -.25, 1., .275), (0, .35, 1.01, .2), (0, .9, 1.03, .09), (0, 1.2, 1.04, .055)]], blend=.08, step=.018, paint=paint_shark, neck=(0, -.7, 1.), span=.4, hip=0, feet=(9, 9),
                  eye=(.158, -1.0, 1.045, .02), mouth=(0, -1.0, .84, .1), fur=(50, .12), h=1.3, swims=True),
}


class Beast:
    def __init__(self, kind):
        S = self.S = SPECS[kind]
        self.kind, self.h, self.swims = kind, S["h"], S.get("swims", False)
        v, f = skin(S["limbs"], S["blend"], S["step"])
        self.base = v.astype(np.float64)
        self.root, self.body = empty(), None
        self.body = empty(self.root)
        m = mat("skin", rough=.5 if kind in ("hippo", "shark", "crocodile") else .8, sheen=.0 if kind in ("hippo", "shark", "crocodile", "elephant") else .3)
        at = m.node_tree.nodes.new("ShaderNodeVertexColor")
        at.layer_name = "paint"
        m.node_tree.links.new(at.outputs["Color"], bsdf(m).inputs["Base Color"])
        noise_bump(m, S["fur"][0], S["fur"][1], (1, .45, 1), .012)
        self.skin_m = m
        self.o = shape(self.base, f.tolist(), m, self.body)
        nrm = np.empty(len(v) * 3, np.float32)
        self.o.data.vertices.foreach_get("normal", nrm)
        c = np.clip(S["paint"](self.base, nrm.reshape(-1, 3).astype(np.float64)), 0, 1)
        layer = self.o.data.color_attributes.new("paint", "FLOAT_COLOR", "POINT")
        layer.data.foreach_set("color", np.concatenate([c, np.ones((len(c), 1))], 1).astype(np.float32).ravel())
        N = self.N = np.array(S["neck"])
        p = self.base
        if kind == "giraffe":
            self.w = step_(0, S["span"], p[:, 2] - N[2] + .1) * (p[:, 1] < .2)[:, None]
        else:
            self.w = step_(0, S["span"], N[1] - p[:, 1])
            if kind != "crocodile":
                self.w *= step_(N[2] - .62 * S["h"] / 1.4, N[2] - .45 * S["h"] / 1.4, p[:, 2]) if kind != "elephant" else step_(-.95, -1.1, p[:, 1]) * .5 + .5
        self.legs = []
        for y, phase in zip(S["feet"], (0, PI)):
            for s in (-1, 1):
                near = (np.sign(p[:, 0]) == s) & (np.abs(p[:, 1] - y) < .42 * max(1, S["h"] / 1.8))
                self.legs.append((near[:, None] * step_(S["hip"], S["hip"] * .6, p[:, 2]), np.array([0, y, S["hip"]]), phase + (PI if s > 0 else 0)))
        self.tail = step_(S["feet"][1] + .35, S["feet"][1] + 1., p[:, 1]) if not self.swims else None
        self.head = empty(self.body, tuple(N))
        g = Penguin.__init__.__globals__["materials"]()
        ex, ey, ez, er = S["eye"]
        for s in (-1, 1):
            ball(er, g["eye"], (ex * s - N[0], ey - N[1], ez - N[2]), self.head)
        mx, my, mz, mr = S["mouth"]
        self.jaw = empty(self.head, (mx - N[0], my - N[1], mz - N[2]))
        gum = ball(mr, mat("gum", "#8e2f38", .4, coat=.4), (0, 0, 0), self.jaw, (1, .9, .55))
        for s in (-1, 1):
            for k in (.35, .75):
                lathe([(.0001, .0), (mr * .07, .02), (mr * .11, mr * .35)], mat("tooth", "#f6efdc", .3), 10, self.jaw, (s * mr * k, -mr * .8 * (1.1 - k * .6), -mr * .1))
        self.gum = gum
        self.extras(kind, m, g)

    def extras(self, kind, m, g):
        N = self.N
        if kind == "elephant":
            self.ears = []
            for s in (-1, 1):
                e = empty(self.head, (s * .36, -1.02 - N[1], 2.05 - N[2]))
                n, v = 20, [(0, 0, 0)]
                for i in range(n):
                    a = 2 * PI * i / n
                    r = .48 * (1 + .18 * math.sin(a * 2 + .6))
                    v.append((s * (.36 + r * .95 * math.cos(a) * .8), .06 * math.sin(a * 3), -.18 + r * 1.15 * math.sin(a)))
                v[0] = (s * .36, .05, -.15)
                o = shape(v, [(0, i + 1, (i + 1) % n + 1) for i in range(n)], noise_bump(mat("ear", "#8a817c", .85), 14, .8), e)
                sub, so = o.modifiers.new("s", "SUBSURF"), o.modifiers.new("t", "SOLIDIFY")
                sub.levels = sub.render_levels = 2
                so.thickness = .03
                self.ears.append((e, s))
                tube([(s * .17, -1.45 - N[1], 1.5 - N[2]), (s * .22, -1.75 - N[1], 1.25 - N[2]), (s * .2, -2.0 - N[1], 1.35 - N[2])], .04, mat("tusk", "#f3ead2", .3, coat=.3), self.head, taper=(1.15, .9, .12))
        if kind == "crocodile":
            r = random.Random(3)
            sc = mat("scute", "#465030", .6)
            for i in range(26):
                y = -.55 + i * .11
                z = .3 + .25 * (1 - max(0, (y - .5) / 2) ** .8) if y > .5 else .55
                for s in (-.09, .09) if y < 1.2 else (0,):
                    b = lathe([(.0001, .07), (.03, 0)], sc, 6, self.body, (s, y, z - .02 - (.0 if y < .9 else .02)))
                    b.scale.y = 1.5
            for s in (-1, 1):
                for i in range(9):
                    lathe([(.0001, -.035), (.008, 0)], mat("tooth2", "#f6efdc", .3), 8, self.head, (s * (.078 - .003 * i * .4), -1.25 - i * .05 - N[1], .285 - N[2]))
        if kind == "shark":
            dark = mat("fin", "#45525e", .5)
            noise_bump(dark, 50, .12)

            def fin(at, span, chord, sweep, parent, rot=(0, 0, 0)):
                n, seg, v = 16, 12, []
                for i in range(n):
                    k = i / (n - 1)
                    c = chord * (1 - k) ** .7 * .5 + .004
                    for j in range(seg):
                        a = 2 * PI * j / seg
                        v.append((.10 * c * math.sin(a), c * math.cos(a) + sweep * k ** 1.3, span * k))
                return shape(v, [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(n - 1) for j in range(seg)], dark, parent, at, rot)
            fin((0, -.2, 1.2), .38, .42, .25, self.body)
            fin((0, .7, 1.1), .1, .14, .07, self.body)
            self.side = [fin((s * .2, -.45, .9), .6, .34, .3, self.body, (0, s * (PI / 2 + .45), 0)) for s in (-1, 1)]
            self.tailfin = empty(self.body, (0, 1.15, 1.04))
            fin((0, .05, 0), .48, .26, .3, self.tailfin)
            fin((0, .05, 0), .34, .22, .18, self.tailfin, (PI, 0, 0)).scale.y = -1

    def pose(self, t, at=(0, 0, 0), turn=0., yaw=None, pitch=None, lean=0., roll=0., mouth=0., walk=0., puff=0., tilt=0., **_):
        if yaw is None:
            yaw = .3 * math.sin(t * .7) + .12 * math.sin(t * 1.9)
        if pitch is None:
            pitch = .05 * math.sin(t * 1.1)
        self.root.location, self.root.rotation_euler = at, (0, 0, turn)
        self.body.rotation_euler = (lean, roll + .03 * math.sin(t * 6) * walk, 0)
        if self.kind == "giraffe":
            yaw, pitch = yaw * .6, pitch * .5
        q = Euler((-pitch, tilt, yaw)).to_quaternion()
        self.head.rotation_euler = q.to_euler()
        v, N = self.base.copy(), self.N
        v[:, [0, 2]] += (v[:, [0, 2]] - (0, N[2] * .85)) * ((.01 * math.sin(t * 2) + .05 * puff) * np.exp(-(v[:, 1] / .6) ** 2))[:, None] * (v[:, 2:3] > self.S["hip"] * .8)
        for w, pivot, ph in self.legs:
            a = .32 * math.sin(t * 6 + ph) * walk
            if walk > .01:
                R = np.array(Euler((a, 0, 0)).to_matrix())
                p = v - pivot
                v += w * (p @ R.T - p)
                v[:, 2] += (w[:, 0] * .08 * self.h * max(0, math.cos(t * 6 + ph)) * walk)
        if self.swims:  # the whole body waves from side to side
            k = np.clip((v[:, 1] + .6) / 1.9, 0, 1) ** 1.6
            v[:, 0] += .2 * k * np.sin(t * 5 - v[:, 1] * 2.2)
            self.tailfin.location.x = .2 * math.sin(t * 5 - 2.6)
            self.tailfin.rotation_euler.z = -.42 * math.cos(t * 5 - 2.6)
        elif self.tail is not None:
            k = self.tail[:, 0]
            v[:, 0] += .16 * k * np.sin(t * 2.2 - v[:, 1]) * (1.6 if self.kind == "crocodile" else 1)
        R = np.array(q.to_matrix())
        p = v - N
        v += self.w * (p @ R.T - p)
        self.o.data.vertices.foreach_set("co", v.astype(np.float32).ravel())
        self.o.data.update()
        show(self.jaw, mouth > .12 or self.swims)
        self.jaw.scale = (1, 1, .5 + 1.1 * mouth)
        self.jaw.rotation_euler.x = .25 * mouth
        for e, s in getattr(self, "ears", []):
            e.rotation_euler.z = s * (-.45 + .25 * math.sin(t * 2.3))
        return self


class Octopus:
    kind, h, swims = "octopus", .75, False

    def __init__(self, *_):
        self.root = empty()
        self.body = empty(self.root, (0, 0, .2))
        m = mat("octo", "#b8452d", .35, coat=.35, sub=.1)
        nt = m.node_tree
        co, no, rp = (nt.nodes.new("ShaderNode" + k) for k in ("TexCoord", "TexNoise", "ValToRGB"))
        no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 11, 5
        nt.links.new(co.outputs["Object"], no.inputs["Vector"])
        nt.links.new(no.outputs["Fac"], rp.inputs[0])
        rp.color_ramp.elements[0].position, rp.color_ramp.elements[1].position = .36, .66
        rp.color_ramp.elements[0].color, rp.color_ramp.elements[1].color = rgb("#8f2a20"), rgb("#e88258")
        nt.links.new(rp.outputs[0], bsdf(m).inputs["Base Color"])
        noise_bump(m, 26, .5, dist=.015)
        v, f = skin([[(0, .02, .0, .12), (0, .0, .12, .125), (0, .1, .3, .17), (0, .17, .44, .15)], [(.085, -.07, .17, .05), (.09, -.08, .175, .045)]], .06, .014)
        self.skin_o = shape(v, f.tolist(), m, self.body)
        gold, dark = mat("iris", "#e9c25b", .1, coat=1), mat("slit", "#0b0806", .1, coat=1)
        for s in (-1, 1):
            e = empty(self.body, (s * .105, -.108, .185), (0, 0, s * .45))
            ball(.032, gold, (0, 0, 0), e)
            ball(.03, dark, (0, -.0125, 0), e, (.72, .72, .28))
        self.arms = []
        for i in range(8):
            c = bpy.data.curves.new("arm", "CURVE")
            c.dimensions, c.bevel_depth, c.bevel_resolution, c.resolution_u = "3D", .052, 5, 5
            s = c.splines.new("NURBS")
            s.points.add(11)
            s.use_endpoint_u, s.order_u = True, 4
            for k, q in enumerate(s.points):
                q.radius = (1 - k / 11.5) ** .8 + .03
            self.arms.append((add(bpy.data.objects.new("arm", c), self.root, m=m), s))

    def pose(self, t, at=(0, 0, 0), turn=0., yaw=None, pitch=None, lean=0., roll=0., mouth=0., walk=0., puff=0., arms=.1, tilt=0., **_):
        self.root.location, self.root.rotation_euler = at, (0, 0, turn)
        br = 1 + .03 * math.sin(t * 2.4) + .08 * puff
        self.body.scale = (br, br, 2 - br)
        self.body.rotation_euler = (lean + (pitch or 0) * -.3, roll + tilt + .05 * math.sin(t * 1.3), (yaw if yaw is not None else .25 * math.sin(t * .8)))
        for i, (o, s) in enumerate(self.arms):
            a = (i + .5) * PI / 4 - PI / 2
            up = max(0, arms - .2) * (1 if i in (0, 3, 4, 7) else .25)
            for k, q in enumerate(s.points):
                u = k / 11
                r = .07 + .62 * u * (1 - .25 * up)
                w = .09 * u * math.sin(t * (1.6 + 2 * walk) - k * .75 + i * 1.9)
                b = a + .9 * u * u * math.sin(i * 2.3 + .4 * math.sin(t * .6 + i)) + w * 1.6
                q.co = (r * math.cos(b), r * math.sin(b), .2 - .165 * min(1, u * 2.6) + .55 * up * u ** 1.5 + .05 * max(0, math.sin(t * 1.7 - k * .8 + i)) * u, 1)
        return self


PENGUIN_H = 1.1
KINDS = ["penguin", *SPECS, "octopus"]


def make(kind):
    if kind == "penguin":
        p = Penguin(1)
        p.kind, p.h, p.swims = "penguin", PENGUIN_H, False
        return p
    return Octopus() if kind == "octopus" else Beast(kind)


__all__ = ["make", "KINDS", "SPECS", "Beast", "Octopus"]
