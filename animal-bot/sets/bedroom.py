"""The sets of the penguin story: a bedroom that slowly turns into Antarctica, the pool under it, the deep sea and the ice."""
from lib import *
from penguin import Penguin, crowd
import penguin as P

HOLE = (.95, -.75, .62)  # x, y and radius of the hole in the floor


def fog(m, color, dist, caustics=0., lift=0.):
    """Makes a material look as if it is under water: far things fade into the water, and light dances on them."""
    m = m.copy()
    nt = m.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    src = out.inputs["Surface"].links[0].from_socket
    if caustics:
        g, vo, ramp, em, ad = (nt.nodes.new("ShaderNode" + k) for k in ("NewGeometry", "TexVoronoi", "ValToRGB", "Emission", "AddShader"))
        vo.voronoi_dimensions, vo.feature = "3D", "F1"
        vo.inputs["Scale"].default_value = 2.2
        ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = .42, .78
        mv = nt.nodes.new("ShaderNodeVectorMath")
        nt.links.new(g.outputs["Position"], mv.inputs[0])
        nt.links.new(mv.outputs[0], vo.inputs["Vector"])
        nt.links.new(vo.outputs["Distance"], ramp.inputs[0])
        mul, sep, up = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeMath")
        mul.operation, up.operation = "MULTIPLY", "MULTIPLY_ADD"
        nt.links.new(g.outputs["Normal"], sep.inputs[0])
        nt.links.new(sep.outputs["Z"], up.inputs[0])
        up.inputs[1].default_value, up.inputs[2].default_value, up.use_clamp = .7, .3, True
        nt.links.new(ramp.outputs["Color"], mul.inputs[0])
        nt.links.new(up.outputs[0], mul.inputs[1])
        st = nt.nodes.new("ShaderNodeMath")
        st.operation = "MULTIPLY"
        st.inputs[1].default_value = caustics
        nt.links.new(mul.outputs[0], st.inputs[0])
        em.inputs["Color"].default_value = rgb("#bdf3ff")
        nt.links.new(st.outputs[0], em.inputs["Strength"])
        nt.links.new(src, ad.inputs[0])
        nt.links.new(em.outputs[0], ad.inputs[1])
        src = ad.outputs[0]
        m["caustics"] = mv.name
    cam, ex, mx, em = (nt.nodes.new("ShaderNode" + k) for k in ("CameraData", "Math", "MixShader", "Emission"))
    ex.operation = "MULTIPLY_ADD"
    ex.inputs[1].default_value, ex.inputs[2].default_value, ex.use_clamp = 1 / dist, lift, True
    em.inputs["Color"].default_value = rgb(color)
    nt.links.new(cam.outputs["View Distance"], ex.inputs[0])
    nt.links.new(ex.outputs[0], mx.inputs[0])
    nt.links.new(src, mx.inputs[1])
    nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    return m


def outside():
    """The view from the window: a soft garden under a blue sky."""
    w, h = 256, 384
    y, x = np.mgrid[0:h, 0:w] / np.array([h, w]).reshape(2, 1, 1)
    sky = np.array([.25, .5, .95]) * (1 - y[..., None] * .0) + np.array([.55, .35, .05]) * (1 - y)[..., None]
    rng, img = np.random.default_rng(3), sky
    for i in range(900):
        cx, cy, r = rng.random(), rng.random() ** 1.5 * .52, .012 + .03 * rng.random()
        k = np.clip(1.4 - np.hypot((x - cx), (y - cy) * 1.5) / r, 0, 1)[..., None] * .85
        img = img * (1 - k) + np.array([.07, .16, .04]) * (.5 + 1.4 * rng.random()) * k
    im = bpy.data.images.new("garden", w, h, float_buffer=True)
    im.pixels.foreach_set(np.concatenate([img, np.ones((h, w, 1))], 2).astype(np.float32).ravel())
    m = mat("garden", "#000000", 1)
    nt = m.node_tree
    t, c, a, b = (nt.nodes.new("ShaderNode" + k) for k in ("TexImage", "TexCoord", "SeparateXYZ", "CombineXYZ"))
    t.image = im
    nt.links.new(c.outputs["Generated"], a.inputs[0])
    nt.links.new(a.outputs["X"], b.inputs["X"])
    nt.links.new(a.outputs["Z"], b.inputs["Y"])
    nt.links.new(b.outputs[0], t.inputs["Vector"])
    nt.links.new(t.outputs["Color"], bsdf(m).inputs["Emission Color"])
    bsdf(m).inputs["Emission Strength"].default_value = 2.2
    return m


def sheet(n, size, height, m, parent=None, at=(0, 0, 0), keep=None, depth=.5):
    """A bumpy surface. keep(x, y) says which parts of it exist."""
    k = np.linspace(-size / 2, size / 2, n)
    v = [(x, y, height(x, y)) for y in k for x in k]
    f = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(n - 1) for i in range(n - 1)
         if keep is None or keep(k[i] + size / n / 2, k[j] + size / n / 2)]
    return shape(v, f, m, parent, at)


def bumps(x, y, s=0):
    return (math.sin(x * 2.1 + s) * math.sin(y * 1.7 + 1 + s) * .5 + math.sin(x * 4.7 + y * 3.1 + s) * .22 + math.sin(y * 7.3 - x * 5.9) * .1
            + math.sin(x * 13 + y * 4) * math.sin(y * 12 - x * 3) * .05)


def a_fish(m, fin, parent=None, at=(0, 0, 0), rot=(0, 0, 0), s=1.):
    """A silver fish, .3 long, hanging nose up."""
    g = empty(parent, at, rot)
    v, seg = [], 18
    for i in range(24):
        k = i / 23
        r = .036 * math.sin(PI * min(1, k * .93 + .05)) ** .8 * (1 - .35 * k) + .002
        v += [(r * .55 * math.cos(2 * PI * j / seg), r * math.sin(2 * PI * j / seg), -.27 * k) for j in range(seg)]
    shape(v, [(a * seg + b, a * seg + (b + 1) % seg, (a + 1) * seg + (b + 1) % seg, (a + 1) * seg + b) for a in range(23) for b in range(seg)], m, g)
    shape([(0, 0, -.25), (.002, .05, -.335), (0, 0, -.30), (-.002, -.05, -.335)], [(0, 1, 2), (0, 2, 3)], fin, g, smooth=False)
    shape([(0, .025, -.09), (0, .062, -.13), (0, .025, -.17)], [(0, 1, 2)], fin, g, smooth=False)
    for sx in (-1, 1):
        ball(.0062, P.materials()["eye"], (sx * .0125, .006, -.032), g)
    g.scale = (s,) * 3
    return g


