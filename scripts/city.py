"""Renders the contribution calendar as a snowbound stone city at night (Blender Cycles, CPU).

usage: python city.py calendar.json out.webp     needs: pip install bpy
calendar.json is a list of [week, weekday, count].
"""
import bpy, json, math, os, random, sys
from mathutils import Vector, noise

days, out = json.load(open(sys.argv[1])), sys.argv[2]
rnd = random.Random(4)
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
top = max(n for *_, n in days) or 1
hot = sorted((n for *_, n in days), reverse=True)[9]


class Tree:
    def __init__(s, t): s.t = t; t.nodes.clear()
    def __call__(s, kind, out=0, **k):
        n = s.t.nodes.new("ShaderNode" + kind)
        for a in [a for a in k if a.startswith("p_")]: setattr(n, a[2:], k.pop(a))
        for a, v in k.items():
            i = n.inputs[int(a[1:]) if a[0] == "_" else a.replace("_", " ")]
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, i)
            else: i.default_value = v
        return n.outputs[out] if n.outputs else n
    def ramp(s, f, a, b, ca=(0, 0, 0, 1), cb=(1, 1, 1, 1)):
        n = s.t.nodes.new("ShaderNodeValToRGB"); s.t.links.new(f, n.inputs[0]); e = n.color_ramp.elements
        e[0].position, e[0].color, e[1].position, e[1].color = a, ca, b, cb
        return n.outputs[0]
    def mix(s, f, a, b): return s("Mix", 2, p_data_type="RGBA", _0=f, _6=a, _7=b)


def material(name, build):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = Tree(m.node_tree)
    t("OutputMaterial", Surface=build(t)); return m


def stone(t):
    uv, obj = t("TexCoord", 2), t("TexCoord", 3)
    b = t.t.nodes.new("ShaderNodeTexBrick"); t.t.links.new(uv, b.inputs[0])
    for k, v in dict(Color1=(.21, .2, .2, 1), Color2=(.09, .09, .1, 1), Mortar=(.02, .02, .022, 1), Scale=1.).items(): b.inputs[k].default_value = v
    b.inputs["Mortar Size"].default_value = .012; b.inputs["Brick Width"].default_value = .21; b.inputs["Row Height"].default_value = .1
    n = t("TexNoise", Vector=obj, Scale=7., Detail=5., Roughness=.7)
    col = t("Mix", 2, p_data_type="RGBA", p_blend_type="MULTIPLY", _0=1., _6=b.outputs[0], _7=t.ramp(n, .3, .7, (.45, .45, .45, 1), (1.25, 1.2, 1.1, 1)))
    z = t("SeparateXYZ", 2, _0=t("NewGeometry", 1))
    snow = t.ramp(t("Math", _0=z, _1=t("Math", p_operation="MULTIPLY_ADD", _0=n, _1=.7, _2=-.35)), .55, .72)
    h = t("Math", p_operation="MULTIPLY_ADD", _0=b.outputs[1], _1=-.8, _2=n)
    return t("BsdfPrincipled", **{"Base Color": t.mix(snow, col, (.74, .81, .9, 1)), "Roughness": .85, "Normal": t("Bump", Strength=.6, Distance=.02, Height=h)})


def snowf(t):
    o = t("TexCoord", 3); z = t("SeparateXYZ", 2, _0=t("NewGeometry", 1)); n, g = t("TexNoise", Vector=o, Scale=1.1, Detail=8., Roughness=.6), t("TexNoise", Vector=o, Scale=45., Detail=3.)
    return t("BsdfPrincipled", **{"Base Color": t.mix(t.ramp(t("Math", p_operation="MULTIPLY_ADD", _0=t("TexNoise", Vector=o, Scale=3., Detail=7., Roughness=.7), _1=.5, _2=z), .92, 1.06), (.05, .045, .042, 1), (.76, .83, .92, 1)), "Roughness": .6, "Normal": t("Bump", Strength=.7, Distance=.12, Height=t("Math", p_operation="MULTIPLY_ADD", _0=g, _1=.08, _2=n))})


def glow(c, k): return lambda t: t("Emission", Color=(*c, 1), Strength=k)


