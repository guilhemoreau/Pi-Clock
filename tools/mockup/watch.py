"""Garmin fenix 9 Pro Solar 51 mm in titanium, modelled from scratch for studio renders of the watch face.

    blender -b --python tools/mockup/watch.py -- SHOT OUT.exr --face FACE.png [FACE.png ...] [--width 1600] [--samples 256] [--save FILE.blend]

The picture is a negative: linear light, no grain. develop.py makes the print. `check` gives a png.
One unit is one millimetre. The watch is built lying down: glass at z = 0, twelve o'clock is +y. The shots stand it up.
The front comes from Garmin's own device image (screen: 35.56 mm for 280 px), the sides from photographs in reviews.
"""
import argparse
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

ap = argparse.ArgumentParser()
ap.add_argument("shot")
ap.add_argument("out")
ap.add_argument("--face", required=True, nargs="+", help="one image, or one for each watch of a group (trio, lineup: centre, left, right)")
ap.add_argument("--width", type=int, default=1600)
ap.add_argument("--samples", type=int, default=256)
ap.add_argument("--save")
ap.add_argument("--ratio", help="another format, width:height, such as 9:16")
ap.add_argument("--zoom", type=float, default=1.0, help="longer or shorter lens, to fill that format")
ap.add_argument("--rise", type=float, default=0.0, help="moves the frame down (the watch goes up), share of the long side")
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
FONT = next((f for f in ("/System/Library/Fonts/Supplemental/DIN Alternate Bold.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf") if os.path.exists(f)), None)
# measured on the front view: degrees clockwise from twelve, millimetres from the centre
BUTTONS = [-120, -90, -60, 60, 120]
SCREWS = [(13.8, 20.1), (-13.8, 20.1), (13.8, -20.1), (-13.8, -20.1)]


# ---------------------------------------------------------------- materials
def material(name, color, rough=0.5, metal=0.0, **more):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    for k, v in more.items():
        b.inputs[k.replace("_", " ")].default_value = v
    return m


def nodes(m):
    t = m.node_tree
    return t, t.nodes["Principled BSDF"], lambda kind, **kw: make(t, kind, kw)


def make(t, kind, kw):
    n = t.nodes.new(kind)
    for k, v in kw.items():
        setattr(n, k, v)
    return n


def math_node(t, op, a, b=None):
    n = t.nodes.new("ShaderNodeMath")
    n.operation = op
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            t.links.new(v, n.inputs[i])
    return n.outputs[0]


def brushed(name, color, rough, strength=0.35):
    """Metal turned on a lathe: fine rings around the axis, no two the same."""
    m = material(name, color, rough, 1.0, Anisotropic=0.55)
    t, b, new = nodes(m)
    co = new("ShaderNodeTexCoord")
    xyz = new("ShaderNodeSeparateXYZ")
    t.links.new(co.outputs["Object"], xyz.inputs[0])
    x, y, z = xyz.outputs
    r = math_node(t, "SQRT", math_node(t, "ADD", math_node(t, "MULTIPLY", x, x), math_node(t, "MULTIPLY", y, y)))
    ang = math_node(t, "ARCTAN2", y, x)
    ring = new("ShaderNodeCombineXYZ")
    t.links.new(math_node(t, "MULTIPLY", math_node(t, "SUBTRACT", r, math_node(t, "MULTIPLY", z, 0.7)), 26.0), ring.inputs[0])
    t.links.new(math_node(t, "MULTIPLY", math_node(t, "SINE", ang), 2.2), ring.inputs[1])
    t.links.new(math_node(t, "MULTIPLY", math_node(t, "COSINE", ang), 2.2), ring.inputs[2])
    n = new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 1.0
    n.inputs["Detail"].default_value = 6
    n.inputs["Roughness"].default_value = 0.7
    t.links.new(ring.outputs[0], n.inputs["Vector"])
    bump = new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = 0.012
    t.links.new(n.outputs["Fac"], bump.inputs["Height"])
    t.links.new(bump.outputs[0], b.inputs["Normal"])
    span = new("ShaderNodeMapRange")
    span.inputs["To Min"].default_value = rough * 0.75
    span.inputs["To Max"].default_value = rough * 1.35
    t.links.new(n.outputs["Fac"], span.inputs["Value"])
    t.links.new(span.outputs[0], b.inputs["Roughness"])
    tan = new("ShaderNodeTangent", direction_type="RADIAL", axis="Z")
    t.links.new(tan.outputs[0], b.inputs["Tangent"])
    return m


def grained(name, color, rough, scale, dist, **more):
    m = material(name, color, rough, **more)
    t, b, new = nodes(m)
    co = new("ShaderNodeTexCoord")
    n = new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = 4
    t.links.new(co.outputs["Object"], n.inputs["Vector"])
    bump = new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.5
    bump.inputs["Distance"].default_value = dist
    t.links.new(n.outputs["Fac"], bump.inputs["Height"])
    t.links.new(bump.outputs[0], b.inputs["Normal"])
    return m


def worn(m, radius):
    """The edges of a real object are never perfect: light turns around them, also where two cuts meet."""
    t, b, new = nodes(m)
    edge = new("ShaderNodeBevel", samples=8)
    edge.inputs["Radius"].default_value = radius
    bump = b.inputs["Normal"].links[0].from_node
    t.links.new(edge.outputs[0], bump.inputs["Normal"])
    return m


BEZEL_METAL = brushed("bezel titanium", (0.62, 0.60, 0.575), 0.25, 0.22)
CAP = brushed("button titanium", (0.60, 0.58, 0.555), 0.27, 0.22)
SCREW = brushed("screw titanium", (0.66, 0.645, 0.62), 0.2, 0.15)
BODY = grained("blasted titanium", (0.52, 0.505, 0.485), 0.40, 22, 0.006, metal=1.0)
RUBBER = grained("strap", (0.050, 0.049, 0.047), 0.5, 7, 0.02)
for metal, radius in ((BEZEL_METAL, 0.08), (CAP, 0.10), (SCREW, 0.05), (BODY, 0.12)):
    worn(metal, radius)