class Set:
    def __init__(self, cue, look):
        self.cue, self.roots = cue, {}
        for name, x in (("room", 0), ("pool", 30), ("deep", 60), ("ice", 120)):
            self.roots[name] = empty(None, (x, 0, 0))
        self.room(look)
        self.pool()
        self.deep()
        self.ice()

    # ---------------------------------------------------------------- the bedroom
    def room(self, look):
        R = self.roots["room"]
        wall, trim = photo("wall", "Plaster001", .5, "#efe3cc", bump=.35), mat("trim", "#f4efe4", .5)
        self.wallm = wall
        wood = photo("wood", "WoodFloor051", .55, "#ffe9cf", .75)
        hx, hy, hr = HOLE
        inside = lambda x, y: math.hypot(x - hx, y - hy) < hr  # noqa: E731
        floor = lambda x, y: 0.  # noqa: E731
        self.floor = sheet(230, 8, floor, wood, R, (0, 0, 0), lambda x, y: not inside(x, y))
        self.lid = sheet(230, 8, floor, wood, R, (0, 0, 0), inside)
        sill = .55
        # the back wall with two arched windows
        cv = bpy.data.curves.new("wall", "CURVE")
        cv.dimensions, cv.fill_mode, cv.extrude = "2D", "BOTH", .09

        def ring(pts):
            s = cv.splines.new("POLY")
            s.points.add(len(pts) - 1)
            for p, q in zip(s.points, pts):
                p.co = (*q, 0, 1)
            s.use_cyclic_u = True
        ring([(-2.3, 0), (2.3, 0), (2.3, 3), (-2.3, 3)])
        arch = lambda cx, w, top: [(cx - w, sill), (cx + w, sill)] + [(cx + w * math.cos(a), top + w * math.sin(a)) for a in np.linspace(0, PI, 22)]  # noqa: E731
        self.glass = []
        for cx in (-.95, .95):
            ring(arch(cx, .48, 1.85))
        add(bpy.data.objects.new("wall", cv), R, (0, 2.5, 0), (PI / 2, 0, 0), wall)
        garden = outside()
        self.garden = garden
        iron = mat("iron", "#23211f", .4, .6)
        for cx in (-.95, .95):
            shape([(-.9, 0, 0), (.9, 0, 0), (.9, 0, 2.4), (-.9, 0, 2.4)], [(0, 1, 2, 3)], garden, R, (cx, 3.1, .3))
            box(1.1, .3, .05, trim, (cx, 2.42, sill - .02), R)
            for dx in (-.16, .16):
                box(.02, .03, 1.75, iron, (cx + dx, 2.5, sill + .87), R, bevel=0)
            for dz in (.35, .7, 1.05, 1.4):
                box(.96, .03, .02, iron, (cx, 2.5, sill + dz), R, bevel=0)
            tube([(cx + .47 * math.cos(a), 2.5, 1.85 + .47 * math.sin(a)) for a in np.linspace(0, PI, 14)], .018, iron, R)
        for x in (-2.3, 2.3):
            box(.1, 5.4, 3, wall, (x, 0, 1.5), R, bevel=0)
        box(4.8, 5.4, .1, mat("ceiling", "#f6f0e4", .9), (0, 0, 3.02), R, bevel=0)
        for y, w in ((2.39, 4.5),):
            box(w, .03, .12, trim, (0, y, .06), R)
        for x in (-2.235, 2.235):
            box(.03, 5.2, .12, trim, (x, 0, .06), R)
        # things you would find in a bedroom
        sage, oak = mat("sage", "#8fae94", .5), photo("oak", "WoodFloor051", .8, "#d9a877", .8)
        d = empty(R, (-2.22, .5, 0))
        box(.06, .95, 2.1, sage, (0, 0, 1.05), d)
        for z, h in ((.55, .7), (1.5, .8)):
            box(.03, .7, h, mat("sage2", "#7f9e85", .5), (.03, 0, z), d, bevel=.02)
        ball(.035, mat("brass", "#c99a3f", .25, 1), (.09, -.38, 1.0), d)
        self.decor = [d]
        for (y, z, c) in ((-.75, 1.6, "#d98b5f"), (-1.35, 1.75, "#6f8fa8")):
            g = empty(R, (-2.23, y, z))
            box(.04, .42, .55, oak, (0, 0, 0), g)
            box(.045, .34, .47, mat("paper", "#f5efe2", .8), (.003, 0, 0), g, bevel=0)
            ball(.1, mat("art", c, .8), (.02, 0, -.03), g, (.1, 1, 1.3))
            self.decor.append(g)
        self.bed = self.make_bed(R, oak)
        self.rug = lathe([(.001, .012), (.5, .014), (.52, .006)], noise_bump(mat("rug", "#d4683f", .95, sheen=.5), 130, .8, dist=.01), 48, R, (0, .2, .001))
        self.rug.scale = (1.5, 1.1, 1)
        st = empty(R, (-1.15, 2.05, 0))
        box(.42, .36, .5, oak, (0, 0, .25), st)
        lathe([(.05, 0), (.09, .03), (.05, .1), (.02, .2)], mat("pot", "#7a9c86", .3), 24, st, (0, 0, .5))
        self.shade_m = mat("shade", "#ffe6bd", .9, emit=1.2, emit_color="#ffc680")
        lathe([(.16, 0), (.1, .2)], self.shade_m, 30, st, (0, 0, .68))
        self.stand = st
        # a plant
        pl = empty(R, (1.95, 2.1, 0))
        lathe([(.001, 0), (.13, 0), (.17, .28), (.15, .28), (.14, .22), (.001, .22)], mat("clay", "#e9e2d6", .6), 30, pl)
        leaf, rr = mat("leaf", "#2f6b35", .45, sheen=.1), random.Random(5)
        for i in range(26):
            a, e, n = rr.random() * 6.28, .5 + rr.random() * .9, 9
            L, v = .45 + .4 * rr.random(), []
            for j in range(n):
                k = j / (n - 1)
                r, z = L * k * math.cos(e) * (.5 + .7 * k), .25 + L * 1.5 * math.sin(e) * (k - .35 * k * k)
                w = .05 * math.sin(PI * min(1, k * .95 + .03))
                v += [(r * math.cos(a) - w * math.sin(a), r * math.sin(a) + w * math.cos(a), z), (r * math.cos(a) + w * math.sin(a), r * math.sin(a) - w * math.cos(a), z)]
            shape(v, [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(n - 1)], leaf, pl)
        self.plant = pl
        # the hanging lamp
        self.lamp = empty(R, (0, .75, 2.97))
        tube([(0, 0, 0), (0, 0, -.72)], .006, iron, self.lamp)
        lathe([(.02, -.7), (.05, -.74), (.19, -.86), (.185, -.86), (.04, -.75)], mat("black", "#1d1f22", .35, .4), 36, self.lamp)
        self.bulb_m = mat("bulb", "#fff1d0", .4, emit=6, emit_color="#ffd9a0")
        ball(.05, self.bulb_m, (0, 0, -.83), self.lamp)
        self.lampl = light("POINT", (0, 0, -.95), energy=20, color="#ffcf95", size=.08, parent=self.lamp)
        # freezer panels, which fly in and cover the walls
        steel = mat("steel", "#dfe9ee", .32, .15, coat=.3)
        self.steel = steel
        self.panels = []
        def panel(w, pos, rot, frm):
            g = empty(R, pos, rot)
            box(w - .012, .07, 2.96, steel, (0, 0, 1.48), g, bevel=.012)
            for i in range(4):
                box(w * .12, .012, 2.9, mat("rib", "#cfdde4", .35, .15), ((i - 1.5) * w / 4, -.04, 1.48), g, bevel=.005)
            self.panels.append((g, Vector(pos), Vector(frm)))
        for i in range(6):
            panel(.86, (-2.2, -2.1 + .87 * i, 0), (0, 0, PI / 2), (-2.2, -2.1 + .87 * i, 3.4))
            panel(.86, (2.2, -2.1 + .87 * i, 0), (0, 0, -PI / 2), (2.2, -2.1 + .87 * i, 3.4))
        for i, x in enumerate((-1.83, 0, 1.83)):
            panel(.88 if i == 1 else .72, (x, 2.43, 0), (0, 0, 0), (x, 2.43, 3.4))
        self.frost = mat("frost", "#eef8ff", .6, sub=.0)
        ac = empty(R, (0, 2.3, 2.45))
        box(.95, .26, .42, mat("acbody", "#f3f6f8", .35), (0, 0, 0), ac, bevel=.04)
        for i in range(6):
            box(.85, .02, .018, mat("slot", "#55636e", .5), (0, -.135, -.12 + i * .045), ac, bevel=0)
        self.acled = mat("led", "#36d6ff", .3, emit=8)
        box(.1, .01, .03, self.acled, (.35, -.136, .16), ac, bevel=0)
        self.ac = ac
        ice = noise_bump(mat("ice", "#cfeaf7", .12, sub=.3, coat=.6), 12, .4)
        rr = random.Random(9)
        self.icicles = empty(R)
        for i in range(16):
            L = .1 + .28 * rr.random()
            lathe([(.001, -L), (.008, -L * .6), (.02, 0)], ice, 10, self.icicles, (-.42 + .84 * i / 15, 2.2, 2.26))
        # cold mist falling out of the machine
        mist = mat("mist", "#eaf6ff", 1, alpha=.05)
        puff = ball(.2, mist, (0, 0, -9), R, seg=12)
        self.mist = cloud(14, puff, 3)
        for o, _ in self.mist:
            o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
        # snow
        snow = photo("snow", "Snow010A", .9, "#f6fbff", bump=1.)
        bsdf(snow).inputs["Subsurface Weight"].default_value = .15
        self.snowm = snow
        hs = lambda x, y: .085 + .05 * bumps(x, y) + .10 * ss(1.5, 2.3, abs(x)) + .12 * ss(1.5, 2.5, y) - .03 * ss(.9, .0, math.hypot(x, y - .2)) * 1.5  # noqa: E731
        raw = hs
        hs = lambda x, y: mix(.1, raw(x, y), ss(hr, hr + .45, math.hypot(x - hx, y - hy)))  # noqa: E731
        self.hs = hs
        self.snow = sheet(230, 8, hs, snow, R, keep=lambda x, y: math.hypot(x - hx, y - hy) > hr)
        self.snowlid = sheet(230, 8, hs, snow, R, keep=lambda x, y: math.hypot(x - hx, y - hy) <= hr)
        flake = ball(.009, mat("flake", "#ffffff", .8, emit=.25), (0, 0, -9), R, seg=6)
        self.flakes = cloud(330, flake, 2)
        # the pool, seen from above
        self.hole = empty(R, (hx, hy, 0))
        lathe([(hr + .01, .12), (hr - .02, .1), (hr - .03, -.9)], noise_bump(mat("icewall", "#a9dcf0", .2, sub=.2, coat=.5), 9, .7, dist=.03), 64, self.hole)
        self.lip = lathe([(hr + .1, .09), (hr + .05, .128), (hr, .125), (hr - .03, .09), (hr - .03, .0)], snow, 64, self.hole)
        self.water = mat("water", "#06384f", .04, coat=.6)
        noise_bump(self.water, 5, .5, dist=.03)
        lathe([(hr, 0), (.3, 0), (.0001, 0)], self.water, 48, self.hole, (0, 0, -.12))
        # mould spores, the filter and its green light
        sp, seg = mat("spore", "#6f8f2f", .8, emit=.35, emit_color="#9cc53a"), 10
        b = ball(.011, sp, (0, 0, -9), R, seg=seg)
        rr = random.Random(2)
        v, f = [], []
        for i in range(40):  # short hairs make it look alive
            a, z = rr.random() * 6.28, rr.random() * 2 - 1
            n = Vector((math.cos(a) * math.sqrt(1 - z * z), math.sin(a) * math.sqrt(1 - z * z), z))
            s = n.orthogonal().normalized() * .0016
            k = len(v)
            v += [n * .01 + s, n * .01 - s, n * .0175]
            f.append((k, k + 1, k + 2))
        sh = shape([tuple(p.co) for p in b.data.vertices] + v, [tuple(p.vertices) for p in b.data.polygons] + [tuple(q + len(b.data.vertices) for q in t) for t in f], sp, R, (0, 0, -9))
        b.hide_render = True
        self.spores = cloud(110, sh, 4)
        g = empty(R, (-1.2, 2.25, 1.55))
        box(.72, .26, .72, mat("fbody", "#e8eef1", .3, .2), (0, 0, 0), g, bevel=.05)
        lathe([(.29, .0), (.29, .05), (.26, .05), (.25, .0)], mat("fring", "#22c8ff", .3, emit=3.5), 48, g, (0, -.135, 0), (PI / 2, 0, 0))
        self.fan = empty(g, (0, -.14, 0))
        for i in range(7):
            o = box(.23, .01, .09, mat("blade", "#39434b", .4, .5), (0, 0, 0), None, bevel=.004)
            h = empty(self.fan, rot=(0, i * 2 * PI / 7, 0))
            o.parent, o.location, o.rotation_euler = h, (.125, 0, 0), (.6, 0, 0)
        ball(.04, steel, (0, -.01, 0), self.fan)
        self.filter = g
        # breakfast
        self.fishm, fin = mat("fish", "#a9bccb", .22, .75, coat=.5), mat("fin", "#5d7483", .4, .3)
        nt = self.fishm.node_tree  # dark back, silver belly
        c, sx, rp = (nt.nodes.new("ShaderNode" + k) for k in ("TexCoord", "SeparateXYZ", "ValToRGB"))
        nt.links.new(c.outputs["Object"], sx.inputs[0])
        mp = nt.nodes.new("ShaderNodeMapRange")
        mp.inputs[1].default_value, mp.inputs[2].default_value = -.03, .03
        nt.links.new(sx.outputs["Y"], mp.inputs[0])
        nt.links.new(mp.outputs[0], rp.inputs[0])
        rp.color_ramp.elements[0].color, rp.color_ramp.elements[1].color = rgb("#e6edf2"), rgb("#33506a")
        rp.color_ramp.elements[0].position, rp.color_ramp.elements[1].position = .45, .7
        nt.links.new(rp.outputs[0], bsdf(self.fishm).inputs["Base Color"])
        self.hang = empty(R)
        tube([(0, 0, 0), (0, 0, 2.)], .0025, iron, self.hang)
        self.hfish = a_fish(self.fishm, fin, self.hang, rot=(0, 0, PI / 2), s=1.)
        self.pill = empty(R)
        for z, c in ((.011, "#ff5a4d"), (-.011, "#fff4df")):
            m = mat("pill", c, .15, coat=.8, emit=.2)
            ball(.0135, m, (0, 0, z), self.pill)
            lathe([(.0135, min(0, z)), (.0135, max(0, z))], m, 20, self.pill)
        zinc = noise_bump(mat("zinc", "#b9c3c9", .32, .9), 30, .1)
        bk = empty(R)
        lathe([(.001, .01), (.125, .01), (.13, .0), (.175, .3), (.185, .305), (.18, .315), (.17, .305), (.125, .02)], zinc, 48, bk)
        for z, r in ((.1, .147), (.22, .1645)):
            lathe([(r - .004, -.008), (r + .006, 0), (r - .004, .008)], zinc, 48, bk, (0, 0, z))
        tube([(-.18, 0, .29), (-.19, -.13, .32), (0, -.24, .25), (.19, -.13, .32), (.18, 0, .29)], .006, zinc, bk)
        rr = random.Random(12)
        for i in range(11):
            a = i * 2.4
            a_fish(self.fishm, fin, bk, (.1 * math.cos(a) * (i / 11) ** .5, .1 * math.sin(a) * (i / 11) ** .5, .19 + .05 * rr.random()), (PI + .45 * math.sin(a), -.45 * math.cos(a), rr.random() * 6), .95)
        self.bucket = bk
        # the artificial sun: a curved rail with a glowing disc
        self.rail = empty(R, (0, 2.3, .75))
        tube([(1.45 * math.cos(a), 0, 1.5 * math.sin(a)) for a in np.linspace(.12, PI - .12, 24)], .02, mat("railm", "#27333d", .4, .7), self.rail)
        self.sunm = mat("sun", "#ffb25e", .5, emit=14, emit_color="#ff9a3d")
        self.sundisc = empty(self.rail)
        lathe([(.0001, 0), (.17, 0), (.17, .03)], self.sunm, 40, self.sundisc, (0, -.05, 0), (PI / 2, 0, 0))
        lathe([(.17, -.01), (.2, .0), (.2, .07), (.17, .07)], mat("rim", "#27333d", .4, .7), 40, self.sundisc, (0, .01, 0), (PI / 2, 0, 0))
        self.sunl = light("POINT", (0, -.3, 0), energy=60, color="#ff9a4a", size=.15, parent=self.sundisc)
        pc = empty(R, (1.55, 2.28, 1.05))
        box(.42, .04, .3, mat("screen", "#0a1a24", .2, emit=1.1, emit_color="#1c7fae"), (0, 0, 0), pc, bevel=.01)
        for i in range(7):
            box(.03, .01, .04 + .15 * math.sin(PI * (i + .5) / 7), mat("bar", "#ffb25e", .4, emit=3), (-.15 + i * .05, -.025, -.1 + .075 * math.sin(PI * (i + .5) / 7)), pc, bevel=0)
        self.pc = pc
        # lights
        self.key = light("AREA", (-1.7, -3.4, 2.7), energy=130, color="#ffe9cf", size=1.8, parent=R)
        aim(self.key, (0, .5, .6))
        self.win = light("AREA", (.4, 2.38, 1.9), (-PI / 2 - .35, 0, 0), 60, "#dcecff", 2.4, 1.3, R)
        self.rim = light("AREA", (1.9, 1.6, 2.5), energy=50, color="#fff4e0", size=.8, parent=R)
        aim(self.rim, (0, .2, .7))
        # who lives here
        self.hero = Penguin(1)
        self.hero.root.parent = R
        self.friends = crowd(30, 5)
        for o, _ in self.friends:
            o.parent = R
        red = mat("sore", "#ff3b2e", .5, emit=1.2, emit_color="#ff2a1f")
        self.sores = []
        for g in self.hero.feet:
            self.sores.append(ball(.03, red, (.0, -.045, .038), g, (.8, 1., .35)))

    def make_bed(self, R, oak):
        g = empty(R, (1.15, 1.35, 0))
        box(1.25, 2.05, .2, oak, (0, 0, .25), g, bevel=.03)
        box(1.3, .08, 1.05, oak, (0, 1.03, .55), g, bevel=.04)
        for x in (-.55, .55):
            box(.07, .07, .2, oak, (x, -.95, .1), g)
        linen = noise_bump(mat("linen", "#f3eee3", .9, sheen=.3), 9, .35, dist=.03)
        box(1.2, 1.98, .24, linen, (0, 0, .46), g, bevel=.09)
        blanket = noise_bump(mat("blanket", "#6fa895", .9, sheen=.4), 60, .5, dist=.01)
        n, v = 46, []
        for j in range(n):
            for i in range(n):
                x, y = (i / (n - 1) - .5) * 1.42, (j / (n - 1)) * 1.42 - 1.06
                over = max(0, abs(x) - .6, -.98 - y)
                v.append((x - math.copysign(max(0, abs(x) - .64) * .6, x), max(y, -1.03), .625 + .012 * math.sin(x * 9 + y * 5) + .01 * math.sin(y * 14 - x * 6) - 3.2 * over))
        shape(v, [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(n - 1) for i in range(n - 1)], blanket, g)
        for x in (-.3, .3):
            p = ball(.3, linen, (x, .72, .68), g, (.95, .62, .36))
            p.rotation_euler.x = .25
        return g

    def room_update(self, t):
        c, q = self.cue, self.hero
        cold, snow = ss(0, 1.6, c("freezer", t)), ss(0, 3.2, c("snow", t))
        if c("reset", t) > 0:
            pass
        hx, hy, hr = HOLE
        # the room
        nb = c("nobed", t)
        fly = max(0, nb) ** 2
        for o, d, r in ((self.bed, (3.2, -3.5, 3.5), (1.2, .8, 2.5)), (self.stand, (-3, -3, 4), (2, 1, 1)), (self.plant, (3, -2, 4), (1, 2, 1)), (self.rug, (-2.5, -4, 3), (2, .5, 1))):
            base = o.get("home")
            if base is None:
                o["home"] = base = list(o.location)
            o.location = [b + k * fly * 1.6 for b, k in zip(base, d)]
            o.rotation_euler = [k * fly * 1.2 for k in r]
            show(o, nb < .9)
        carpet = 0 < c("carpet", t) and c("hole", t) < 0
        if carpet:
            show(self.rug, True)
            self.rug.location, self.rug.rotation_euler, self.rug.scale = (0, -.75, .1 + drop(c("carpet", t), 1, .25)), (0, 0, .1), (.62, .45, 1)
        for i, (g, home, frm) in enumerate(self.panels):
            k = ss(0, .32, c("freezer", t) - i * .05)
            g.location = frm.lerp(home, k)
            show(g, k > 0)
        for g in self.decor:
            show(g, c("freezer", t) < .5)
        show(self.ac, cold > 0)
        self.ac.location.z = 2.45 + drop(c("freezer", t) - .35, 1.2, .3)
        show(self.icicles, c("cool", t) > 0)
        for o, r in self.mist:
            k = (r[0] + t * (.22 + .1 * r[1])) % 1
            show(o, False)
            o.location = (-.45 + .9 * r[2] + .25 * math.sin(t + r[3] * 6) * k, 2.15 - .8 * k, 2.2 - 1.9 * k)
            o.scale = (.4 + 2.2 * k,) * 3
        # night and the artificial sun
        sun = c("sun", t)
        night = ss(0, .5, c("lamp", t))
        day = 1 - night
        arc = .25 + 2.55 * ss(.3, 4.8, sun)
        low = ss(0, .4, sun) * (1 - ss(4.6, 5.6, sun))
        show(self.rail, sun > 0)
        self.rail.location.z = .75
        show(self.pc, sun > 0)
        self.sundisc.location = (1.45 * math.cos(arc), 0, 1.5 * math.sin(arc))
        glow = low if sun < 5.6 else .0
        if c("friends", t) > 0:
            self.sundisc.location, glow = (1.45 * math.cos(2.9), 0, 1.5 * math.sin(2.9)), .45
        bsdf(self.sunm).inputs["Emission Strength"].default_value = .4 + 16 * glow
        self.sunl.data.energy = 110 * glow
        warm = (1 - cold)
        self.key.data.color = Vector(rgb("#ffe7c8")[:3]).lerp(Vector(rgb("#dcefff")[:3]), cold)
        self.key.data.energy = mix(13, 150, day) + 30 * (c("friends", t) > 0)
        if night:
            self.key.data.color = rgb("#7fa6ff")[:3]
        self.win.data.energy = mix(10, 70, day) * (1 if day else 1.5)
        self.win.data.color = rgb("#dcecff" if day > .5 else "#6f9bff")[:3]
        self.rim.data.energy = mix(16, 55, day)
        self.rim.data.color = rgb("#fff4e0" if day > .5 else "#86a8ff")[:3]
        bsdf(self.garden).inputs["Emission Strength"].default_value = mix(.05, 2.3, day)
        bsdf(self.shade_m).inputs["Emission Strength"].default_value = 1.2
        on = warm > .5 or (night > 0 and sun < 0)
        show(self.lamp, sun < .1)
        bsdf(self.bulb_m).inputs["Emission Strength"].default_value = (25 if night else 7) if on else 2
        self.lampl.data.energy = (38 if night else 14) if on else 3
        # the snow
        show(self.snow, snow > 0)
        opened = c("hole", t)
        down = ss(.45, .95, opened)
        self.snow.location.z = -.34 * (1 - snow)
        for o, z in ((self.snowlid, -.34 * (1 - snow)), (self.lid, 0)):
            show(o, opened < .95 and (o is self.lid or snow > 0))
            o.location.z = z - 2.5 * down
        show(self.hole, opened > .4)
        for i, (o, r) in enumerate(self.flakes):
            k = c("snow", t)
            z = 2.9 - ((r[2] * 2.8 + max(0, k) * (1.5 + .5 * r[3])) % 2.8)
            on = 0 < k < 6.2 and (k > (2.9 - z) / 1.8)
            show(o, on)
            o.location = (-2.1 + 4.2 * r[0] + .08 * math.sin(t * 2 + i), -2.6 + 4.9 * r[1] + .06 * math.sin(t * 1.7 + i * 2), z)
            o.scale = (.6 + .9 * r[4],) * 3
        # mould in the air, until the filter eats it
        s, fi = c("spores", t), c("filter", t)
        mouth = Vector((-1.2, 2.05, 1.55))
        for i, (o, r) in enumerate(self.spores):
            p = Vector((-1.5 + 3 * r[0] + .12 * math.sin(t * .8 + i), -1.1 + 2.3 * r[1] + .1 * math.sin(t * .7 + 2 * i), .4 + 1.5 * r[2] + .08 * math.sin(t * .9 + 3 * i)))
            if i % 3 == 0:
                p = p.lerp(Vector((.02, -.06, 1.0)), .75)  # a dense cloud round his head
            k = ss(0, .9, fi - .25 - 1.3 * r[3])
            a = k * 3 + r[4] * 6
            p = p.lerp(mouth, k) + Vector((math.cos(a), 0, math.sin(a))) * .3 * math.sin(PI * k)
            show(o, s > r[5] * .5 and k < .97)
            o.location, o.rotation_euler = p, (t * r[6], t * r[7], i)
            o.scale = ((.55 + .9 * r[6]) * (1 - .6 * k) * spring(s - r[5] * .5),) * 3
        show(self.filter, fi > 0)
        self.filter.location = (-1.2, 2.25, 1.55 + drop(fi, 1.6, .25))
        self.fan.rotation_euler.y = -max(0, fi) ** 1.3 * 9
        # breakfast
        fs, eat = c("fish", t), c("eat", t)
        show(self.hang, 0 < fs and eat < .55)
        pull = ss(0, .5, eat)
        self.hang.location = (.0 + .03 * math.sin(t * 2.3) * (1 - pull), mix(-.24, -.14, pull), mix(1.30, 1.16, pull) + 1.6 * (1 - ss(0, .55, fs)) + .01 * math.sin(t * 5) - .02)
        self.hang.rotation_euler.y = .10 * math.sin(t * 2.3) * (1 - pull)
        self.hfish.scale = (1, 1, 1 - .9 * ss(.15, .5, eat))
        pi = c("pill", t)
        show(self.pill, 0 < pi < .62)
        k = ss(0, .6, pi)
        self.pill.location = Vector((.16, -.5, 1.28)).lerp(self.hang.location + Vector((.0, .0, -.1)), k) + Vector((0, 0, .05 * math.sin(PI * k)))
        self.pill.rotation_euler, self.pill.scale = (t * 7, 1, 0), (1.25 - .5 * k,) * 3
        # the bucket
        b = c("bucket", t)
        re = c("reset", t)
        show(self.bucket, (b > 0 and c("onbed", t) < 0) or re > 0 or t < .0)
        self.bucket.location = (.42, -.25, drop(b, 1.4, .3) if re < 0 else .1)
        # the penguin
        x, y, z, turn = 0, .3, 0, 0
        o = dict(arms=.1, mouth=0, flap=0, walk=0, puff=0, yaw=None, pitch=None, lean=0, roll=0)
        z += (self.hs(0, .3) - .012 - .34 * (1 - snow)) * (snow > .5) if snow < 1 else self.hs(0, .3) - .012
        z = max(0, z)
        if 0 < c("onbed", t) < 1.49 and c("hot", t) < 0 and t < 5.73:
            x, y, z, turn = .95, 1.1, .6, -.25
            z += .05 * abs(math.sin(t * 5))
        w, h = c("wings", t), c("pant", t)
        out = c("cool", t) < 0
        if out and w > 0:
            o["arms"] = .1 + 1.05 * ss(0, .5, w)
            o["flap"] = .12
        if out and h > 0:
            o["mouth"] = (.65 + .25 * math.sin(t * 17)) * ss(0, .2, h)
            o["pitch"], o["yaw"], o["puff"] = .25, .15 * math.sin(t * .9), .5
        if out and nb > 0:
            o["mouth"], o["pitch"], o["yaw"], o["arms"] = .35, .1, mix(0, -.9, ss(0, .4, nb)) * (1 - ss(1.2, 2, nb)), .5
        if c("raw", t) > -3 and c("snow", t) < 0 and not out:
            lift = ss(-.9, -.3, c("raw", t))
            o["roll"] = .05 * math.sin(t * 5) * lift
        sore = ss(-1.9, -.1, c("raw", t)) * (1 - ss(.0, .8, c("healed", t)))
        for g in self.sores:
            show(g, sore > .02)
            g.scale = (.8 * sore, sore, .35 * sore)
        if 0 < c("snow", t) < 5:
            o["pitch"] = .35 * ss(0, .6, c("snow", t))
            o["arms"], o["flap"] = .5, .6 * (c("snow", t) > 1.4)
        if s > 0 and fi < 0:
            o["yaw"] = .3 * math.sin(t * 1.3)
        co = c("cough", t)
        if 0 < co < 2 and fi < 0:
            j = abs(math.sin(co * 7)) * math.exp(-co * .5)
            o["mouth"], o["pitch"], o["lean"] = .9 * j, -.35 * j, .13 * j
        if fi > 0 and fs < 0:
            o["yaw"], o["pitch"] = -2.1 * ss(.1, .6, fi) * .6, .15
            turn = -1.2 * ss(.1, .9, fi)
        if fs > 0 and eat < 1.2:
            o["yaw"], o["pitch"], o["mouth"] = .04 * math.sin(t * 2), .28 * ss(0, .5, fs), .8 * ss(-.15, .1, eat) * (1 - ss(.5, .7, eat)) + .12 * (fs < 1)
            if eat > .55:
                o["pitch"] = .45 * (1 - ss(.8, 1.2, eat))
        if c("bored", t) > 0 and c("dive", t) < 0:
            o["yaw"], o["pitch"], o["tilt"] = .9 * math.sin(c("bored", t) * 1.6), -.1, .25
        if carpet:
            o["pitch"], o["yaw"] = -.55 * ss(.1, .4, c("carpet", t)), 0
        if opened > 0 and c("lamp", t) < 0:
            turn, o["yaw"], o["pitch"] = .5, .55, -.35
            x, y = -.25, .1
            if opened > 1.25:  # jumps in
                k = cl((opened - 1.25) / .65)
                x, y, z = mix(-.25, hx, k), mix(.1, hy, k), z + .55 * math.sin(PI * k * .9) - 1.2 * ss(.75, 1, k)
                o["lean"], o["arms"] = 1.3 * k, .9
                show(self.hero.root, k < 1)
        else:
            show(self.hero.root, True)
            for g in self.sores:
                show(g, sore > .02)
        if night > 0 and sun < 0:
            o["pitch"], o["yaw"], turn = .62, .0, PI * .86
            turn, o["yaw"], o["pitch"] = .25, -.5, .75
            turn = 2.3 if t < self.cue.time("polarnight") else .25
            if t < self.cue.time("polarnight"):
                o["yaw"], o["pitch"] = .6, .45
        if sun > 0 and c("lonely", t) < 0:
            turn, o["yaw"], o["pitch"] = 2.5, .5 - .9 * ss(.5, 4.5, sun), .25
        ln = c("lonely", t)
        if ln > 0 and c("friends", t) < 0:
            x, y, turn = -1.72, .95, .95
            z = self.hs(x, y) - .03
            o.update(roll=.0, lean=.0, yaw=.15, pitch=-.45, arms=.05)
            o["roll"] = .17
        fr = c("friends", t)
        for i, (g, r) in enumerate(self.friends):
            ring = 0 if i < 6 else 1 if i < 17 else 2
            n0, n = ((0, 6), (6, 11), (17, 13))[ring]
            a = (i - n0 + .5) / n * 2 * PI - PI / 2 if not ring else -PI / 2 + .62 + (i - n0 + .5) / n * (2 * PI - 1.24)
            R0 = (.46, .86, 1.26)[ring]
            if i in (0, 5):
                a += (-.0 if i else .0) + (.45 if i == 0 else -.45)
            px, py = R0 * math.cos(a) * 1.05 + .04 * (r[0] - .5), .55 + R0 * math.sin(a) + .05 * (r[1] - .5)
            if math.hypot(px - hx, py - hy) < hr + .2:  # nobody stands in the water
                k = (hr + .23) / max(.01, math.hypot(px - hx, py - hy))
                px, py = hx + (px - hx) * k - .25, hy + (py - hy) * k + .12
            k = fr - .05 * i
            show(g, k > 0)
            g.location = (px, py, self.hs(px, py) - .015 + drop(k, 1.2, .28))
            face = math.atan2(.55 - py, 0 - px) + PI / 2
            if c("happy", t) > 0 and i % 3 == 0 and ring:
                face += .8
            g.rotation_euler = (.03 * math.sin(t * 1.3 + i), .05 * math.sin(t * 1.9 + i * 1.3), face + .1 * math.sin(t * .6 + i))
            g.scale = (.96 + .07 * r[3],) * 3
        if fr > 0:
            x, y, z = 0, .5, self.hs(0, .5)
            o["yaw"], o["pitch"] = .5 * math.sin(t * .8), .1
            o["arms"] = .1
            if c("happy", t) > 0:
                o["pitch"], o["mouth"], o["flap"] = .3, .25 + .2 * math.sin(t * 9), .3
        if re > 0:
            for g, _ in self.friends:
                show(g, False)
            x, y, turn = -.15, .35, -.35
            o.update(yaw=-.35, pitch=-.4, arms=.1, flap=0, mouth=0)
            z = self.hs(0, .3)
        q.pose(t, (x, y, z), turn, **o)

    # ---------------------------------------------------------------- the kitchen under the bedroom, full of water
    def pool(self):
        R = self.roots["pool"]
        W, D = "#1f8fae", 7.
        f = lambda m, c=.9: fog(m, W, D, c, .04)  # noqa: E731
        self.wet = [f(photo("ptile", "Tiles101", .7, "#e9fbf6", .8), .8)]
        tile = self.wet[0]
        box(5, 6, .1, tile, (0, 0, -.05), R, bevel=0)
        box(5, .1, 4, tile, (0, 2.4, 2), R, bevel=0)
        for x in (-2.3, 2.3):
            box(.1, 6, 4, tile, (x, 0, 2), R, bevel=0)
        cab, top, st = f(mat("cab", "#e8b04a", .5)), f(mat("top", "#f2ede4", .4)), f(mat("steelw", "#c6d2d8", .3, .5), .6)
        dark = f(mat("darkw", "#20282e", .3), .2)
        for i, x in enumerate((-1.75, -1.0, .5, 1.25)):
            box(.72, .6, .85, cab, (x, 2.0, .425), R)
            box(.6, .02, .6, f(mat("door", "#d99f3b", .5)), (x, 1.69, .42), R)
            box(.18, .03, .02, st, (x, 1.67, .66), R)
        box(1.55, .64, .05, top, (-1.4, 2.0, .88), R)
        box(1.55, .64, .05, top, (.9, 2.0, .88), R)
        box(.74, .62, .9, st, (-.25, 2.0, .45), R)  # the cooker
        box(.56, .02, .4, dark, (-.25, 1.68, .42), R)
        for x in (-.42, -.08):
            for y in (1.86, 2.14):
                lathe([(.001, 0), (.1, 0), (.1, .02), (.001, .02)], dark, 24, R, (x, y, .9))
        lathe([(.001, 0), (.13, 0), (.14, .16), (.13, .16), (.12, .02), (.001, .02)], f(mat("pan", "#d2452f", .3)), 30, R, (-.42, 1.86, .925))
        for x in (-1.5, 1.0):
            box(1.3, .35, .6, cab, (x, 2.17, 1.95), R)
            box(.02, .01, .5, dark, (x, 1.99, 1.95), R, bevel=0)
        fr = empty(R, (1.95, 1.95, 0), (0, 0, 0))
        box(.72, .7, 1.85, st, (0, 0, .93), fr, bevel=.05)
        box(.7, .02, .01, dark, (0, -.355, 1.2), fr, bevel=0)
        box(.03, .05, .4, dark, (-.26, -.38, 1.45), fr)
        self.chair = empty(R, (-1.3, .6, .0))
        wd = f(mat("chairw", "#b06a3c", .6))
        box(.42, .42, .04, wd, (0, 0, .45), self.chair)
        box(.42, .04, .4, wd, (0, .2, .72), self.chair)
        for x in (-.18, .18):
            for y in (-.18, .18):
                box(.035, .035, .45, wd, (x, y, .22), self.chair, bevel=.004)
        # the surface seen from below, with the round hole full of light
        surf = mat("surf", "#0f6f8a", .1, emit=.55, emit_color="#7fe0ef")
        self.surf = f(noise_bump(surf, 3, 1., dist=.2), 1.6)
        sheet(60, 6, lambda x, y: .03 * bumps(x * 2, y * 2), self.surf, R, (0, 0, 2.75))
        hm = mat("holel", "#ffffff", .5, emit=9, emit_color="#eafcff")
        lathe([(.0001, 0), (.6, 0)], hm, 40, R, (.55, .1, 2.68))
        light("SPOT", (.55, .1, 2.66), energy=420, color="#e8fbff", size=.3, parent=R).data.spot_size = 1.5
        light("AREA", (0, 0, 2.6), energy=90, color="#a9efff", size=4, parent=R)
        aimed = light("AREA", (-1, -3.5, 2), energy=60, color="#c8f4ff", size=2, parent=R)
        aimed.rotation_euler = (1.2, 0, -.3)
        ray = mat("ray", "#ffffff", 1, alpha=.0)
        nt = ray.node_tree
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        tr, em, ad = (nt.nodes.new("ShaderNode" + k) for k in ("BsdfTransparent", "Emission", "AddShader"))
        em.inputs[0].default_value, em.inputs[1].default_value = rgb("#c9f7ff"), .035
        nt.links.new(tr.outputs[0], ad.inputs[0])
        nt.links.new(em.outputs[0], ad.inputs[1])
        nt.links.new(ad.outputs[0], out.inputs["Surface"])
        self.raym = ray
        self.rays = [lathe([(.05 + .05 * i, 0), (.35 + .16 * i, -2.7)], ray, 24, R, (.55, .1, 2.68)) for i in range(4)]
        self.swimmer = self.wet_penguin(W, D, .35)
        self.swimmer.root.parent = R
        bub = ball(.014, f(mat("bubble", "#e8fdff", .05, coat=1, emit=.35), 0), (0, 0, -9), R, seg=10)
        self.bubbles = cloud(70, bub, 6)

    def wet_penguin(self, color, dist, ca):
        keep = dict(P.materials())
        for k, m in keep.items():
            P._mesh[k] = fog(m, color, dist, ca, .02)
        p = Penguin(3)
        P._mesh.update(keep)
        return p

    @staticmethod
    def swimmer_at(path, t):
        a, b = Vector(path(t)), Vector(path(t + .03))
        return a, (b - a).normalized()

    def fly(self, p, pos, d, t, lean=1.45):
        """A swimming penguin lies flat and flaps. d is where it is going."""
        p.pose(t, (0, 0, 0), 0, yaw=.1 * math.sin(t * 2), pitch=.5, arms=.5 + .5 * math.sin(t * 7), swim=1)
        for g in p.feet:
            g.rotation_euler.x, g.location.y = -1.3, .08
        turn = math.atan2(d.y, d.x) + PI / 2
        m = Matrix.Translation(pos) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Rotation(lean - math.asin(cl(d.z, -1, 1)), 4, "X") @ Matrix.Rotation(.12 * math.sin(t * 1.5), 4, "Z") @ Matrix.Translation((0, 0, -.55))
        p.root.matrix_local = m

    def pool_update(self, t):
        u = self.cue("swim", t)
        for m in bpy.data.materials:
            if "caustics" in m:
                m.node_tree.nodes[m["caustics"]].inputs[1].default_value = (.12 * math.sin(t * .7), .1 * math.cos(t * .9), t * .35)

        def path(t):
            v = t - self.cue.time("swim")
            if v < .55:
                return (.55, .1, 2.9 - 2.9 * v)
            v -= .55
            a = v * 1.5
            return (.55 - 1.1 * math.sin(a), .1 + .75 * (1 - math.cos(a)) * .6, 1.3 - .25 * math.sin(a * 1.1))
        pos, d = self.swimmer_at(path, t)
        self.fly(self.swimmer, pos, d, t)
        for i, (o, r) in enumerate(self.bubbles):
            born = self.cue.time("swim") + r[0] * 3.2
            k = t - born
            show(o, 0 < k < 2.2)
            if k > 0:
                p = Vector(path(born))
                o.location = (p.x + .22 * (r[1] - .5) + .03 * math.sin(k * 9 + i), p.y + .22 * (r[2] - .5), min(2.68, p.z + .75 * k))
            o.scale = (.4 + 1.3 * r[3] ** 2,) * 3
        self.chair.location.z = .25 + .06 * math.sin(t * 1.3)
        self.chair.rotation_euler = (.25 + .1 * math.sin(t), .2, .5 + .1 * t)
        for i, o in enumerate(self.rays):
            o.rotation_euler = (.05 * math.sin(t * .9 + i), .05 * math.cos(t * .7 + i * 2), 0)

    # ---------------------------------------------------------------- the deep sea
    def deep(self):
        R = self.roots["deep"]
        W = "#04273f"
        self.diver = self.wet_penguin(W, 6., .12)
        self.diver.root.parent = R
        back = mat("sea", "#000000", 1, emit=1., emit_color=W)
        nt = back.node_tree
        g, sp, rp = (nt.nodes.new("ShaderNode" + k) for k in ("TexCoord", "SeparateXYZ", "ValToRGB"))
        nt.links.new(g.outputs["Window"], sp.inputs[0])
        nt.links.new(sp.outputs["Y"], rp.inputs[0])
        rp.color_ramp.elements[0].color, rp.color_ramp.elements[1].color = rgb("#010a14"), rgb("#1d7ea6")
        nt.links.new(rp.outputs[0], bsdf(back).inputs["Emission Color"])
        self.sea = back
        ball(9, back, (0, 0, 0), R)
        self.deepl = light("AREA", (-.5, -.6, 2.6), energy=130, color="#9fe6ff", size=1.4, parent=R)
        light("AREA", (2, -2.5, .5), (1.4, 0, .7), 35, "#5fb4e8", 1.5, parent=R)
        bub = ball(.011, fog(mat("bubble2", "#d8f8ff", .05, coat=1, emit=.5), W, 7, 0), (0, 0, -9), R, seg=10)
        self.streaks = cloud(110, bub, 8)

    def deep_update(self, t):
        u = self.cue("dive", t)
        d = Vector((-.8, -.15, -.75)).normalized()
        self.fly(self.diver, Vector((.05 * math.sin(t * 2), 0, .1)), d, t, 1.35)
        deepness = ss(.3, 3.2, u)
        rp = next(n for n in self.sea.node_tree.nodes if n.type == "VALTORGB")
        rp.color_ramp.elements[1].color = tuple(a + (b - a) * deepness for a, b in zip(rgb("#2b9cc4"), rgb("#04182a")))
        self.deepl.data.energy = mix(190, 45, deepness)
        for i, (o, r) in enumerate(self.streaks):
            near = i % 2
            z = ((r[0] * 5 + t * (2.2 + r[1])) % 5) - 2.2
            s = .12 if near else 1.6
            o.location = (s * (r[2] - .5) * 2 + .1 * near * z, s * (r[3] - .5) * 2, z + near * .3)
            o.scale = ((.4 + r[4]),) * 2 + ((.4 + r[4]) * 1.8,)

    # ---------------------------------------------------------------- Antarctica
    def ice(self):
        R = self.roots["ice"]
        h = lambda x, y: .12 * bumps(x * .6, y * .6) + 1.6 * ss(6, 16, math.hypot(x, y - 1)) * (.35 + .5 * abs(math.sin(x * .5)))  # noqa: E731
        self.ih = h
        snow = photo("isnow", "Snow010A", .7, "#f4faff", bump=1.)
        sheet(160, 44, h, snow, R)
        berg = noise_bump(mat("berg", "#d5ecf7", .5), 1.2, .8, dist=.3)
        rr = random.Random(21)
        for i in range(16):
            a = .25 + 2.65 * i / 15
            x, y = 17 * math.cos(a), 17 * math.sin(a)
            n = [(rr.uniform(.7, 1.3), k * PI / 3.5) for k in range(7)]
            H, w = rr.uniform(1.5, 5), rr.uniform(1.2, 2.4)
            v = [(w * r * math.cos(b), w * r * math.sin(b), 0) for r, b in n] + [(w * .6 * r * math.cos(b) + .3, w * .6 * r * math.sin(b), H * rr.uniform(.75, 1)) for r, b in n]
            shape(v, [(k, (k + 1) % 7, 7 + (k + 1) % 7, 7 + k) for k in range(7)] + [tuple(range(7, 14))], berg, R, (x, y, 0), smooth=False)
        self.skym = mat("sky", "#000000", 1, emit=1.)
        nt = self.skym.node_tree
        g, sp, rp, no, mx = (nt.nodes.new("ShaderNode" + k) for k in ("TexCoord", "SeparateXYZ", "ValToRGB", "TexNoise", "Math"))
        nt.links.new(g.outputs["Object"], sp.inputs[0])
        mp = nt.nodes.new("ShaderNodeMapRange")
        mp.inputs[2].default_value = 15
        nt.links.new(sp.outputs["Z"], mp.inputs[0])
        nt.links.new(mp.outputs[0], rp.inputs[0])
        nt.links.new(rp.outputs[0], bsdf(self.skym).inputs["Emission Color"])
        self.skyr = rp.color_ramp
        ball(21, self.skym, (0, 0, 0), R, seg=48)
        aur = mat("aurora", "#000000", 1)
        nt = aur.node_tree
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        tr, em, ad, uv, sp, rp = (nt.nodes.new("ShaderNode" + k) for k in ("BsdfTransparent", "Emission", "AddShader", "TexCoord", "SeparateXYZ", "ValToRGB"))
        nt.links.new(uv.outputs["Generated"], sp.inputs[0])
        nt.links.new(sp.outputs["Z"], rp.inputs[0])
        e = rp.color_ramp.elements
        e[0].color, e[1].color = (0, 0, 0, 1), (0, 0, 0, 1)
        e.new(.22).color, e.new(.6).color = rgb("#35f2a0"), rgb("#1b5d8e")
        nt.links.new(rp.outputs[0], em.inputs[0])
        em.inputs[1].default_value = .55
        nt.links.new(tr.outputs[0], ad.inputs[0])
        nt.links.new(em.outputs[0], ad.inputs[1])
        nt.links.new(ad.outputs[0], out.inputs["Surface"])
        self.aurora = empty(R)
        for s, y0 in ((0, 12), (2, 14)):
            v = []
            for i in range(60):
                x = -14 + 28 * i / 59
                y = y0 + 1.3 * math.sin(x * .5 + s) + .5 * math.sin(x * 1.3 + s)
                v += [(x, y, 4 + s * .6 + .5 * math.sin(x * .4)), (x, y, 9 + s + math.sin(x * .7 + s))]
            shape(v, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(59)], aur, self.aurora)
        self.isun = light("SUN", (0, 0, 10), (1.15, 0, .7), 3, "#ffdcb0", .03, parent=R)
        self.ifill = light("AREA", (1.5, -4, 3.5), energy=150, color="#cfe4ff", size=3, parent=R)
        aim(self.ifill, (0, .5, .5))
        self.wild = Penguin(4)
        self.wild.root.parent = R
        self.colony = crowd(54, 11)
        for o, _ in self.colony:
            o.parent = R
        fl = ball(.011, mat("iflake", "#ffffff", .8, emit=.3), (0, 0, -9), R, seg=6)
        self.drift = cloud(190, fl, 5)

    def ice_update(self, t):
        c = self.cue
        hud, home = c("huddle", t) > 0 and c("home", t) < 0, c("home", t) > -.3
        night = not home
        e = self.skyr.elements
        e[0].color, e[1].color = (rgb("#f7c39a"), rgb("#5f9fd8")) if home else (rgb("#16304f"), rgb("#03060f"))
        bsdf(self.skym).inputs["Emission Strength"].default_value = 1.3 if home else 1.
        show(self.aurora, night)
        self.aurora.location.x = .5 * math.sin(t * .4)
        self.isun.data.energy, self.isun.data.color = (3.2, rgb("#ffd3a0")[:3]) if home else (.35, rgb("#8fb6ff")[:3])
        self.ifill.data.energy = 120 if home else 75
        self.ifill.data.color = rgb("#dcebff" if home else "#8fbaff")[:3]
        a = dict(yaw=.25 * math.sin(t), pitch=.15, arms=.08)
        if home:
            a = dict(yaw=.3 * math.sin(t * 1.2), pitch=.2, arms=.5, flap=.5, mouth=.3 + .2 * math.sin(t * 8))
        self.wild.pose(t, (0, 0, self.ih(0, 0)) if not hud else (0, 1.5, self.ih(0, 1.5)), 0 if not hud else .3, **a)
        for i, (g, r) in enumerate(self.colony):
            if hud:  # a tight spiral
                k = i + 1
                R0, an = .245 * math.sqrt(k * 1.35), k * 2.39996
                x, y = R0 * math.cos(an), 1.5 + R0 * math.sin(an)
                face = math.atan2(1.5 - y, -x) + PI / 2
            else:
                x, y = (-1 if i % 2 else 1) * (.8 + 4.6 * r[0]), 1.6 + 7.5 * r[1]
                face = 6.28 * r[2]
            g.location = (x, y, self.ih(x, y) - .01)
            g.rotation_euler = (.03 * math.sin(t * 1.4 + i), .05 * math.sin(t * 1.8 + i * 1.7), face + .08 * math.sin(t * .7 + i))
            g.scale = (.95 + .08 * r[3],) * 3
        for i, (o, r) in enumerate(self.drift):
            o.location = (((r[0] * 8 + t * (2.4 + r[1])) % 8) - 4, -3.6 + 7 * r[2], .1 + 2.6 * r[3] + .1 * math.sin(t * 3 + i))
            o.scale = (.5 + .8 * r[4],) * 3

    def update(self, name, t):
        for n, r in self.roots.items():
            r["on"] = n == name
        getattr(self, name + "_update")(t)