def fire(t):
    s = t("SeparateXYZ", 0, _0=t("TexCoord", 2)).node; u, v = s.outputs[0], s.outputs[1]; M = lambda op, a, b=0., c=0., cl=False: t("Math", p_operation=op, p_use_clamp=cl, _0=a, _1=b, _2=c)
    n = t("TexNoise", Vector=t("VectorMath", p_operation="ADD", _0=t("VectorMath", p_operation="MULTIPLY", _0=t("TexCoord", 2), _1=(3.2, 2.1, 1.)), _1=t("ObjectInfo", 0)), Scale=1.4, Detail=4., Roughness=.6)
    x = M("ADD", M("MULTIPLY_ADD", u, 2., -1.), M("MULTIPLY", M("SUBTRACT", n, .5), M("MULTIPLY", v, 2.4)))
    r = M("MULTIPLY", M("POWER", M("SUBTRACT", 1., v, cl=True), .8), M("MULTIPLY_ADD", M("SQRT", v), .8, .25))
    d = M("MULTIPLY", M("SUBTRACT", M("ADD", r, M("MULTIPLY_ADD", n, 1.3, -.68)), M("ABSOLUTE", x)), 2.6, cl=True)
    e = t("Emission", Color=t.ramp(d, .1, .9, (1, .13, .01, 1), (1, .62, .22, 1)), Strength=M("MULTIPLY", M("POWER", d, 1.35), 6.5))
    return t("AddShader", _0=e, _1=t("BsdfTransparent"))


mats = [material("stone", stone), material("win", glow((1, .5, .16), 9)), material("ember", glow((1, .2, .02), 5))]
V, F, U, I = [], [], [], []


def quad(p, uv, m): i = len(V); V.extend(p); F.append((i, i+1, i+2, i+3)); U.extend(uv); I.append(m)


def box(x, y, a, b, z0, z1, top_m=0, shift=0.):
    c = [(x-a, y-b), (x+a, y-b), (x+a, y+b), (x-a, y+b)]; u = shift
    for k in range(4):
        (x0, y0), (x1, y1) = c[k], c[(k+1) % 4]; L = math.hypot(x1-x0, y1-y0)
        quad([(x0, y0, z0), (x1, y1, z0), (x1, y1, z1), (x0, y0, z1)], [(u, z0), (u+L, z0), (u+L, z1), (u, z1)], 0); u += L
    quad([(*p, z1) for p in c], [(p[0]+50, p[1]+50) for p in c], top_m)


fires = []
for w, d, n in days:
    x, y = (w-26)*.5, (3-d)*.5*1.12; burn = n and n >= hot
    h = .05+rnd.random()*.03 if not n else .18+4.1*(n/top)**.66
    a = .2+rnd.uniform(-.015, .012); s = rnd.random()*9
    box(x, y, a, a, -.2, h, 0, s)
    if n and h > .45:
        r = a*1.16; box(x, y, r, r, h, h+.06, 2 if burn else 0, s); k = r*.3
        for i in range(3):
            for j in range(3):
                if (i+j) % 2 == 0 and (i, j) != (1, 1): box(x+(i-1)*(r-k), y+(j-1)*(r-k), k*.92, k*.92, h+.06, h+.15, 0, rnd.random()*9)
        for _ in range(int(h*2.6)):
            z, o = rnd.uniform(.2, h-.16), rnd.uniform(-.1, .1); e = a+.004
            if rnd.random() < .5: p = [(x+o-.022, y-e, z), (x+o+.022, y-e, z), (x+o+.022, y-e, z+.085), (x+o-.022, y-e, z+.085)]
            else: p = [(x-e, y+o+.022, z), (x-e, y+o-.022, z), (x-e, y+o-.022, z+.085), (x-e, y+o+.022, z+.085)]
            quad(p, [(0, 0)]*4, 1)
    if burn: fires.append((x, y, h))


def add(name, verts, faces, uv=None, ms=(), idx=None):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces)
    if uv: me.uv_layers.new().data.foreach_set("uv", [c for p in uv for c in p])
    for m in ms: me.materials.append(m)
    if idx: me.polygons.foreach_set("material_index", idx)
    o = bpy.data.objects.new(name, me); S.collection.objects.link(o); return o