RING = grained("dial ring", (0.004, 0.004, 0.0045), 0.4, 14, 0.002)
INK = material("print", (0.62, 0.62, 0.62), 0.5, Emission_Color=(1, 1, 1, 1), Emission_Strength=0.035)
GREY_INK = material("grey print", (0.26, 0.265, 0.275), 0.5, Emission_Color=(1, 1, 1, 1), Emission_Strength=0.012)
DARK = material("gap", (0.012, 0.012, 0.012), 0.6)
ENGRAVED = material("engraving", (0.10, 0.093, 0.085), 0.55, 0.8)


def display(glow, face):
    m = material("display", (1, 1, 1), 0.34)
    t, b, new = nodes(m)
    im = new("ShaderNodeTexImage", interpolation="Linear")
    im.image = bpy.data.images.load(os.path.abspath(face))
    t.links.new(im.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Specular IOR Level"].default_value = 0.12
    if glow:
        b.inputs["Base Color"].default_value = (0, 0, 0, 1)
        t.links.remove(b.inputs["Base Color"].links[0])
        t.links.new(im.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = glow
    return m


def glass():
    """Thin coated sapphire: what is behind stays clear, the coating gives a faint blue reflection."""
    m = bpy.data.materials.new("glass")
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    out, mix, clear, gloss, fres = (t.nodes.new("ShaderNode" + k) for k in ("OutputMaterial", "MixShader", "BsdfTransparent", "BsdfGlossy", "Fresnel"))
    clear.inputs[0].default_value = (0.985, 0.99, 0.985, 1)
    gloss.inputs["Color"].default_value = (0.86, 0.92, 1, 1)
    gloss.inputs["Roughness"].default_value = 0.012
    fres.inputs["IOR"].default_value = 1.42
    t.links.new(fres.outputs[0], mix.inputs[0])
    t.links.new(clear.outputs[0], mix.inputs[1])
    t.links.new(gloss.outputs[0], mix.inputs[2])
    t.links.new(mix.outputs[0], out.inputs[0])
    return m


# ---------------------------------------------------------------- shapes
def add(name, verts, faces, mat, smooth=True, angle=30):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.validate()
    o = bpy.data.objects.new(name, me)
    scene.collection.objects.link(o)
    me.materials.append(mat)
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        me.set_sharp_from_angle(angle=math.radians(angle))
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    return o


def rounded(points, radius=0.12, steps=5):
    """Round the corners of an open outline: a sharp edge catches no light."""
    out = [Vector(points[0])]
    for a, b, c in zip(points, points[1:], points[2:]):
        a, b, c = Vector(a), Vector(b), Vector(c)
        k = min(radius, (a - b).length * 0.45, (c - b).length * 0.45)
        p, q = b + (a - b).normalized() * k, b + (c - b).normalized() * k
        for i in range(steps + 1):
            u = i / steps
            out.append(p * (1 - u) ** 2 + b * 2 * u * (1 - u) + q * u ** 2)
    out.append(Vector(points[-1]))
    return out


def lathe(name, outline, mat, segments=256, shape=None, closed=False, **kw):
    """Turn (radius, height) points around z. shape(angle, r, z) may push the radius."""
    n = len(outline)
    verts = []
    for s in range(segments):
        a = 2 * math.pi * s / segments
        for r, z in outline:
            q = shape(a, r, z) if shape else r
            verts.append((q * math.sin(a), q * math.cos(a), z))
    faces = []
    for s in range(segments):
        u = (s + 1) % segments
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            faces.append((s * n + i, s * n + j, u * n + j, u * n + i))
    return add(name, verts, faces, mat, **kw)


def at(deg, r, z=0.0):
    a = math.radians(deg)
    return Vector((r * math.sin(a), r * math.cos(a), z))


def cut(o, cutters):
    for c in cutters:
        m = o.modifiers.new("cut", "BOOLEAN")
        m.object, m.operation, m.solver = c, "DIFFERENCE", "EXACT"
        m.use_hole_tolerant = True
        c.hide_render = True
        c.display_type = "WIRE"
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    o.modifiers.clear()
    o.data = me
    me.set_sharp_from_angle(angle=math.radians(30))
    for c in cutters:
        bpy.data.objects.remove(c)


# inside to outside: lip, narrow flat ring, wide brushed slope, upright side
BEZEL = rounded([(20.40, -1.3), (20.40, 0.10), (20.58, 0.28), (21.62, 0.20), (22.80, -0.62), (23.05, -0.95), (23.05, -3.0), (22.7, -3.3)], 0.20, 6)


def text(body, size, mat, place, spacing=1.0, inward=False, r=20.0, deg=0.0, depth=0.012, surface=None, wide=1.0):
    """Words bent along a circle. inward: read from the centre, for the lower half."""
    c = bpy.data.curves.new(body, "FONT")
    c.body, c.size, c.align_x, c.align_y, c.space_character = body, size, "CENTER", "CENTER", spacing
    c.resolution_u = 6
    if FONT:
        c.font = bpy.data.fonts.load(FONT, check_existing=True)
    o = bpy.data.objects.new(body, c)
    scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > size * 0.15], cuts=2)
    side = -1 if inward else 1
    for v in bm.verts:
        a = math.radians(deg) + side * v.co.x * wide / r
        q = r + side * v.co.y
        v.co = (q * math.sin(a), q * math.cos(a), (surface if surface is not None else place) + depth)
    bm.to_mesh(me)
    bm.free()
    me.materials.clear()
    me.materials.append(mat)
    o = bpy.data.objects.new(body, me)
    scene.collection.objects.link(o)
    return o


