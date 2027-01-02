"""The general set: any animal from library.py in any of its places, with things and effects that arrive one after another."""
import library as L
from animals import make
from bedroom import a_fish, bumps, fog, outside, sheet
from lib import *
from penguin import crowd
import penguin as P

WATER, FAR = "#1f8fae", 9.


class Set:
    def __init__(self, cue, look):
        V = cue.story
        self.cue, self.kind, self.place = cue, V["animal"], V["place"]
        self.h, self.half, (self.hy, self.hz) = L.ANIMALS[self.kind]
        self.k = L.scale(self.kind)
        self.wet = self.place == "swimming pool"
        R = self.R = empty()
        self.roots = {"home": R}
        self.moods = sorted((a["t"], a["mood"]) for a in V["actions"] if a.get("mood"))
        self.fixes = [(a["t"], a["use"], a.get("slot")) for a in V["actions"] if a.get("use")]
        self.by_use = {u: t for t, u, _ in self.fixes}
        self.size = max(1., self.h / 1.35, self.half / 1.25)  # big animals get a bigger room
        self.iron = mat("iron", "#23211f", .4, .6)
        self.oak = photo("oak", "WoodFloor051", .8, "#d9a877", .8)
        self.shell()
        self.furnish()
        self.hero = make(self.kind)
        self.hero.root.parent = R
        self.effects()
        self.things = [(t, u, self.thing(u), s) for t, u, s in self.fixes if u in L.THINGS]
        q = self.size
        self.key = light("AREA", (-1.9 * q, -3.6 * q, 2.8 * q), energy=150 * q * q, color="#ffe9cf", size=1.8 * q, parent=R)
        aim(self.key, (0, 0, self.h * .5))
        self.win = light("AREA", (.4 * q, 2.3 * q, 1.9 * q), (-PI / 2 - .35, 0, 0), 60 * q * q, "#dcecff", 2.4 * q, 1.3 * q, R)
        self.rim = light("AREA", (1.9 * q, 1.5 * q, 2.5 * q), energy=55 * q * q, color="#fff4e0", size=.8 * q, parent=R)
        aim(self.rim, (0, 0, self.h * .6))
        if self.wet:
            self.sink()

    # ---------- the place
    def shell(self):
        q, R, pl = self.size, self.R, self.place
        W, D, H = 2.3 * q, 2.5 * q, 2.95 * q
        tint = {"bedroom": "#efe3cc", "living room": "#c9d8cf", "bathroom": "#ffffff", "swimming pool": "#e9fbf6"}[pl]
        tiled = pl in ("bathroom", "swimming pool")
        wall = photo("wall", "Tiles101" if tiled else "Plaster001", .55 if tiled else .5, tint, bump=.5 if tiled else .35)
        floor = photo("floor", "Tiles101", .6, "#cfe6ea", .7) if tiled else photo("floor", "WoodFloor051", .55, "#ffe9cf" if pl == "bedroom" else "#c79a72", .75)
        self.floor = box(24, 24, .1, floor, (0, 0, -.05), R, bevel=0)
        self.walls = empty(R)
        cv = bpy.data.curves.new("wall", "CURVE")
        cv.dimensions, cv.fill_mode, cv.extrude = "2D", "BOTH", .09

        def ring(pts):
            s = cv.splines.new("POLY")
            s.points.add(len(pts) - 1)
            for p, c in zip(s.points, pts):
                p.co = (*c, 0, 1)
            s.use_cyclic_u = True
        ring([(-W, 0), (W, 0), (W, H), (-W, H)])
        sill, r, top = .55 * q, .48 * q, 1.85 * q
        centres = (-.95 * q, .95 * q) if pl != "swimming pool" else ()
        for cx in centres:
            ring([(cx - r, sill), (cx + r, sill)] + [(cx + r * math.cos(a), top + r * math.sin(a)) for a in np.linspace(0, PI, 22)])
        add(bpy.data.objects.new("wall", cv), self.walls, (0, D, 0), (PI / 2, 0, 0), wall)
        self.garden, trim = outside(), mat("trim", "#f4efe4", .5)
        for cx in centres:
            shape([(-.9 * q, 0, 0), (.9 * q, 0, 0), (.9 * q, 0, 2.4 * q), (-.9 * q, 0, 2.4 * q)], [(0, 1, 2, 3)], self.garden, self.walls, (cx, D + .6, .3 * q))
            box(1.1 * q, .3, .05 * q, trim, (cx, D - .08, sill - .02), self.walls)
            for dx in (-.16, .16):
                box(.02 * q, .03, 1.75 * q, self.iron, (cx + dx * q, D, sill + .87 * q), self.walls, bevel=0)
            for dz in (.35, .7, 1.05, 1.4):
                box(.96 * q, .03, .02 * q, self.iron, (cx, D, sill + dz * q), self.walls, bevel=0)
            tube([(cx + .47 * q * math.cos(a), D, top + .47 * q * math.sin(a)) for a in np.linspace(0, PI, 14)], .018 * q, self.iron, self.walls)
        self.left, self.right = (box(.1, 2 * D + .6, 1.6 * H, wall, (x, 0, .8 * H), self.walls, bevel=0) for x in (-W, W))
        for x in (-1, 1):  # seen only when the room grows
            box(1.3 * W, .1, 1.6 * H, wall, (x * 1.64 * W, D, .8 * H), self.walls, bevel=0)
        box(2 * W, .1, .6 * H, wall, (0, D, 1.3 * H), self.walls, bevel=0)
        self.ceiling = box(2 * W + .2, 2 * D + .6, .1, mat("ceiling", "#f6f0e4", .9), (0, 0, H + .02), self.walls, bevel=0)
        self.W, self.D, self.H = W, D, H
        self.lamp = empty(R, (0, .5 * D, H))
        tube([(0, 0, 0), (0, 0, -.5 * q)], .006, self.iron, self.lamp)
        lathe([(.02, -.48 * q), (.05 * q, -.52 * q), (.19 * q, -.64 * q), (.04, -.53 * q)], mat("black", "#1d1f22", .35, .4), 36, self.lamp)
        self.bulb = mat("bulb", "#fff1d0", .4, emit=6, emit_color="#ffd9a0")
        ball(.05 * q, self.bulb, (0, 0, -.61 * q), self.lamp)
        self.lampl = light("POINT", (0, 0, -.75 * q), energy=14 * q * q, color="#ffcf95", size=.08, parent=self.lamp)

    def furnish(self):
        """Ordinary furniture, which is thrown out when the first big change comes."""
        self.goods, R, q = [], self.R, self.size
        soft = lambda c: noise_bump(mat("soft", c, .9, sheen=.4), 50, .5, dist=.01)  # noqa: E731

        def put(x, y, turn=0.):
            g = empty(R, (x, y, 0), (0, 0, turn))
            self.goods.append((g, Vector((x, y, 0)), turn))
            return g
        X, Y = self.W - .8, self.D - 1.15
        if self.place == "bedroom":
            g = put(X - .05, Y)
            box(1.25, 2.05, .2, self.oak, (0, 0, .25), g, bevel=.03)
            box(1.3, .08, 1.05, self.oak, (0, 1.03, .55), g, bevel=.04)
            box(1.2, 1.98, .24, soft("#f3eee3"), (0, 0, .46), g, bevel=.09)
            box(1.3, 1.35, .28, soft("#6fa895"), (0, -.34, .5), g, bevel=.1)
            for x in (-.3, .3):
                ball(.3, soft("#f3eee3"), (x, .72, .66), g, (.95, .62, .36))
        if self.place == "living room":
            g = put(X - .15, Y + .5)
            c = soft("#d98a3d")
            box(1.7, .75, .4, c, (0, 0, .28), g, bevel=.1)
            box(1.7, .22, .75, c, (0, .32, .55), g, bevel=.1)
            for x in (-.85, .85):
                box(.22, .8, .58, c, (x, 0, .33), g, bevel=.09)
            for x in (-.4, .4):
                ball(.24, soft("#f0e4cf"), (x, .1, .6), g, (1, .45, 1))
            g = put(-X + .05, Y + .7)
            box(1.3, .4, .45, self.oak, (0, 0, .25), g)
            box(1.15, .05, .68, mat("tv", "#0b1016", .08, coat=.5), (0, 0, .85), g)
        if self.place in ("bedroom", "living room"):
            g = put(0, 0)
            lathe([(.001, .012), (.5, .014), (.52, .006)], soft("#d4683f" if self.place == "bedroom" else "#49708a"), 48, g).scale = (1.5 * q, 1.15 * q, 1)
            g = put(-X, Y + .6)
            lathe([(.001, 0), (.13, 0), (.17, .28), (.14, .22), (.001, .22)], mat("clay", "#e9e2d6", .6), 30, g)
            self.leaves(g, 26, .22, .5)
        if self.place == "bathroom":
            white = mat("enamel", "#f7f9fa", .12, coat=.8)
            g = put(X - .15, Y)
            o = lathe([(.001, .12), (.4, .12), (.52, .2), (.6, .55), (.66, .6), (.63, .63), (.55, .56), (.47, .24), (.35, .17), (.001, .17)], white, 48, g)
            o.scale = (.85, 1.5, 1)
            lathe([(.001, .5), (.54, .5)], mat("bath", "#8fd3e6", .05, coat=.6), 40, g).scale = (.85, 1.5, 1)
            tube([(0, .95, .6), (0, .95, .95), (0, .8, 1.0), (0, .68, .9)], .025, mat("chrome", "#dfe5e8", .1, 1), g)
            g = put(-X, Y + .5)
            lathe([(.001, 0), (.14, 0), (.09, .3), (.1, .7), (.3, .8), (.33, .88), (.28, .85), (.001, .78)], white, 40, g)
            box(.7, .03, .9, mat("mirror", "#eef5f7", .02, 1), (0, .45, 1.55), g)
        if self.wet:
            for i in range(5):
                box(.05, .05, .5, mat("rail", "#d8e0e3", .15, 1), (-.9 * q + i * .45 * q, self.D - .15, 2.4 * q), R, bevel=.01)

    def leaves(self, parent, n, z0, size):
        m, r = mat("leaf", "#2f6b35", .45, sheen=.1), random.Random(5)
        for _ in range(n):
            a, e, k9, v = r.random() * 6.28, .5 + r.random() * .9, 8, []
            Ln = size * (.9 + .8 * r.random())
            for j in range(k9):
                k = j / (k9 - 1)
                d, z = Ln * k * math.cos(e) * (.5 + .7 * k), z0 + Ln * 1.5 * math.sin(e) * (k - .35 * k * k)
                w = .1 * size * math.sin(PI * min(1, k * .95 + .03))
                v += [(d * math.cos(a) - w * math.sin(a), d * math.sin(a) + w * math.cos(a), z), (d * math.cos(a) + w * math.sin(a), d * math.sin(a) - w * math.cos(a), z)]
            shape(v, [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(k9 - 1)], m, parent)

    # ---------- changes of the whole room
    def effects(self):
        R, q, W, D, H, U = self.R, self.size, self.W, self.D, self.H, self.by_use
        self.grounds = []
        for use, tex, tint, amp in (("snow", "Snow010A", "#f6fbff", 1.), ("sand", "Snow010A", "#dca866", 1.), ("mud", "Snow010A", "#5b3d27", 1.2), ("grass", "Snow010A", "#4f8a35", 1.)):
            if use not in U:
                continue
            g = empty(R)
            f = lambda x, y: .05 + .045 * amp * bumps(x / q, y / q) + .12 * ss(.62 * W, W, abs(x)) + .12 * ss(.6 * D, D, y)  # noqa: E731
            m = photo(use, tex, .9, tint, .35 if use == "mud" else 1., 1.)
            sheet(190, max(11, 8 * q), f, m, g)
            if use == "grass":
                blade, r = [mat("blade", c, .6, sheen=.2) for c in ("#4f9a37", "#6bb545", "#3c7d2c")], random.Random(4)
                for b in blade:
                    v, faces = [], []
                    for _ in range(2600):
                        x, y = r.uniform(-W, W), r.uniform(-2.4 * D, D)
                        a, h, n = r.random() * 6.28, .05 + .08 * r.random(), len(v)
                        z = f(x, y) - .01
                        v += [(x + .006 * math.cos(a), y + .006 * math.sin(a), z), (x - .006 * math.cos(a), y - .006 * math.sin(a), z), (x + .04 * math.sin(a), y - .04 * math.cos(a), z + h)]
                        faces.append((n, n + 1, n + 2))
                    shape(v, faces, b, g, smooth=False)
            self.grounds.append((U[use], g, f))
        if "snow" in U or "sand" in U:
            c = "#ffffff" if "snow" in U else "#dca866"
            self.flakes = cloud(260, ball(.009 * q, mat("flake", c, .8, emit=.15), (0, 0, -9), R, seg=6), 2)
        if "freezer" in U:
            steel, rib = mat("steel", "#dfe9ee", .32, .15, coat=.3), mat("rib", "#cfdde4", .35, .15)
            self.panels = []
            for i in range(6):
                for s in (-1, 1):
                    g = empty(R, (s * (W - .1), -D * .84 + D * .347 * i, 0), (0, 0, -s * PI / 2))
                    box(D * .342, .07, H, steel, (0, 0, H / 2), g, bevel=.012)
                    for j in range(4):
                        box(D * .04, .012, H * .98, rib, ((j - 1.5) * D * .085, -.04, H / 2), g, bevel=.005)
                    self.panels.append((g, .06 * i))
            g = self.ac = empty(R, (0, D - .2, 2.45 * q))
            box(.95 * q, .26, .42 * q, mat("acbody", "#f3f6f8", .35), (0, 0, 0), g, bevel=.04)
            for i in range(6):
                box(.85 * q, .02, .018 * q, mat("slot", "#55636e", .5), (0, -.135, (-.12 + i * .045) * q), g, bevel=0)
            ice, r = noise_bump(mat("ice", "#cfeaf7", .12, sub=.3, coat=.6), 12, .4), random.Random(9)
            for i in range(16):
                n = (.1 + .28 * r.random()) * q
                lathe([(.001, -n), (.008 * q, -n * .6), (.02 * q, 0)], ice, 10, g, ((-.42 + .84 * i / 15) * q, -.1, -.19 * q))
        if "heat" in U:
            self.coil = mat("coil", "#ff5a1e", .5, emit=9, emit_color="#ff4a12")
            self.heaters = []
            for s in (-1, 1):
                g = empty(R, (s * (W - .25), .1 * D, 1.9 * q), (0, -s * .5, 0))
                box(.16 * q, 1.5 * q, .34 * q, mat("heater", "#30363a", .4, .6), (0, 0, 0), g, bevel=.03)
                for i in range(4):
                    box(.02, 1.35 * q, .035 * q, self.coil, (-s * .09 * q, 0, (-.11 + i * .073) * q), g, bevel=.01)
                light("AREA", (-s * .2, 0, 0), (0, s * PI / 2, 0), 60 * q * q, "#ff7a35", 1.2 * q, .3 * q, g)
                self.heaters.append(g)
        if "water" in U or self.wet:
            m = mat("surface", "#9fe0ee", .03, trans=.0, alpha=.42, coat=.8)
            self.level = empty(R)
            sheet(70, max(9, 5.5 * q), lambda x, y: .012 * bumps(x * 2.2, y * 2.2), noise_bump(m, 4, .5, dist=.04), self.level)
        if "friends" in U:
            if self.kind == "penguin":
                self.friends = [(o, r, 1.) for o, r in crowd(14, 5)]
            else:
                src = make(self.kind)
                src.pose(1.3, yaw=.25, pitch=.05)
                self.friends = []
                r = random.Random(6)
                for i in range(4 if self.half > .9 else 7):
                    m = {}
                    for o in [src.root, *src.root.children_recursive]:
                        c = bpy.data.objects.new("friend", o.data)
                        bpy.context.scene.collection.objects.link(c)
                        m[o] = c
                        c.parent = m.get(o.parent)
                        for mod in o.modifiers:
                            n = c.modifiers.new(mod.name, mod.type)
                            if mod.type == "SUBSURF":
                                n.levels = n.render_levels = 2
                            elif mod.type == "SOLIDIFY":
                                n.thickness = mod.thickness
                        c.location, c.rotation_euler, c.scale, c.hide_render = o.location, o.rotation_euler, o.scale, o.hide_render
                    self.friends.append((m[src.root], [r.random() for _ in range(8)], .82 + .2 * r.random()))
                show(src.root, False)
                for o in [src.root, *src.root.children_recursive]:
                    o.hide_render = True
            for o, _, _ in self.friends:
                o.parent = R

    def sink(self):
        """Under water: everything far away fades into the blue and light dances on everything."""
        done = {}
        for o in [self.R, *self.R.children_recursive]:
            for s in getattr(o, "material_slots", []):
                m = s.material
                if m and m.name not in ("surface", "coil"):
                    if m.name not in done:
                        done[m.name] = fog(m, WATER, FAR * self.size, .55, .03)
                    s.link = "OBJECT"
                    s.material = done[m.name]
        bub = ball(.012, fog(mat("bubble", "#e8fdff", .05, coat=1, emit=.35), WATER, FAR, 0), (0, 0, -9), self.R, seg=10)
        self.bubbles = cloud(60, bub, 6)

    # ---------- things that land next to the animal
    def thing(self, use):
        g, k, r = empty(self.R), self.k, random.Random(use)
        g.scale = (k,) * 3
        if use == "fish":
            silver, fin = mat("fish", "#a9bccb", .22, .75, coat=.5), mat("fin", "#5d7483", .4, .3)
            for i in range(9):
                a = i * 2.4
                a_fish(silver, fin, g, (.13 * math.cos(a) * (i / 9) ** .5 * 2, .13 * math.sin(a) * (i / 9) ** .5 * 2, .05 + .03 * (i % 3)), (PI / 2 - .1, r.random() * .5, a * 1.7), 1.5)
        elif use == "meat":
            red, fat, bone = noise_bump(mat("meat", "#a32f2a", .35, coat=.4), 14, .5), mat("fat", "#f1d9c4", .5), mat("bone", "#f2ead6", .5)
            for i in range(3):
                h = empty(g, ((i - 1) * .32, .1 * (i % 2), .14), (0, 0, i * 1.1))
                ball(.2, red, (0, 0, 0), h, (1.15, .8, .62))
                ball(.2, fat, (0, 0, -.012), h, (1.18, .83, .5))
                tube([(.15, 0, .02), (.42, 0, .05)], .035, bone, h)
                for y in (-.03, .03):
                    ball(.05, bone, (.43, y, .05), h)
        elif use == "hay":
            m = [mat("hay", c, .95) for c in ("#e6d49a", "#d6c07c", "#f0e2b4")]
            box(1., .6, .5, noise_bump(m[1], 40, 1., (1, 8, 8)), (0, 0, .25), g, bevel=.05)
            box(.9, .55, .42, noise_bump(mat("hay2", "#dcc88a", .95), 40, 1., (1, 8, 8)), (.08, .05, .71), g, (0, 0, .2), .05)
            for i in range(170):
                x, y, z = r.uniform(-.55, .55), r.uniform(-.36, .36), r.uniform(0, .95)
                a, n = r.random() * 6.28, r.uniform(.06, .16)
                shape([(0, 0, 0), (.006, 0, .004), (n * math.cos(a), n * math.sin(a), r.uniform(-.03, .05))], [(0, 1, 2)], m[i % 3], g, (x, -.31 if i % 2 else y, z if i % 2 else .5), smooth=False)
        elif use in ("leaves", "tree"):
            bark = noise_bump(mat("bark", "#6d4b31", .9), 22, 1., (1, 1, .25))
            if use == "tree":
                tube([(0, 0, 0), (.06, 0, .7), (-.04, .03, 1.3), (.05, 0, 1.9)], .075, bark, g)
                for z, n in ((1.15, 12), (1.6, 16), (1.95, 22)):
                    self.leaves(g, n, z, .55)
            else:
                for i in range(5):
                    tube([(-.5 + .1 * i, -.2 + .1 * i, .05), (0, 0, .12), (.5 - .1 * i, .25 - .12 * i, .07)], .02, bark, g)
                self.leaves(g, 46, .04, .5)
        elif use == "fruit":
            rind, flesh = noise_bump(mat("rind", "#2f7a38", .35, coat=.3), 5, .3), mat("flesh", "#e5383b", .4, coat=.3)
            for x, y, s in ((-.3, .05, .26), (.28, .12, .24), (0, -.2, .2)):
                ball(s, rind, (x, y, s), g, (1.15, 1, 1))
            h = empty(g, (.05, -.42, .02), (.5, 0, .3))
            lathe([(.0001, .0), (.19, 0), (.215, .01), (.215, .05), (.0001, .05)], flesh, 40, h)
            lathe([(.215, -.005), (.24, -.005), (.24, .055), (.215, .055)], rind, 40, h)
        elif use == "bucket":
            zinc = noise_bump(mat("zinc", "#b9c3c9", .32, .9), 30, .1)
            lathe([(.001, .01), (.2, .01), (.27, .48), (.29, .49), (.28, .5), (.26, .49), (.2, .03)], zinc, 48, g)
            lathe([(.001, .43), (.255, .43)], mat("feed", "#b98b4a", .95), 40, g)
            for i in range(40):
                a, d = r.random() * 6.28, .24 * r.random() ** .5
                ball(.028, mat("bit", r.choice(["#b98b4a", "#8f9a3c", "#d8a45c"]), .9), (d * math.cos(a), d * math.sin(a), .44), g, seg=8)
            tube([(-.28, 0, .46), (-.3, -.2, .5), (0, -.36, .4), (.3, -.2, .5), (.28, 0, .46)], .01, zinc, g)
        elif use == "ball":
            o = ball(.34, mat("ball", "#e63946", .3, coat=.5), (0, 0, .34), g, seg=40)
            for a in (0, PI / 2):
                lathe([(.342, -.05), (.346, 0), (.342, .05)], mat("band", "#fff3d6", .3, coat=.4), 50, o, (0, 0, 0), (PI / 2, 0, a))
        elif use == "tyre":
            rub = noise_bump(mat("rubber", "#1b1c1e", .7), 24, .7)
            o = lathe([(.24 + .1 * 1.3 * math.cos(a) * .8 + .08, .11 * math.sin(a)) for a in np.linspace(-PI, PI, 18)], rub, 48, g, (0, 0, 1.0), (PI / 2, 0, 0))
            tube([(0, 0, 1.4), (0, 0, 5)], .018, mat("rope", "#c9a46a", .95), g)
            o.name = "swing"
        elif use == "fan":
            body = mat("fbody", "#e8eef1", .3, .2)
            box(.8, .3, .8, body, (0, 0, .5), g, bevel=.05)
            lathe([(.32, 0), (.32, .05), (.29, .05), (.28, 0)], mat("fring", "#22c8ff", .3, emit=3.5), 48, g, (0, -.155, .5), (PI / 2, 0, 0))
            f = empty(g, (0, -.16, .5))
            f.name = "spin"
            for i in range(7):
                o = box(.26, .01, .1, mat("blade", "#39434b", .4, .5), (0, 0, 0), None, bevel=.004)
                h = empty(f, rot=(0, i * 2 * PI / 7, 0))
                o.parent, o.location, o.rotation_euler = h, (.14, 0, 0), (.6, 0, 0)
        elif use == "lamp":
            lathe([(.001, 0), (.24, 0), (.24, .04), (.03, .06), (.025, 1.5)], mat("stand", "#2a2f33", .4, .6), 30, g)
            o = empty(g, (0, -.05, 1.55), (.9, 0, 0))
            lathe([(.06, .22), (.24, -.02), (.235, -.02), (.05, .2)], mat("shade", "#2a2f33", .4, .5), 36, o)
            lathe([(.0001, 0), (.2, 0)], mat("glow", "#ffb15c", .4, emit=16, emit_color="#ff9a40"), 36, o, (0, 0, .03))
            light("SPOT", (0, 0, 0), energy=160 * k * k, color="#ffae60", size=.1, parent=o).data.spot_size = 1.7
        elif use == "fence":
            m = mat("steelbar", "#8f9ba3", .3, .9)
            for i in range(9):
                tube([(-1. + .25 * i, 0, 0), (-1. + .25 * i, 0, 1.25)], .018, m, g)
            for z in (.12, 1.2):
                tube([(-1.05, 0, z), (1.05, 0, z)], .022, m, g)
        elif use == "vitamins":
            glass = mat("bottle", "#f08a24", .12, coat=.9)
            lathe([(.001, 0), (.2, 0), (.21, .02), (.21, .42), (.13, .5), (.13, .55)], glass, 44, g)
            lathe([(.15, .54), (.15, .68), (.001, .68)], mat("cap", "#fbfbf7", .4), 44, g)
            lathe([(.212, .1), (.212, .36)], mat("label", "#fffaf0", .7), 44, g)
            box(.06, .01, .16, mat("cross", "#e63946", .5), (0, -.214, .23), g, bevel=0)
            box(.16, .01, .06, mat("cross2", "#e63946", .5), (0, -.214, .23), g, bevel=0)
            for i in range(6):
                h = empty(g, (.34 * math.cos(-.3 - i * .45), .34 * math.sin(-.3 - i * .45), .035), (PI / 2, 0, i * 1.3))
                for z, c in ((.03, "#e63946"), (-.03, "#fff4df")):
                    ball(.033, mat("pill", c, .15, coat=.8), (0, 0, z), h, seg=16)
                    lathe([(.033, min(0, z)), (.033, max(0, z))], mat("pill2", c, .15, coat=.8), 16, h)
        elif use == "rock":
            stone = noise_bump(mat("stone", "#84807a", .95), 4, 1., dist=.06)
            for x, y, s in ((0, 0, .45), (.42, -.1, .28), (-.4, .05, .3)):
                o = ball(s, stone, (x, y, s * .5), g, (1.1, .9, .8), 9)
                o.data.shade_flat()
                o.rotation_euler = (x, y + .4, s * 9)
        elif use == "shower":
            ch = mat("chrome", "#dfe5e8", .12, 1)
            tube([(0, .1, 0), (0, .1, 1.9), (0, .0, 2.1), (0, -.3, 2.1)], .025, ch, g)
            lathe([(.03, .08), (.17, 0), (.001, 0)], ch, 36, g, (0, -.3, 2.0))
            d = ball(.012, mat("drop", "#bfeaf7", .05, coat=1, emit=.2), (0, -.3, -9), g, (1, 1, 2.6), 8)
            self.drops = cloud(90, d, 5)
        elif use == "jar":
            lathe([(.001, 0), (.2, 0), (.22, .04), (.22, .5), (.16, .58), (.17, .62), (.15, .62)], mat("jar", "#bfe6ef", .05, coat=1, alpha=.35), 44, g)
            lathe([(.18, .6), (.18, .7), (.001, .7)], mat("lid", "#e0a83c", .3, .8), 40, g)
            a_fish(mat("toy", "#f08a24", .3, coat=.5), mat("toyfin", "#d8661c", .5), g, (0, 0, .42), (0, .3, 0), 1.1)
        return g

    # ---------- every picture
    def since(self, use, t):
        return t - self.by_use.get(use, 1e6)

    def ground(self, x, y, t):
        z = 0.
        for t0, _, f in self.grounds:
            k = ss(0, 2.2, t - t0)
            z = max(z, (f(x, y) - .012) * k) if k > .5 else z
        return z

    def update(self, _, t):
        q, W, D, H, S = self.size, self.W, self.D, self.H, self.since
        big = min([t0 for t0, u, _ in self.fixes if u in ("freezer", "snow", "sand", "grass", "mud", "water", "bigger room", "friends", "heat")], default=1e6)
        fly = max(0, t - big)
        for i, (g, home, turn) in enumerate(self.goods):
            k = fly ** 2 * 1.6
            s = 1 if home.x >= 0 else -1
            g.location = home + Vector((s * 2.6 * k, -2.6 * k, 3.2 * k))
            g.rotation_euler = (k * 1.1, k * .8 * s, turn + k)
            show(g, fly < 1)
        for t0, g, _ in self.grounds:
            k = ss(0, 2.2, t - t0)
            show(g, k > 0)
            g.location.z = -.4 * (1 - k)
        for i, (o, r) in enumerate(getattr(self, "flakes", [])):
            k = max(S("snow", t), S("sand", t)) if "snow" in self.by_use or "sand" in self.by_use else -1
            k = min(x for x in (S("snow", t), S("sand", t)) if x > -1e5)
            z = H - ((r[2] * H + max(0, k) * (1.5 + .5 * r[3]) * q) % H)
            show(o, 0 < k < 5 and k > (H - z) / (1.8 * q))
            o.location = (-W + 2 * W * r[0], -D + 1.9 * D * r[1], z)
            o.scale = (.6 + .9 * r[4],) * 3
        fz = S("freezer", t)
        for g, d in getattr(self, "panels", []):
            k = ss(0, .32, fz - d)
            g.location.z = H * 1.15 * (1 - k)
            show(g, k > 0)
        if hasattr(self, "ac"):
            show(self.ac, fz > 0)
            self.ac.location.z = 2.45 * q + drop(fz - .3, 1.2, .3)
        ht = S("heat", t)
        for g in getattr(self, "heaters", []):
            show(g, ht > 0)
            g.location.z = 1.9 * q + drop(ht, 1.5, .3)
        wide = spring(S("bigger room", t), 1.2, 5)
        self.left.location.x, self.right.location.x = -W * (1 + .7 * wide), W * (1 + .7 * wide)
        self.ceiling.location.z = H * (1 + .45 * wide) + .02
        self.ceiling.scale = (1 + .8 * wide, 1, 1)
        # light
        night, cold, warm = ss(0, .6, S("night", t)), ss(0, 1, fz), ss(0, 1, ht)
        day = 1 - night
        key = Vector(rgb("#ffe7c8")[:3]).lerp(Vector(rgb("#dcefff")[:3]), cold).lerp(Vector(rgb("#ffb27a")[:3]), warm * .8)
        if self.wet:
            key = Vector(rgb("#d6f6ff")[:3])
        self.key.data.color = key.lerp(Vector(rgb("#7fa6ff")[:3]), night)
        self.key.data.energy = mix(22, 150, day) * q * q
        self.win.data.energy, self.win.data.color = mix(14, 70, day) * q * q, rgb("#dcecff" if day > .5 else "#6f9bff")[:3]
        self.rim.data.energy, self.rim.data.color = mix(18, 55, day) * q * q, rgb("#fff4e0" if day > .5 else "#86a8ff")[:3]
        bsdf(self.garden).inputs["Emission Strength"].default_value = mix(.05, 2.3, day)
        show(self.lamp, not self.wet)
        self.lampl.data.energy = (14 if day > .5 else 3) * q * q
        bsdf(self.bulb).inputs["Emission Strength"].default_value = 7 if day > .5 else .6
        self.ambient = mix(.3, 1, day)
        # water
        wl = 0.
        if hasattr(self, "level"):
            wl = 2.75 * q if self.wet else .42 * self.h * ss(0, 2., S("water", t))
            show(self.level, wl > .01)
            self.level.location.z = wl
            self.level.location.x = .1 * math.sin(t * .6)
        # the animal and its mood
        now = [m for m in self.moods if m[0] <= t] or self.moods[:1]
        t0, mood = now[-1]
        u = t - t0
        o, x, y, z, turn = dict(arms=.1, mouth=0., walk=0., puff=0.), 0., 0., 0., -.25 + .12 * math.sin(t * .35)
        if mood == "happy":
            o.update(pitch=.14, mouth=.3 + .2 * math.sin(t * 9), flap=.5)
            z = .05 * self.h * abs(math.sin(u * 7)) * math.exp(-u * 1.3)
        elif mood == "hot":
            o.update(pitch=.1, mouth=.55 + .25 * math.sin(t * 17), puff=.5 + .4 * math.sin(t * 8), arms=1.1)
        elif mood == "cold":
            o.update(roll=.022 * math.sin(t * 46), pitch=-.15, arms=.02)
        elif mood == "sad":
            o.update(pitch=-.42, yaw=.15 * math.sin(t * .6))
        elif mood == "hungry":
            o.update(pitch=.05, mouth=.35 * max(0, math.sin(t * 5)), yaw=.25 * math.sin(t * 1.4))
        elif mood == "sick":
            j = abs(math.sin(u * 7)) * math.exp(-u * .6)
            o.update(pitch=-.25 - .25 * j, mouth=.7 * j, roll=.06)
        elif mood == "scared":
            o.update(roll=.018 * math.sin(t * 50), yaw=.55 * math.sin(t * 2.6), pitch=.1, arms=.6)
            y = .25 * ss(0, .3, u)
        elif mood == "bored":
            o.update(yaw=.75 * math.sin(u * 1.5), pitch=-.12, tilt=.15)
        elif mood == "sleepy":
            o.update(pitch=-.35 - .1 * math.sin(t * 1.2), yaw=.1)
        elif mood == "angry":
            o.update(pitch=.1, mouth=.9 * ss(0, .2, u), yaw=.25 * math.sin(u * 9) * math.exp(-u), lean=-.05, arms=.9)
        elif mood == "curious":
            o.update(tilt=.28 * math.sin(t * .9), pitch=.05, yaw=.35 * math.sin(t * .8))
        land = [(t - a, s) for a, _, _, s in self.things if 0 < t - a < 2.6]  # it looks at what has just arrived
        if land:
            d, s = land[-1]
            to = math.atan2(s[0], -s[1])
            o["yaw"] = max(-.9, min(.9, to - turn)) * ss(.1, .5, d)
            o["pitch"] = -.2
        z += self.ground(0, 0, t) - (.03 * self.h if self.kind != "octopus" and S("mud", t) > 2 else 0)
        if self.hero.swims:
            a = t * .55
            stopped = mood in ("sleepy", "sad")
            x, y, z, turn = .3 * math.sin(a), .15 * math.cos(a * .8), .55 + .06 * math.sin(t * .9), -.75 + .5 * math.sin(a) + (0 if not stopped else .1)
            o["walk"] = 0
        self.hero.pose(t, (x, y, z), turn, **o)
        # friends
        fr = S("friends", t)
        n = len(getattr(self, "friends", []))
        for i, (g, r, s) in enumerate(getattr(self, "friends", [])):
            a = -PI / 2 + .9 + (i + .5) / n * (2 * PI - 1.8)
            d = (1.5 * self.half + .28) * (1 if self.half > .5 else 1.15 + .35 * (i % 2))
            px, py = max(-W + .6, min(W - .6, d * math.cos(a) * 1.1)), .2 + d * math.sin(a) * .9
            k = fr - .09 * i
            show(g, k > 0)
            up = .55 + .25 * (i % 3) if self.hero.swims else self.ground(px, py, t)
            g.location = (px, py, up + drop(k, 1.5 * self.h, .32))
            g.rotation_euler = (.02 * math.sin(t * 1.3 + i), .03 * math.sin(t * 1.8 + i), r[2] * 6.28 if self.half < .5 else (-.5 if px > 0 else .5) + .12 * math.sin(t * .6 + i))
            g.scale = (s,) * 3
        # things
        for t0, use, g, s in self.things:
            d = t - t0
            show(g, d > 0)
            if d <= 0:
                continue
            px, py = s[0] * self.k, s[1] * self.k
            g.location = (px, py, self.ground(px, py, t) + drop(d, 1.6 * q, .32) + (max(0, wl - .1 * self.k) if wl and use == "ball" and not self.wet else 0))
            g.rotation_euler.z = -.2 * s[0]
            for c in g.children:
                if c.name.startswith("spin"):
                    c.rotation_euler.y = -d * 11
                if c.name.startswith("swing"):
                    c.location.x = .12 * math.sin(t * 2)
            if use == "ball" and d > .6:
                g.rotation_euler.y = .6 * math.sin(d * 1.4)
            if use == "shower":
                for o_, r in self.drops:
                    k = (r[0] + t * 1.7) % 1
                    o_.location = ((r[1] - .5) * (.2 + .35 * k), -.3 + (r[2] - .5) * (.2 + .35 * k), 2. * (1 - k))
        if self.wet:
            for m in bpy.data.materials:
                if "caustics" in m:
                    m.node_tree.nodes[m["caustics"]].inputs[1].default_value = (.12 * math.sin(t * .7), .1 * math.cos(t * .9), t * .35)
            for i, (o_, r) in enumerate(self.bubbles):
                k = (r[0] + t * .28) % 1
                o_.location = (x + self.half * (r[1] - .5) * 1.6 + .05 * math.sin(t * 4 + i), y + (r[2] - .5) * 1.6, z * .6 + k * 2.2 * q)
                o_.scale = (.4 + 1.3 * r[3] ** 2,) * 3
