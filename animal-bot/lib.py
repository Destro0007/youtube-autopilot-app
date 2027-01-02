"""Building blocks for the 3D sets: materials with real photographed surfaces, simple shapes, timing and the animals' helpers."""
import math
import os
import pathlib
import random

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

ASSETS = pathlib.Path(__file__).resolve().parent / "assets"
PI = math.pi


def cl(x, a=0., b=1.):
    return min(b, max(a, x))


def ss(a, b, x):
    x = cl((x - a) / (b - a))
    return x * x * (3 - 2 * x)


def mix(a, b, k):
    return a + (b - a) * k


def spring(t, f=2.2, d=5.):
    return 0. if t <= 0 else 1 - math.exp(-d * t) * math.cos(2 * PI * f * t)


def drop(t, height, dur=.45):
    """Height above the floor of something that falls and bounces a little."""
    if t < 0:
        return height
    if t < dur:
        return height * (1 - (t / dur) ** 2)
    t -= dur
    return height * .06 * abs(math.sin(PI * t / .22)) * math.exp(-t * 7)


def rgb(h):
    """#rrggbb to the linear colours Blender works in."""
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v) + (1.,)


# ---------- materials
def mat(name, color="#ffffff", rough=.6, metal=0., emit=0., emit_color=None, sheen=0., trans=0., sub=0., alpha=1., coat=0.):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = rgb(color)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Sheen Weight"].default_value = sheen
    b.inputs["Transmission Weight"].default_value = trans
    b.inputs["Subsurface Weight"].default_value = sub
    b.inputs["Alpha"].default_value = alpha
    b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = rgb(emit_color or color)
        b.inputs["Emission Strength"].default_value = emit
    return m


def bsdf(m):
    return m.node_tree.nodes["Principled BSDF"]