city = add("city", V, F, U, mats, I); b = city.modifiers.new("b", "BEVEL"); b.width, b.segments, b.limit_method = .008, 1, "ANGLE"
g = 260


def ground_z(x, y):
    far = min(1, max(0, (y-5)/14)); near = min(1, max(0, (math.hypot(x*.42, y)-3.2)/5))
    ridge = noise.ridged_multi_fractal(Vector((x*.085+3, y*.085, .5)), 1., 2.1, 7, 1., 2.)
    return near*.35*noise.fractal(Vector((x*.16, y*.16, 2)), 1., 2., 4)+far**1.4*max(0, ridge-.35)*4.6


gv = [((i/g-.5)*92, (j/g-.24)*66, ground_z((i/g-.5)*92, (j/g-.24)*66)) for j in range(g+1) for i in range(g+1)]
ground = add("ground", gv, [(j*(g+1)+i, j*(g+1)+i+1, (j+1)*(g+1)+i+1, (j+1)*(g+1)+i) for j in range(g) for i in range(g)], None, [material("snow", snowf)]); ground.data.polygons.foreach_set("use_smooth", [True]*len(ground.data.polygons))

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); S.collection.objects.link(cam); S.camera = cam
cam.location = (-3., -21.5, 6.9); cam.rotation_euler = (Vector((.1, 0, .25))-cam.location).to_track_quat("-Z", "Y").to_euler()
cam.data.angle = math.radians(65); cam.data.dof.use_dof = True; cam.data.dof.focus_distance = 21.5; cam.data.dof.aperture_fstop = .4
fm = material("fire", fire); yaw = math.atan2(-3., 21.5)
for x, y, h in fires:
    q = .34; k = .95; c, s = math.cos(yaw), math.sin(yaw)
    f = add("fire", [(-q*c, -q*s, 0), (q*c, q*s, 0), (q*c, q*s, k), (-q*c, -q*s, k)], [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)], [fm]); f.location = (x, y, h+.02); f.visible_shadow = f.visible_diffuse = False
    L = bpy.data.lights.new("f", "POINT"); L.color, L.energy, L.shadow_soft_size = (1, .42, .13), 34, .12; l = bpy.data.objects.new("f", L); l.location = (x, y, h+.42); S.collection.objects.link(l)
flake = material("flake", glow((.7, .85, 1), 1.1)); me = add("fl", [(0, 0, 1), (1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, -1)], [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4)], None, [flake])
for i in range(260):
    o = bpy.data.objects.new("fl", me.data); s = rnd.uniform(.012, .03); o.scale = (s, s, s); o.location = (rnd.uniform(-15, 15), rnd.uniform(-9, 8), rnd.uniform(0, 7)); S.collection.objects.link(o)
bpy.data.objects.remove(me)


def lamp(kind, col, e, loc, look, size):
    L = bpy.data.lights.new("l", kind); L.color, L.energy = col, e
    if kind == "AREA": L.size = size
    else: L.angle = size
    o = bpy.data.objects.new("l", L); o.location = loc; o.rotation_euler = (Vector(look)-Vector(loc)).to_track_quat("-Z", "Y").to_euler(); S.collection.objects.link(o)


lamp("SUN", (.66, .8, 1), .42, (9, 6, 8), (0, 0, 0), .03); lamp("AREA", (.55, .74, 1), 150, (-9, -13, 11), (0, 0, 0), 9)
w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; t = Tree(w.node_tree); t("OutputWorld", Surface=t("Background", Color=t.ramp(t("SeparateXYZ", 2, _0=t("TexCoord", 0)), 0., .3, (.03, .052, .075, 1), (.003, .006, .013, 1)), Strength=1.))
r = S.render; r.engine = "CYCLES"; c = S.cycles; c.device = "CPU"; c.samples = int(os.environ.get("SPP", 48)); c.use_adaptive_sampling = True; c.adaptive_threshold = .03; c.use_denoising = True; c.max_bounces = 5; c.sample_clamp_indirect = 4
r.resolution_x, r.resolution_y, r.resolution_percentage = 1400, 570, int(os.environ.get("PCT", 100))
S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Medium High Contrast"; S.view_settings.exposure = .55
r.image_settings.file_format = "WEBP"; r.image_settings.quality = 82; r.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True)