def tick(deg, r0, r1, w, z, mat):
    a = math.radians(deg)
    d, s = Vector((math.sin(a), math.cos(a), 0)), Vector((math.cos(a), -math.sin(a), 0)) * w / 2
    up = Vector((0, 0, z))
    add("tick", [d * r0 - s + up, d * r0 + s + up, d * r1 + s + up, d * r1 - s + up], [(0, 1, 2, 3)], mat, smooth=False)


def prism(name, outline, z0, z1, mat, bevel=0.0):
    n = len(outline)
    verts = [(x, y, z0) for x, y in outline] + [(x, y, z1) for x, y in outline]
    faces = [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    o = add(name, verts, faces, mat)
    if bevel:
        soften(o, bevel)
    return o


def soften(o, width, angle=25):
    """Machined metal has no sharp edge: a thin bevel that catches the light, the faces stay flat."""
    m = o.modifiers.new("bevel", "BEVEL")
    m.width, m.segments, m.limit_method, m.angle_limit, m.use_clamp_overlap = width, 4, "ANGLE", math.radians(angle), True
    w = o.modifiers.new("flat faces", "WEIGHTED_NORMAL")
    w.keep_sharp, w.weight = False, 100
    o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
    for e in o.data.edges:
        e.use_edge_sharp = False


def slice_off(o, co, no):
    """Mill a flat face: all that is beyond the plane goes."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    got = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_outer=True)
    edges = [e for e in got["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
    if edges:
        bmesh.ops.holes_fill(bm, edges=edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()


def outward(deg, r, z):
    """Lays what was turned along z on its side, facing away from the watch: x along the case, y up."""
    d = at(deg, 1)
    turn = Matrix((Vector((d.y, -d.x, 0)), Vector((0, 0, 1)), d)).transposed().to_4x4()
    return Matrix.Translation(at(deg, r, z)) @ turn


# ---------------------------------------------------------------- the watch
def watch(glow, face):
    # display, 280 pixels across
    h = 35.56 / 2
    o = add("display", [at(d, h - 0.01, -0.62) for d in range(360)], [tuple(range(360))], display(glow, face), smooth=False)
    uv = o.data.uv_layers.new()
    for loop in o.data.loops:
        x, y, _ = o.data.vertices[loop.vertex_index].co
        uv.data[loop.index].uv = ((x + h) / (2 * h), (y + h) / (2 * h))
    dial()
    lathe("glass", rounded([(0.001, 0.0), (20.1, 0.0), (20.36, -0.24)], 0.08, 4), glass(), segments=256)
    bezel()
    body()
    guard()
    for deg in BUTTONS:
        button(deg)
    strap()


def dial():
    top = -0.5
    lathe("dial ring", [Vector((17.74, -0.7)), Vector((17.74, top)), Vector((20.5, top))], RING)
    words = {0: ("60", 3.5, False), 120: ("20", 3.5, True), 180: ("GARMIN", 10.5, True), 240: ("40", 3.5, True), 300: ("50", 3.5, False)}
    for deg, (word, room, inward) in words.items():
        if word == "GARMIN":
            text(word, 1.5, INK, 0, r=19.12, deg=deg, inward=inward, wide=1.5, spacing=1.05, surface=top)
        else:
            text(word, 1.42, INK, 0, r=19.12, deg=deg, inward=inward, wide=1.22, spacing=1.05, surface=top)
    marks = (30, 60, 90, 150, 210, 270, 330)
    for i in range(240):
        deg = i * 1.5
        if all(abs(off(deg, d)) > room for d, (_, room, _) in words.items()) and all(abs(off(deg, d)) > 3 for d in marks):
            tick(deg, 18.95, 19.45, 0.09, top + 0.01, GREY_INK)
    for d in marks:
        if d == 60:
            tick(d, 18.86, 19.42, 1.45, top + 0.01, INK)
            continue
        for a, b in ((18.86, 18.95), (19.33, 19.42)):
            tick(d, a, b, 1.45, top + 0.01, INK)
        for s in (-1, 1):
            tick(d + s * math.degrees(0.68 / 19.1), 18.86, 19.42, 0.09, top + 0.011, INK)


def off(d, c):
    return (d - c + 180) % 360 - 180


def bezel():
    ring = lathe("bezel", BEZEL + [Vector((21.6, -3.3)), Vector((20.9, -2.4))], BEZEL_METAL, segments=720, closed=True)
    notches = []
    for deg in range(0, 360, 60):
        half = math.degrees((0.95 if deg % 180 == 0 else 0.85) / 23)
        # follows the outline: a hair deep on the flat ring, more on the slope and the side
        low = [(21.1, 0.60), (21.1, 0.17), (21.55, 0.13), (21.62, -0.02), (22.62, -0.72), (22.84, -1.02), (22.84, -3.6), (24, -3.6), (24, 0.60)]
        steps, verts = 6, []
        for i in range(steps + 1):
            for q, z in low:
                verts.append(at(deg - half + 2 * half * i / steps, q, z))
        n = len(low)
        faces = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(steps) for j in range(n)]
        notches.append(add("notch", verts, faces + [tuple(range(n)), tuple(range(steps * n, steps * n + n))], BEZEL_METAL))
    bpy.context.view_layer.update()
    cut(ring, notches)
    lathe("neck", [(22.35, -2.6), (22.35, -4.2)], DARK)


def body():
    """One block of titanium, milled flat on every side, open between the lugs."""
    half = [(11.7, 25.5), (15.0, 23.75), (20.6, 11.8), (22.4, 6.0), (22.9, 0), (22.4, -6.0), (20.6, -11.8), (15.0, -23.75), (11.7, -25.5)]
    o = prism("body", half + [(-x, y) for x, y in reversed(half)], -13.6, -3.7, BODY)
    for e in (1, -1):
        slice_off(o, (0, 17.3 * e, -3.7), Vector((0, 0.62 * e, 0.78)))          # the lugs go down with the wrist
        slice_off(o, (0, 25.5 * e, -11.0), Vector((0, 0.90 * e, 0.43)))         # and end with a small face
        slice_off(o, (0, 20.0 * e, -13.6), Vector((0, 0.13 * e, -0.99)))
        for hand in (1, -1):
            n = Vector((0.905 * hand, 0.425 * e, 0))
            edge = Vector((15.0 * hand, 23.75 * e, 0))
            slice_off(o, edge + Vector((0, 0, -6.1)), (n * 0.72 + Vector((0, 0, 0.69))).normalized())      # the shoulder
            slice_off(o, edge + Vector((0, 0, -12.2)), (n * 0.6 - Vector((0, 0, 0.8))).normalized())
    for hand in (1, -1):
        slice_off(o, Vector((22.85 * hand, 0, -5.0)), Vector((0.70 * hand, 0, 0.71)))
        slice_off(o, Vector((22.85 * hand, 0, -11.6)), Vector((0.6 * hand, 0, -0.8)))
    soften(o, 0.24)         # before the holes: their small edges would hold the bevel back
    cutters = []
    for e in (1, -1):
        cutters.append(prism("between the lugs", [(-11.75, 18.2 * e), (11.75, 18.2 * e), (11.75, 30 * e), (-11.75, 30 * e)], -20, 2, BODY))
    for x, y in SCREWS:
        c = lathe("pocket", [(0.0001, -6.75), (1.26, -6.75), (1.26, 0), (0.0001, 0)], BODY, segments=96)
        c.location = (x, y, 0)
        cutters.append(c)
    for deg in (-75, 255):      # two shallow panels between the buttons of the left side
        c = prism("panel", [(-1.75, -1.5), (1.75, -1.5), (1.75, 1.5), (-1.75, 1.5)], 0, 4, BODY)
        c.matrix_world = outward(deg, 22.75 if deg == -75 else 22.75, -8.2)
        cutters.append(c)
    bpy.context.view_layer.update()
    cut(o, cutters)
    soften(o, 0.16)
    for k, (x, y) in enumerate(SCREWS):
        screw(Matrix.Translation((x, y, -6.2)), 17 + k * 41, 1.08)
    lathe("back", rounded([(21.5, -13.3), (21.2, -14.0), (14.2, -14.4), (12.0, -16.0), (11.2, -16.3), (10.9, -16.0), (0.001, -16.0)], 0.3), BEZEL_METAL)
    # the heart rate sensor, under black glass
    lathe("sensor", [(10.9, -15.9), (10.8, -16.35), (9.5, -16.62), (7, -16.9), (4, -17.08), (0.001, -17.15)], material("sensor glass", (0.006, 0.006, 0.008), 0.06))


def screw(place, turn, R=1.08):
    """A torx head. The rings of the mesh follow the star, so its walls are clean."""
    seg = 240
    star = [R * (0.50 + 0.08 * math.cos(6 * (2 * math.pi * j / seg + math.radians(turn)))) for j in range(seg)]
    # (share of the way from the star to the rim, height), from the bottom of the socket to the side of the head
    rings = [(None, -0.32), (0.0, -0.32), (0.0, 0.34), (0.05, 0.38), (0.12, 0.40), (0.72, 0.40), (0.88, 0.36), (0.97, 0.27), (1.0, 0.16), (1.0, -0.7)]
    verts, faces = [], []
    for u, z in rings:
        for j in range(seg):
            a = 2 * math.pi * j / seg
            q = 0.001 if u is None else star[j] + (R - star[j]) * u
            verts.append((q * math.cos(a), q * math.sin(a), z))
    for i in range(len(rings) - 1):
        for j in range(seg):
            k = (j + 1) % seg
            faces.append((i * seg + j, i * seg + k, (i + 1) * seg + k, (i + 1) * seg + j))
    o = add("screw", verts, faces, SCREW, angle=35)
    o.data.materials.append(DARK)
    for f in o.data.polygons:
        if all(verts[v][2] < 0.35 and math.hypot(*verts[v][:2]) < 0.62 * R for v in f.vertices):
            f.material_index = 1
    o.matrix_world = place


def button(deg):
    """A round cap with a knurled side, on a thinner neck."""
    groove = [(1.3, 1.62), (1.22, 1.52), (1.08, 1.52), (1.0, 1.62)] if deg == 60 else []       # START has a ring on its face
    cap = rounded([(2.15, -0.02), (2.46, 0.0), (2.52, 0.12), (2.52, 1.25), (2.2, 1.62)] + groove + [(0.001, 1.62)], 0.12, 4)
    knurl = lambda a, r, z: r - (0.045 * (0.5 + 0.5 * math.cos(72 * a)) if r > 2.45 and 0.1 < z < 1.3 else 0)  # noqa: E731
    parts = [lathe("button", cap, CAP, segments=720, shape=knurl),
             lathe("button neck", [(2.2, -3.5), (2.2, 0.05)], CAP, segments=96),
             lathe("button seat", rounded([(2.2, -0.75), (2.95, -0.75), (2.95, -3.5)], 0.15), BODY, segments=128)]
    for o in parts:
        o.matrix_world = outward(deg, 23.75, -8.3)


def guard():
    """The plate that covers the sensor on the right, held by two screws."""
    outer = [(23.35, 9.0), (23.85, 8.4), (24.75, 4.7), (24.42, 3.5), (24.5, 0), (24.28, -3.4), (23.55, -7.0), (22.85, -9.0)]
    inner = [(21.8, -9.0), (22.4, -5), (22.6, 0), (22.4, 5), (21.8, 9.0)]
    o = prism("guard", outer + inner, -11.0, -5.7, CAP)
    soften(o, 0.28)
    pockets = []
    for deg, r in ((72.5, 24.35), (105.5, 24.0)):
        c = lathe("pocket", [(0.0001, -0.62), (1.18, -0.62), (1.18, 2), (0.0001, 2)], CAP, segments=96)
        c.matrix_world = outward(deg, r, -8.35)
        pockets.append(c)
    hole = lathe("microphone", [(0.0001, -0.8), (0.3, -0.8), (0.3, 2), (0.0001, 2)], CAP, segments=48)
    hole.matrix_world = outward(78.8, 24.5, -8.1)
    bpy.context.view_layer.update()
    cut(o, pockets + [hole])
    soften(o, 0.22)
    o.data.materials.clear()
    o.data.materials.append(BODY)
    for deg, r in ((72.5, 23.75), (105.5, 23.4)):
        screw(outward(deg, r, -8.35), 11, 1.0)
    # the name, engraved: read from the side, along the plate
    c = bpy.data.curves.new("FENIX", "FONT")
    c.body, c.size, c.align_x, c.align_y, c.space_character = "FĒNIX", 2.0, "CENTER", "CENTER", 1.18
    if FONT:
        c.font = bpy.data.fonts.load(FONT, check_existing=True)
    w = bpy.data.objects.new("FENIX", c)
    scene.collection.objects.link(w)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(w.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(w)
    side = [(x, y) for x, y in outer]
    ys, xs = [y for _, y in reversed(side)], [x for x, _ in reversed(side)]
    for v in me.vertices:
        y = -0.3 + v.co.x * 1.05
        v.co = (float(np.interp(y, ys, xs)) + 0.015, y, -8.45 + v.co.y)
    me.materials.clear()
    me.materials.append(ENGRAVED)
    scene.collection.objects.link(bpy.data.objects.new("FENIX", me))


# The band is drawn flat, then bent around the wrist: x across, s along (degrees, from twelve o'clock over the back to six), h outwards.
WRIST, THICK, WIDE = 30.0, 3.3, 11.45
START = math.degrees(math.asin(19.4 / WRIST))
OVER = 3.95                                 # the long side lies this much above the short one


def bend(x, s, h):
    a, zc = math.radians(s), -7.4 - WRIST * math.cos(math.radians(START))
    return Vector((x, (WRIST + h) * math.sin(a), zc + (WRIST + h) * math.cos(a)))


def ramp(v, a, b):
    u = min(1, max(0, (v - a) / (b - a)))
    return u * u * (3 - 2 * u)


def sweep(name, sections, mat, closed=False, **kw):
    """Joins sections of the same number of points."""
    n, m = len(sections[0]), len(sections)
    faces = [(i * n + j, i * n + (j + 1) % n, (i + 1) % m * n + (j + 1) % n, (i + 1) % m * n + j) for i in range(m if closed else m - 1) for j in range(n)]
    if not closed:
        faces += [tuple(range(n)), tuple(range((m - 1) * n, m * n))]
    return add(name, [v for s in sections for v in s], faces, mat, **kw)


def ribbon(name, a, b, height, width):
    """One side of the band, from a to b degrees."""
    T, sections = THICK, []
    for s in np.linspace(a, b, int(abs(b - a) * 1.2)):
        W, h = width(s), height(s)
        side = rounded([(0, -T / 2), (W - 0.7, -T / 2), (W, -T / 2 + 0.7), (W, T / 2 - 1.0), (W - 0.8, T / 2 - 0.25), (W - 2.1, T / 2 - 0.12),
                        (W - 2.5, T / 2 + 0.32), (0, T / 2 + 0.32)], 0.45, 5)
        sections.append([bend(v.x, s, h + v.y) for v in side + [Vector((-v.x, v.y)) for v in reversed(side[1:-1])]])
    return sweep(name, sections, RUBBER, angle=50)


def pierce(o, places, height):
    """The slots: one row, 7.6 x 1.4 mm."""
    slots = []
    for s in places:
        q = np.linspace(0.001, 2 * math.pi, 40, endpoint=False)
        c = prism("slot", [(math.cos(v) * 0.7 + math.copysign(3.1, math.cos(v)), math.sin(v) * 0.7) for v in q], -3, 3, RUBBER)
        c.matrix_world = Matrix.Translation(bend(0, s, height(s))) @ Matrix.Rotation(-math.radians(s), 4, "X")
        slots.append(c)
    bpy.context.view_layer.update()
    cut(o, slots)


def strap():
    """The silicone band of Garmin, 26 mm, closed: the short side with the buckle comes from twelve o'clock, the long one from six."""
    flat = lambda s: 0.0                                                   # noqa: E731
    over = lambda s: OVER * (1 - ramp(s, 182, 203))                        # noqa: E731
    tip = lambda s: WIDE - 3.6 * (1 - ramp(s, 103, 128)) - (3.0 * (1 - math.sqrt(1 - (1 - (s - 104) / 5) ** 2)) if s < 109 else 0)  # noqa: E731
    pitch = math.degrees(4.36 / WRIST)
    short = ribbon("strap short", START, 181.6, flat, lambda s: WIDE)
    pierce(short, [START + math.degrees(v / WRIST) for v in (25.6, 30.0, 34.3, 47.4, 60.5)], flat)
    long = ribbon("strap long", 104, 360 - START, over, tip)
    pierce(long, [187.6 + pitch * k for k in range(-9, 11)], over)
    for s in (118.5, 141):
        keeper(s)
    buckle()


def keeper(at_s):
    """A loop of the same silicone, around both sides of the band."""
    half, w = math.degrees(3.6 / WRIST), WIDE + 0.2
    low, high = -THICK / 2 - 0.15, OVER + THICK / 2 + 0.45

    def ring(d, r):
        pts = []
        for cx, cy, q in ((w + d - r, high + d - r, 0), (-w - d + r, high + d - r, 90), (-w - d + r, low - d * 0.7 + r, 180), (w + d - r, low - d * 0.7 + r, 270)):
            pts += [(cx + r * math.cos(math.radians(q + k * 11.25)), cy + r * math.sin(math.radians(q + k * 11.25))) for k in range(9)]
        return pts
    inner, mid, outer = ring(0, 0.5), ring(1.1, 1.5), ring(1.4, 1.8)
    e = math.degrees(0.35 / WRIST)
    sections = [(inner, -half), (mid, -half)] + [(outer, v) for v in np.linspace(-half + e, half - e, 9)] + [(mid, half), (inner, half)]
    sweep("strap keeper", [[bend(x, at_s + ds, h) for x, h in pts] for pts, ds in sections], RUBBER, closed=True, angle=40)


def buckle():
    """The fermoir: a bent titanium frame around the band, and one wide tongue through a slot."""
    metal = grained("buckle titanium", (0.60, 0.585, 0.56), 0.27, 30, 0.003, metal=1.0)
    mm = 180 / math.pi / WRIST
    pin, end, X, corner = 175.5, 204.0, WIDE + 1.95, 3.4
    # along the frame, in mm from the pin: up one side, across, down the other
    L = (end - pin) / mm
    path = [(-X, v) for v in np.linspace(-1.6, L - corner, 22)]
    path += [(-X + corner - corner * math.cos(q), L - corner + corner * math.sin(q)) for q in np.linspace(0, math.pi / 2, 14)[1:]]
    path += [(v, L) for v in np.linspace(-X + corner, 0, 14)[1:]]
    path += [(-x, v) for x, v in reversed(path[:-1])]
    rise = lambda v: 0.7 + 2.75 * ramp(v, 0, L * 0.92)                     # noqa: E731
    sections = []
    for i, (x, v) in enumerate(path):
        (x0, v0), (x1, v1) = path[max(0, i - 1)], path[min(len(path) - 1, i + 1)]
        d = Vector((x1 - x0, v1 - v0)).normalized()
        n = Vector((-d.y, d.x))                                            # to the outside of the frame
        front = ramp(abs(d.x), 0.2, 1)
        out, inn, tall = 1.2 + 0.7 * front, 1.15 + 0.75 * front, 1.15
        if v < 0:
            tall *= math.sqrt(max(0.15, 1 - (v / 1.75) ** 2))              # the ends are round
        outline = [(-inn, -tall), (out, -tall), (out, tall * 0.35), (out - 0.75, tall), (-inn, tall)]
        ring = rounded([Vector(((-inn + out) / 2, -tall))] + [Vector(q) for q in outline[1:]] + [Vector(outline[0]), Vector(((-inn + out) / 2, -tall))], 0.28, 3)[:-1]
        sections.append([bend(x + n.x * q.x, pin + (v + n.y * q.x) * mm, rise(v) + q.y) for q in ring])
    sweep("buckle", sections, metal, angle=32)
    # the pin the frame and the tongue turn on, its heads flush in the frame
    for name, r, w in (("buckle pin", 0.75, X + 1.0), ("buckle pin head", 0.55, X + 1.28)):
        c = [[bend(x, pin + r * math.cos(q) * mm, 0.7 + r * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 32, endpoint=False)] for x in (-w, w)]
        sweep(name, c, metal)
    # the tongue comes up through the slot and rests on the frame
    knots = [(pin + 3, 0.7), (182.5, 1.2), (185.5, 2.4), (188.2, 4.6), (190.5, 5.35), (195, 5.4), (201, 5.3), (end + 2.6, 5.2)]
    s, h = (np.array(k) for k in zip(*knots))
    fine = np.linspace(s[0], s[-1], 70)
    line = np.interp(fine, s, h)
    for _ in range(3):
        line[1:-1] = (line[:-2] + 2 * line[1:-1] + line[2:]) / 4
    sections = []
    for q, v in zip(fine, line):
        w, t = 3.05, 0.62
        shut = ramp((s[-1] - q) / mm, 0, 0.9)
        w, t = w - 0.5 * (1 - shut), t * (0.35 + 0.65 * shut)
        side = rounded([Vector((0, -t)), Vector((w, -t)), Vector((w, t * 0.4)), Vector((w - 0.45, t)), Vector((0, t))], 0.2, 3)
        sections.append([bend(p.x, q, v + p.y) for p in side + [Vector((-p.x, p.y)) for p in reversed(side[1:-1])]])
    sweep("buckle tongue", sections, metal, angle=32)


# ---------------------------------------------------------------- light and camera
def panel(name, pos, look, size, strength, color=(1, 1, 1), soft=True, edge=7.0):
    """A softbox: brighter in its middle, so reflections fade instead of ending."""
    w, h = size
    o = add(name, [(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [(0, 1, 2, 3)], bpy.data.materials.new(name), smooth=False)
    uv = o.data.uv_layers.new()
    for loop, c in zip(uv.data, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop.uv = c
    m = o.data.materials[0]
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    out, em = t.nodes.new("ShaderNodeOutputMaterial"), t.nodes.new("ShaderNodeEmission")
    em.inputs[0].default_value = (*color, 1)
    em.inputs[1].default_value = strength
    if soft:
        co, xyz = t.nodes.new("ShaderNodeTexCoord"), t.nodes.new("ShaderNodeSeparateXYZ")
        t.links.new(co.outputs["UV"], xyz.inputs[0])
        fade = None
        for axis in (0, 1):
            v = math_node(t, "MULTIPLY", xyz.outputs[axis], math_node(t, "SUBTRACT", 1.0, xyz.outputs[axis]))
            v = math_node(t, "MINIMUM", math_node(t, "MULTIPLY", v, edge), 1.0)
            fade = v if fade is None else math_node(t, "MULTIPLY", fade, v)
        t.links.new(math_node(t, "MULTIPLY", fade, strength), em.inputs[1])
    t.links.new(em.outputs[0], out.inputs[0])
    o.location = pos
    o.rotation_euler = (Vector(look) - Vector(pos)).to_track_quat("Z", "Y").to_euler()
    o.visible_camera = False
    return o


def camera(pos, look, lens, focus, fstop=None, opening=None, roll=0.0, shift=(0, 0)):
    c = bpy.data.cameras.new("camera")
    c.lens, c.clip_start, c.clip_end = lens, 0.5, 5000
    c.shift_x, c.shift_y = shift
    c.dof.use_dof = True
    c.dof.aperture_fstop = fstop or lens * 1e-3 / (2 * opening)  # opening: radius of the lens opening, in mm
    c.dof.aperture_blades = 0
    o = bpy.data.objects.new("camera", c)
    scene.collection.objects.link(o)
    o.location = pos
    d = Vector(look) - Vector(pos)
    o.rotation_euler = (d.to_track_quat("-Z", "Y") @ Matrix.Rotation(math.radians(roll), 3, "Z").to_quaternion()).to_euler()
    c.dof.focus_distance = (Vector(focus) - Vector(pos)).dot(d.normalized())
    scene.camera = o


def world(color, strength):
    w = scene.world = bpy.data.worlds.new("world")
    w.use_nodes = True
    b = w.node_tree.nodes["Background"]
    b.inputs[0].default_value = (*color, 1)
    b.inputs[1].default_value = strength


# Studio, in the dark: the watch stands up, thin strips of light draw the metal, the screen is lit.
# lean: how far it leans back, turn: to the side, set: where it stands. The whole bracelet stays in the frame, except very close.
# cards: (side, height, size, strength), side in degrees from the camera, negative to the left; beyond 90 it is behind the watch.
SHOTS = {
    "front": dict(lean=6, turn=0, cam=dict(pos=(0, -620, 30), look=(0, 0, 0), lens=215, opening=17, focus=(0, 0, 0)),
                  cards=[(-74, 40, (150, 280), 6), (74, 20, (80, 260), 3), (-125, 30, (60, 240), 15), (125, 30, (60, 240), 15), (-40, 700, (300, 300), 7), (0, -520, (300, 200), 5), (180, 230, (150, 60), 11)]),
    "three-quarter": dict(lean=9, turn=-32, floor=True, cam=dict(pos=(0, -560, 75), look=(9, 14, -5), lens=172, opening=15, focus=(0, 0, 0)),
                          cards=[(-125, 40, (150, 260), 8), (-10, 600, (420, 300), 9), (38, 30, (70, 240), 3), (112, 40, (110, 260), 5), (175, 230, (170, 70), 22)]),
    # the right side: buttons, plate, lugs
    "profile": dict(lean=12, turn=-60, floor=True, cam=dict(pos=(0, -420, 48), look=(16, 14, -5), lens=112, opening=9, focus=(6, -16, 0)),
                    cards=[(-150, 420, (160, 160), 10), (-62, 40, (40, 240), 2.5), (10, 600, (420, 300), 9), (56, 40, (110, 260), 3.6), (-35, 40, (50, 240), 2), (178, 230, (170, 70), 20)]),
    # very close, from the side, lying flat
    "macro": dict(lean=90, turn=0, cam=dict(pos=(66, -62, 58), look=(7.5, -4.0, -0.8), lens=100, opening=0.95, focus=(5.0, -4.5, -0.6)),
                  cards=[(-133, 16, (300, 26), 10), (47, 420, (560, 80), 8), (-35, 40, (60, 200), 5), (128, 34, (60, 200), 6), (47, 150, (160, 90), 3)]),
    # from behind: the buckle
    "clasp": dict(lean=10, turn=-154, floor=True, cam=dict(pos=(0, -520, 62), look=(15, -20, -5), lens=165, opening=8, focus=(27, -56, -8)),
                  cards=[(-100, 60, (150, 260), 9), (-30, 90, (60, 240), 2.5), (0, 600, (420, 300), 9), (62, 40, (90, 260), 5), (125, 40, (70, 260), 14), (180, 230, (170, 70), 22)]),
    # three watches, three themes: the landscape pictures
    "trio": dict(lean=8, turn=0, floor=True, wide=True, sets=[((0, 0, 0), 0), ((-54, 62, 0), 24), ((54, 62, 0), -24)],
                 cam=dict(pos=(0, -640, 70), look=(0, 20, -6), lens=118, opening=6, focus=(0, 0, 0)),
                 cards=[(-78, 40, (170, 280), 8), (78, 30, (120, 260), 6), (0, 700, (520, 340), 10), (-125, 40, (60, 260), 14), (125, 40, (60, 260), 14), (180, 240, (220, 60), 13)]),
    # side by side, facing the camera
    "lineup": dict(lean=6, turn=0, floor=True, wide=True, sets=[((0, 0, 0), 0), ((-61, 0, 0), 0), ((61, 0, 0), 0)],
                   cam=dict(pos=(0, -1150, 60), look=(0, 0, -4), lens=192, opening=9, focus=(0, 0, 0)),
                   cards=[(-78, 40, (170, 280), 7), (78, 30, (120, 260), 5), (0, 700, (620, 340), 10), (-125, 40, (60, 260), 14), (125, 40, (60, 260), 14), (180, 240, (320, 60), 11)]),
    # for the store, hanging in the dark: the five themes, the four orders of the discs
    "themes": dict(lean=6, turn=0, sets=[((-65, 0, 46), 0), ((0, 0, 46), 0), ((65, 0, 46), 0), ((-32.5, 0, -46), 0), ((32.5, 0, -46), 0)],
                   cam=dict(pos=(0, -1150, 20), look=(0, 0, 7), lens=182, opening=9, focus=(0, 0, 0)),
                   cards=[(-74, 40, (170, 340), 6), (74, 20, (110, 320), 4), (-125, 30, (60, 300), 15), (125, 30, (60, 300), 15), (-40, 700, (360, 360), 7), (0, -520, (300, 200), 5), (180, 230, (320, 60), 11)]),
    "orders": dict(lean=6, turn=0, sets=[((-40, 0, 46), 0), ((40, 0, 46), 0), ((-40, 0, -46), 0), ((40, 0, -46), 0)],
                   cam=dict(pos=(0, -1150, 20), look=(0, 0, 7), lens=182, opening=9, focus=(0, 0, 0)),
                   cards=[(-74, 40, (170, 340), 6), (74, 20, (110, 320), 4), (-125, 30, (60, 300), 15), (125, 30, (60, 300), 15), (-40, 700, (360, 360), 7), (0, -520, (300, 200), 5), (180, 230, (320, 60), 11)]),
}


def stand(s, face, spot=(0, 0, 0), turn=0):
    before = set(scene.objects)
    watch(1.03, face)
    hold = bpy.data.objects.new("watch", None)
    scene.collection.objects.link(hold)
    bpy.context.view_layer.update()
    for o in set(scene.objects) - before - {hold}:
        o.parent = hold
    hold.matrix_world = Matrix.Translation(spot) @ Matrix.Rotation(math.radians(s["turn"] + turn), 4, "Z") @ Matrix.Rotation(math.radians(90 - s["lean"]), 4, "X")


def studio(shot):
    s = SHOTS[shot]
    for i, (spot, turn) in enumerate(s.get("sets", [((0, 0, 0), 0)])):
        stand(s, A.face[i % len(A.face)], spot, turn)
    bpy.context.view_layer.update()
    world((0.92, 0.95, 1.0), 0.02)
    for i, (side, up, size, strength) in enumerate(s["cards"]):
        a = math.radians(side)
        panel(f"card {i}", (240 * math.sin(a), -240 * math.cos(a), up), (0, 15, 0), size, strength, (1.0, 0.985, 0.965))
    # a breath of light behind, so the bracelet stands out of the black
    b = panel("backdrop", (0, 420, 20), (0, -600, 30), (560, 560), 0.030, (0.90, 0.94, 1.0), edge=4.0)
    b.visible_camera = True
    if s.get("floor"):
        z = min((o.matrix_world @ v.co).z for o in scene.objects if o.name.startswith("strap") for v in o.data.vertices)
        m = grained("stone", (0.012, 0.012, 0.0125), 0.24, 0.12, 0.15)
        add("floor", [(-900, -900, z), (900, -900, z), (900, 415, z), (-900, 415, z)], [(0, 1, 2, 3)], m, smooth=False)
    camera(**s["cam"])
    scene.camera.data.lens *= A.zoom
    scene.camera.data.shift_y -= A.rise


def check():
    """Flat front view in even light, to lay over Garmin's image."""
    watch(0.92, A.face[0])
    world((1, 1, 1), 0.8)
    panel("key", (-300, 300, 900), (0, 0, 0), (500, 500), 5)
    camera((0, 0, 4000), (0, 0, 0), 1800, (0, 0, 0), opening=0.01)


def render(shot):
    dark = shot != "check"
    r = scene.render
    r.engine = "CYCLES"
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = "METAL"
    p.get_devices()
    for d in p.devices:
        d.use = d.type == "METAL"
    c = scene.cycles
    c.device, c.samples, c.use_denoising, c.denoiser = "GPU", A.samples, True, "OPENIMAGEDENOISE"
    c.use_adaptive_sampling, c.adaptive_threshold = True, 0.01
    c.max_bounces, c.transparent_max_bounces = 10, 12
    c.sample_clamp_indirect = 6
    r.resolution_x, r.resolution_y = A.width, A.width * 2 // 3 if SHOTS.get(shot, {}).get("wide") else A.width * 5 // 4
    if A.ratio:
        a, b = map(float, A.ratio.split(":"))
        r.resolution_y = round(A.width * b / a)
    r.resolution_percentage = 100
    scene.view_settings.view_transform = "Khronos PBR Neutral"  # made for products: keeps the colours of the screen
    r.image_settings.file_format = "PNG"
    r.image_settings.color_depth = "16"
    out = os.path.abspath(A.out)
    r.filepath = out
    if dark:        # a negative: the light itself, for develop.py
        r.image_settings.file_format = "OPEN_EXR"
        r.image_settings.color_depth, r.image_settings.exr_codec = "16", "ZIP"
    if A.save:
        for m in list(bpy.data.meshes) + list(bpy.data.materials):
            if not m.users:
                (bpy.data.meshes if isinstance(m, bpy.types.Mesh) else bpy.data.materials).remove(m)
        bpy.ops.file.pack_all()
        bpy.context.preferences.filepaths.save_version = 0      # no .blend1 copies
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(A.save), compress=True)
    bpy.ops.render.render(write_still=True)


if A.shot == "check":
    check()
else:
    studio(A.shot)
render(A.shot)
