"""An emperor penguin, 1.12 m tall, modelled and painted by code. It faces -y. pose() moves it."""
from lib import *

# height, half width, half depth, how far forward (+ is towards the belly)
RINGS = [(.045, .02, .02, -.05), (.05, .10, .09, -.04), (.075, .145, .135, -.03), (.13, .175, .165, -.01), (.22, .198, .188, .008), (.34, .207, .2, .02), (.46, .202, .196, .028),
         (.58, .188, .182, .028), (.68, .168, .158, .02), (.76, .142, .13, .01), (.82, .115, .107, .003), (.87, .096, .093, .0), (.915, .084, .087, .004),
         (.955, .077, .086, .012), (.995, .073, .086, .018), (1.035, .066, .08, .02), (1.065, .052, .065, .016), (1.085, .034, .044, .01), (1.095, .012, .016, .006)]
NECK = Vector((0, 0, .80))
SEG, ROWS = 128, 190
_mesh = {}


def _surface():
    r = np.array(RINGS)
    k = np.linspace(0, 1, ROWS)
    u = np.linspace(0, 1, len(r))
    # a smooth curve through the rings
    from numpy.polynomial import polynomial  # noqa: F401
    col = []
    for i in range(4):
        y = r[:, i]
        m = np.gradient(y, u)
        j = np.clip(np.searchsorted(u, k) - 1, 0, len(u) - 2)
        h = u[j + 1] - u[j]
        s = (k - u[j]) / h
        col.append((2 * s**3 - 3 * s**2 + 1) * y[j] + (s**3 - 2 * s**2 + s) * h * m[j] + (-2 * s**3 + 3 * s**2) * y[j + 1] + (s**3 - s**2) * h * m[j + 1])
    z, w, d, f = col
    a = np.linspace(0, 2 * PI, SEG, endpoint=False)
    X = np.outer(w, np.sin(a))
    Y = -(np.outer(d, np.cos(a)) + f[:, None])
    Z = np.repeat(z[:, None], SEG, 1)
    return X, Y, Z, np.repeat(a[None], ROWS, 0)