def photo(name, tex, scale=1., tint=None, rough=1., bump=.7, tint_amount=1.):
    """A material from a photographed surface (ambientCG, public domain). Mapped from all sides, so no unwrapping is needed."""
    m = mat(name)
    nt, b = m.node_tree, bsdf(m)
    co = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale,) * 3
    nt.links.new(co.outputs["Object"], mp.inputs["Vector"])

    def img(kind):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(str(ASSETS / "tex" / f"{tex}_{kind}.jpg"), check_existing=True)
        if kind != "Color":
            n.image.colorspace_settings.name = "Non-Color"
        n.projection, n.projection_blend = "BOX", .2
        nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
        return n
    c = img("Color")
    out = c.outputs["Color"]
    if tint:
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
        mx.inputs["Factor"].default_value = tint_amount
        mx.inputs[7].default_value = rgb(tint)
        nt.links.new(out, mx.inputs[6])
        out = mx.outputs[2]
    nt.links.new(out, b.inputs["Base Color"])
    r, mul = img("Roughness"), nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = rough
    nt.links.new(r.outputs["Color"], mul.inputs[0])
    nt.links.new(mul.outputs[0], b.inputs["Roughness"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = bump
    nt.links.new(img("NormalGL").outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    return m


def noise_bump(m, scale=40., strength=.2, stretch=(1, 1, 1), dist=.01):
    nt = m.node_tree
    co, mp, no, bu = (nt.nodes.new(x) for x in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeBump"))
    mp.inputs["Scale"].default_value = stretch
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = scale, 4
    bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = strength, dist
    nt.links.new(co.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], no.inputs["Vector"])
    nt.links.new(no.outputs["Fac"], bu.inputs["Height"])
    nt.links.new(bu.outputs["Normal"], bsdf(m).inputs["Normal"])
    return m


# ---------- shapes
def add(obj, parent=None, at=(0, 0, 0), rot=(0, 0, 0), m=None):
    if obj.name not in bpy.context.scene.collection.objects:
        bpy.context.scene.collection.objects.link(obj)
    obj.location, obj.rotation_euler = at, rot
    if parent:
        obj.parent = parent
    if m:
        obj.data.materials.clear()
        obj.data.materials.append(m)
    return obj


def empty(parent=None, at=(0, 0, 0), rot=(0, 0, 0)):
    return add(bpy.data.objects.new("group", None), parent, at, rot)


def shape(verts, faces, m=None, parent=None, at=(0, 0, 0), rot=(0, 0, 0), smooth=True):
    me = bpy.data.meshes.new("shape")
    me.from_pydata([tuple(v) for v in verts], [], faces)
    if smooth:
        me.shade_smooth()
    me.update()
    return add(bpy.data.objects.new("shape", me), parent, at, rot, m)


def box(w, d, h, m, at=(0, 0, 0), parent=None, rot=(0, 0, 0), bevel=.01):
    x, y, z = w / 2, d / 2, h / 2
    o = shape([(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)],
              [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, parent, at, rot, smooth=False)
    if bevel:
        b = o.modifiers.new("bevel", "BEVEL")
        b.width, b.segments = bevel, 3
        o.data.shade_smooth()
        o.modifiers.new("n", "WEIGHTED_NORMAL")
    return o


def lathe(profile, m, seg=40, parent=None, at=(0, 0, 0), rot=(0, 0, 0)):
    """Spins (radius, height) points round the z axis."""
    v = [(r * math.cos(2 * PI * i / seg), r * math.sin(2 * PI * i / seg), z) for r, z in profile for i in range(seg)]
    f = [(j * seg + i, j * seg + (i + 1) % seg, (j + 1) * seg + (i + 1) % seg, (j + 1) * seg + i) for j in range(len(profile) - 1) for i in range(seg)]
    o = shape(v, f, m, parent, at, rot)
    return o


def ball(r, m, at=(0, 0, 0), parent=None, scale=(1, 1, 1), seg=24):
    o = lathe([(max(1e-4, r * math.sin(PI * i / 16)), -r * math.cos(PI * i / 16)) for i in range(17)], m, seg, parent, at)
    o.scale = scale
    return o


def tube(points, radius, m, parent=None, at=(0, 0, 0), taper=None):
    c = bpy.data.curves.new("tube", "CURVE")
    c.dimensions, c.bevel_depth, c.bevel_resolution = "3D", radius, 3
    s = c.splines.new("NURBS" if len(points) > 2 else "POLY")
    s.points.add(len(points) - 1)
    for p, q in zip(s.points, points):
        p.co = (*q, 1)
    for p, r in zip(s.points, taper or []):
        p.radius = r
    c.use_fill_caps = True
    s.use_endpoint_u = True
    return add(bpy.data.objects.new("tube", c), parent, at, (0, 0, 0), m)


def words3d(lines, m, size=.1, parent=None, font="Lilita.ttf"):
    """Thick 3D letters for the name of each fix."""
    g = empty(parent)
    f = bpy.data.fonts.load(str(ASSETS / font), check_existing=True)
    for i, text in enumerate(lines):
        c = bpy.data.curves.new("words", "FONT")
        c.body, c.font, c.align_x, c.align_y = text, f, "CENTER", "CENTER"
        c.size, c.extrude, c.bevel_depth, c.bevel_resolution = size, size * .13, size * .025, 2
        o = bpy.data.objects.new("words", c)
        add(o, g, (0, -i * size * .88, 0), (0, 0, 0), m)
    return g


def show(obj, yes):
    """Hides or shows an object and everything attached to it."""
    for o in [obj, *obj.children_recursive]:
        if o.hide_render == bool(yes):
            o.hide_render = not yes


def cloud(n, mesh_obj, seed=1):
    """Many copies of one small thing. Returns the copies with a steady random number generator for each."""
    r, out = random.Random(seed), []
    for _ in range(n):
        o = bpy.data.objects.new("bit", mesh_obj.data)
        bpy.context.scene.collection.objects.link(o)
        o.parent = mesh_obj.parent
        out.append((o, [r.random() for _ in range(8)]))
    mesh_obj.hide_render = True
    return out


def light(kind, at, rot=(0, 0, 0), energy=100., color="#ffffff", size=1., size_y=None, parent=None):
    d = bpy.data.lights.new("light", kind)
    d.energy, d.color = energy, rgb(color)[:3]
    if kind == "AREA":
        d.size = size
        if size_y:
            d.shape, d.size_y = "RECTANGLE", size_y
    elif kind == "SUN":
        d.angle = size
    else:
        d.shadow_soft_size = size
    return add(bpy.data.objects.new("light", d), parent, at, rot)


def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


__all__ = [n for n in dir() if not n.startswith("__")]