def _smooth(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def _paint(z, a):
    """Feather colours by height and by angle from the middle of the belly."""
    ang = np.abs((a + PI) % (2 * PI) - PI)  # 0 is the belly, pi is the back
    rng = np.random.default_rng(4)
    grain = rng.normal(0, 1, z.shape)
    white, black, slate = (np.array(rgb(c)[:3]) for c in ("#f3efe6", "#0e1016", "#39424e"))
    yellow, gold = (np.array(rgb(c)[:3]) for c in ("#f6dd86", "#f2a51d"))
    edge = np.interp(z, [0, .1, .3, .55, .7, .78, .84], [1.15, 1.35, 1.5, 1.55, 1.5, 1.35, 1.2])
    back = _smooth(-.05, .05, ang - edge + grain * .008)
    c = white + (yellow - white) * (_smooth(.56, .80, z))[..., None] * .95
    dark = _smooth(edge, edge + .3, ang)[..., None]  # a dark line next to the white, slate grey on the back
    coat = black * (1 - dark) + slate * dark
    c = c * (1 - back[..., None]) + coat * back[..., None]
    hood = _smooth(.862, .878, z + .035 * np.cos(ang) * -1 + .012 * np.sin(ang * 3) + grain * .0015)  # black head
    c = c * (1 - hood[..., None]) + black * hood[..., None]
    patch = np.exp(-(((ang - 1.72) / .42) ** 2 + ((z - .915 + .07 * (ang - 1.72)) / .052) ** 2) ** 1.6)  # the golden ear patch
    inner = _smooth(.35, .6, patch)[..., None]
    c = c * (1 - inner) + (gold * .75 + yellow * .25) * inner
    low = _smooth(.84, .8, z) * _smooth(.74, .8, z) * np.exp(-((ang - 1.35) / .25) ** 4)
    c = c * (1 - .8 * low[..., None]) + gold * .8 * low[..., None]
    return np.clip(c * (1 + grain[..., None] * .04), 0, 1)


def _feathers():
    m = mat("feathers", rough=.55, sheen=.25)
    nt = m.node_tree
    at = nt.nodes.new("ShaderNodeVertexColor")
    at.layer_name = "paint"
    nt.links.new(at.outputs["Color"], bsdf(m).inputs["Base Color"])
    return noise_bump(m, 90, .35, (1, 1, .35), .006)


def _blade():
    """One flipper, hanging down from the shoulder at the origin."""
    n, seg, v = 26, 16, []
    for i in range(n):
        k = i / (n - 1)
        w = .052 * (1 - .15 * k) * math.sqrt(max(0, 1 - (max(0, k - .8) / .2) ** 2)) * ss(-.25, .2, k) + .002
        th = .014 * (1 - .7 * k) + .001
        for j in range(seg):
            a = 2 * PI * j / seg
            v.append((th * math.cos(a), w * math.sin(a) + .05 * k * k, -.36 * k))
    f = [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(n - 1) for j in range(seg)]
    return v, f


def _beak(up):
    n, seg, v = 18, 12, []
    for i in range(n):
        k = i / (n - 1)
        r = .0155 * (1 - k) ** .7 + .0015
        for j in range(seg):
            a = PI * j / (seg - 1)
            v.append((r * math.cos(a) * 1.05, -.108 * k, (r * math.sin(a) * (1.1 if up else -.75)) - .018 * k ** 2.2))
    f = [(i * seg + j, (i + 1) * seg + j, (i + 1) * seg + (j + 1) % seg, i * seg + (j + 1) % seg) for i in range(n - 1) for j in range(seg)]
    return v, f


def materials():
    if not _mesh:
        _mesh.update(feathers=_feathers(), black=noise_bump(mat("flipper", "#14171d", .55, sheen=.2), 120, .3, (1, 1, .4), .004), under=mat("under", "#e9e4da", .6),
                     beak=mat("beak", "#15161a", .28, coat=.3), stripe=mat("stripe", "#e58a5c", .3, coat=.3), eye=mat("eye", "#3a1c0c", .03, coat=1.),
                     foot=noise_bump(mat("foot", "#22211f", .5, coat=.15), 60, .6, dist=.004), sole=mat("sole", "#22211f", .5), claw=mat("claw", "#0a0a0a", .3))
    return _mesh


class Penguin:
    def __init__(self, seed=0, scale=1., detail=True):
        M = materials()
        self.seed, self.r = seed, random.Random(seed)
        self.root = empty()
        self.root.scale = (scale,) * 3
        self.body = empty(self.root)
        X, Y, Z, A = _surface()
        self.base = np.stack([X, Y, Z], -1).reshape(-1, 3)
        f = [(j * SEG + i, j * SEG + (i + 1) % SEG, (j + 1) * SEG + (i + 1) % SEG, (j + 1) * SEG + i) for j in range(ROWS - 1) for i in range(SEG)]
        self.skin = shape(self.base, f, M["feathers"], self.body)
        layer = self.skin.data.color_attributes.new("paint", "FLOAT_COLOR", "POINT")
        c = _paint(Z, A).reshape(-1, 3)
        layer.data.foreach_set("color", np.concatenate([c, np.ones((len(c), 1))], 1).astype(np.float32).ravel())
        self.w = _smooth(.74, .93, self.base[:, 2])
        self.head = empty(self.body, NECK)
        self.upper, self.lower = (shape(*_beak(u), M["beak"], self.head, (0, -.088, .18)) for u in (True, False))
        for s in (-1, 1):  # the orange stripe on the lower beak
            tube([(s * .0135, -.012, -.006), (s * .0115, -.045, -.0085), (s * .007, -.085, -.016)], .0042, M["stripe"], self.lower)
            ball(.0125, M["eye"], (s * .0655, -.052, .197), self.head)
        v, f = _blade()
        self.arms = []
        for s in (-1, 1):
            o = shape(v, f, M["black"], self.body, (s * .158, .0, .70))
            self.arms.append(o)
        self.feet = []
        for s in (-1, 1):
            g = empty(self.root, (s * .085, -.05, 0))
            pad = ball(.05, M["foot"], (0, 0, .024), g, (.95, 1.15, .5))
            for a in (-.38, 0, .38):
                t = ball(.021, M["foot"], (math.sin(a) * .062, -math.cos(a) * .072, .018), g, (.95, 2.5, .8), 14)
                t.rotation_euler.z = a
                c = ball(.008, M["claw"], (math.sin(a) * .105, -math.cos(a) * .128, .014), g, (.8, 2.2, .8), 8)
                c.rotation_euler.z = a
            self.feet.append(g)
        tail = ball(.06, M["black"], (0, .15, .07), self.body, (.8, 1.9, .22), 16)
        tail.rotation_euler.x = -.5
        self.pad = pad

    def pose(self, t, at=(0, 0, 0), turn=0., yaw=None, pitch=None, lean=0., roll=0., arms=.12, flap=0., mouth=0., walk=0., swim=0., puff=0., tilt=0.):
        """turn is the way it faces; yaw, pitch and tilt move the head; walk is 0 to 1; swim lays it flat in the water."""
        n = self.seed * 1.7
        if yaw is None:
            yaw = .35 * math.sin(t * .7 + n) + .2 * math.sin(t * 1.9 + n * 2)
        if pitch is None:
            pitch = .05 * math.sin(t * 1.1 + n)
        step = math.sin(t * 8.2 + n)
        self.root.location = at
        self.root.rotation_euler = (0, 0, turn)
        b = self.body
        b.location = (0, 0, .012 * abs(step) * walk)
        b.rotation_euler = (lean, roll + .11 * step * walk, .08 * step * walk)
        for s, f in zip((-1, 1), self.feet):
            up = max(0, s * step) * walk
            f.location.z, f.location.y, f.rotation_euler.x = .05 * up, -.05 - .05 * s * math.cos(t * 8.2 + n) * walk, .5 * up
        q = Euler((-pitch, tilt, yaw)).to_quaternion()
        self.head.rotation_euler = q.to_euler()
        # the skin follows the head smoothly along the neck
        v, w = self.base.copy(), self.w[:, None]
        breathe = 1 + (.008 * math.sin(t * 1.9 + n) + .05 * puff) * np.exp(-((v[:, 2] - .45) / .22) ** 2)
        v[:, :2] *= breathe[:, None]
        R = np.array(q.to_matrix())
        p = v - np.array(NECK)
        v = np.array(NECK) + p * (1 - w) + (p @ R.T) * w
        self.skin.data.vertices.foreach_set("co", v.astype(np.float32).ravel())
        self.skin.data.update()
        for o, open_ in ((self.lower, .42), (self.upper, -.1)):  # swimming, the beak points the way it goes
            o.location = (0, mix(-.088, -.058, swim), mix(.18, .245, swim))
            o.rotation_euler.x = open_ * mouth - .8 * swim
        for s, o in zip((-1, 1), self.arms):
            k = arms + .5 * flap * (1 + math.sin(t * 14 + n)) + .03 * math.sin(t * 1.9 + n)
            o.rotation_euler = (.1, -s * k, s * 1.1 * ss(.2, .9, k))
        return self


def crowd(n, seed=7):
    """Many penguins that share one body each way, so a huddle costs little to draw. Returns (root, random numbers)."""
    r, out = random.Random(seed), []
    kinds = []
    for k in range(4):
        p = Penguin(50 + k)
        p.pose(k * 1.3, yaw=(-.5, .3, .0, .6)[k], pitch=(-.35, -.1, .2, -.5)[k], arms=.05)
        kinds.append(p)
    for i in range(n):
        src = kinds[i % 4]
        m = {}
        for o in [src.root, *src.root.children_recursive]:
            c = bpy.data.objects.new("crowd", o.data)
            bpy.context.scene.collection.objects.link(c)
            m[o] = c
            if o.parent in m:
                c.parent = m[o.parent]
            c.location, c.rotation_euler, c.scale = o.location, o.rotation_euler, o.scale
        out.append((m[src.root], [r.random() for _ in range(6)]))
    for p in kinds:
        show(p.root, False)
        for o in [p.root, *p.root.children_recursive]:
            o.hide_render = True
    return out
