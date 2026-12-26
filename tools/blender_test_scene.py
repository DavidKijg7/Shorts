"""Test scene: low-poly aircraft cabin with an original mascot ("Flips").
Run: python3 tools/blender_test_scene.py OUTDIR [--still] [--res 720] [--samples 32] [--fx] [--frame N]
--fx adds: procedural noise, bump/normal maps, roughness maps, ambient occlusion, physical sky,
soft shadows, glossy floor reflections, subsurface scattering, dust particles, volumetric light.
Renders PNG frames to OUTDIR/frames; captions/voice are added by tools/blender_finish.py.
"""
import math, sys, os
import bpy, addon_utils

args = sys.argv[1:]
OUT = args[0]
STILL = "--still" in args
RESX = int(args[args.index("--res") + 1]) if "--res" in args else 720
SAMPLES = int(args[args.index("--samples") + 1]) if "--samples" in args else 32
FX = "--fx" in args
RFRAME = int(args[args.index("--frame") + 1]) if "--frame" in args else 100
FPS, SECONDS = 30, 5
WIN_OBJS, WIN_POS = [], []

addon_utils.enable("cycles", default_set=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def mat(name, color, rough=0.6, emit=0.0, emit_color=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*(emit_color or color), 1)
        b.inputs["Emission Strength"].default_value = emit
    return m

def obj_add(op, mat_=None, bevel=0.0, seg=3, **kw):
    op(**kw); o = bpy.context.object
    if bevel:
        md = o.modifiers.new("bev", "BEVEL"); md.width = bevel; md.segments = seg
    if mat_: o.data.materials.append(mat_)
    return o

def box(loc, size, m, bevel=0.03, rot=(0, 0, 0)):
    o = obj_add(bpy.ops.mesh.primitive_cube_add, m, bevel, location=loc, rotation=rot)
    o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    bpy.ops.object.transform_apply(scale=True)
    return o

def smooth(o):
    for p in o.data.polygons: p.use_smooth = True

# ---------------------------------------------------------------- materials
WALL = mat("wall", (0.86, 0.85, 0.82), 0.5)
FLOOR = mat("floor", (0.18, 0.2, 0.28), 0.9)
SEAT = mat("seat", (0.08, 0.17, 0.42), 0.85)
HEAD = mat("headrest", (0.85, 0.86, 0.9), 0.7)
BIN = mat("bin", (0.93, 0.93, 0.92), 0.4)
SKY = mat("window", (0.35, 0.65, 1.0), 0.2, emit=5.0, emit_color=(0.35, 0.65, 1.0))
FRAME = mat("frame", (0.75, 0.74, 0.72), 0.4)
LAMP = mat("lamp", (1, 0.9, 0.75), 0.3, emit=1.6)
YEL = mat("flips", (1.0, 0.72, 0.08), 0.45)
WHITE = mat("eyewhite", (1, 1, 1), 0.2)
BLACK = mat("pupil", (0.02, 0.02, 0.03), 0.3)
RED = mat("cap", (0.85, 0.1, 0.12), 0.5)
SHOE = mat("shoe", (0.12, 0.1, 0.1), 0.6)

# ---------------------------------------------------------------- cabin
L = 16
cab = obj_add(bpy.ops.mesh.primitive_cylinder_add, WALL, vertices=48, radius=2.0, depth=L,
              location=(0, 5, 0.2), rotation=(math.radians(90), 0, 0))
smooth(cab)
box((0, 5, -1.25), (3.6, L, 0.1), FLOOR, 0)
box((0, 5, -1.19), (0.7, L, 0.02), mat("aisle", (0.45, 0.12, 0.14), 0.9), 0)  # aisle carpet
for side in (-1, 1):
    box((side * 1.25, 5, 1.35), (1.1, L, 0.55), BIN, 0.06)                     # overhead bins
    box((side * 0.62, 5, 1.68), (0.12, L, 0.04), LAMP, 0)                      # ceiling light strip
for i in range(-2, 13):
    y = i * 0.95
    for side in (-1, 1):
        # window: rounded frame + glowing pane, following the wall
        ang = math.radians(8) * side
        x = side * 1.93
        fr = box((x, y, 0.35), (0.06, 0.5, 0.72), FRAME, 0.2, rot=(0, -ang, 0))
        pn = box((x - side * 0.02, y, 0.35), (0.06, 0.38, 0.58), SKY, 0.17, rot=(0, -ang, 0))
        WIN_OBJS += [fr, pn]; WIN_POS.append((x, y, ang))
        for k, xs in enumerate((0.95, 1.45)):
            sx = side * xs
            box((sx, y, -0.85), (0.46, 0.5, 0.14), SEAT, 0.05)                 # cushion
            box((sx, y + 0.24, -0.35), (0.46, 0.1, 0.9), SEAT, 0.05)           # backrest
            box((sx, y + 0.24, 0.08), (0.42, 0.11, 0.16), HEAD, 0.05)          # headrest
            box((sx - side * 0.25, y, -0.7), (0.05, 0.45, 0.06), FRAME, 0.02)  # armrest

# ---------------------------------------------------------------- mascot "Flips"
flips = bpy.data.objects.new("Flips", None); sc.collection.objects.link(flips)
flips.location = (0, 3.2, -1.2)
def part(o):
    o.parent = flips; return o
body = part(obj_add(bpy.ops.mesh.primitive_uv_sphere_add, YEL, segments=48, ring_count=24, radius=0.45,
                    location=(0, 0, 0.62)))
body.scale = (1, 0.92, 1.22); smooth(body)
eyes = []
for sx in (-0.15, 0.15):
    e = part(obj_add(bpy.ops.mesh.primitive_uv_sphere_add, WHITE, radius=0.13, location=(sx, -0.36, 0.82)))
    e.scale = (1, 0.6, 1.15); smooth(e)
    p = part(obj_add(bpy.ops.mesh.primitive_uv_sphere_add, BLACK, radius=0.06, location=(sx * 1.05, -0.44, 0.8)))
    smooth(p); eyes.append(p)
cap = part(obj_add(bpy.ops.mesh.primitive_uv_sphere_add, RED, radius=0.3, location=(0, 0.02, 1.13)))
cap.scale = (1, 1, 0.55); smooth(cap)
brim = part(box((0, -0.28, 1.08), (0.36, 0.22, 0.04), RED, 0.02))
for sx in (-1, 1):
    arm = part(obj_add(bpy.ops.mesh.primitive_cylinder_add, YEL, vertices=16, radius=0.06, depth=0.42,
                       location=(sx * 0.48, 0, 0.55), rotation=(0, math.radians(sx * 25), 0)))
    smooth(arm)
    shoe = part(obj_add(bpy.ops.mesh.primitive_uv_sphere_add, SHOE, radius=0.13, location=(sx * 0.17, -0.05, 0.05)))
    shoe.scale = (1, 1.4, 0.6); smooth(shoe)
mouth = part(obj_add(bpy.ops.mesh.primitive_torus_add, BLACK, major_radius=0.07, minor_radius=0.015,
                     location=(0, -0.41, 0.6), rotation=(math.radians(90), 0, 0)))

# animation: idle bob, then turns toward the window on the right
sc.frame_start, sc.frame_end = 1, FPS * SECONDS
for f in range(1, sc.frame_end + 1, 3):
    t = (f - 1) / FPS
    flips.location.z = -1.2 + 0.03 * abs(math.sin(t * 4))
    turn = max(0.0, min(1.0, (t - 2.2) / 0.8))
    turn = turn * turn * (3 - 2 * turn)
    flips.rotation_euler = (0, 0, math.radians(-55 * turn))
    flips.keyframe_insert("location", frame=f); flips.keyframe_insert("rotation_euler", frame=f)

# ---------------------------------------------------------------- camera & light
cam_data = bpy.data.cameras.new("cam"); cam_data.lens = 22
cam = bpy.data.objects.new("cam", cam_data); sc.collection.objects.link(cam); sc.camera = cam
for f, y in ((1, -2.6), (sc.frame_end, 0.9)):
    cam.location = (0.0, y, -0.05); cam.rotation_euler = (math.radians(88), 0, 0)
    cam.keyframe_insert("location", frame=f)
for fc in cam.animation_data.action.fcurves if hasattr(cam.animation_data.action, "fcurves") else []:
    for kp in fc.keyframe_points: kp.interpolation = "SINE"

ld = bpy.data.lights.new("fill", "AREA"); ld.energy = 150; ld.size = 3; ld.color = (1, 0.95, 0.88)
lo = bpy.data.objects.new("fill", ld); sc.collection.objects.link(lo); lo.location = (0, 2, 1.6)
world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.6, 0.7, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35


# ---------------------------------------------------------------- FX pass
if FX:
    import random, mathutils
    random.seed(7)

    def detail(m, scale=8.0, bump=0.15, rough=(0.4, 0.7), ao=0.6, coords="Object"):
        """procedural noise -> roughness map + bump (normal) map, and AO darkening of the base colour"""
        nt = m.node_tree; b = nt.nodes["Principled BSDF"]; lk = nt.links.new
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale
        nz.inputs["Detail"].default_value = 10; nz.inputs["Roughness"].default_value = 0.6
        lk(tc.outputs[coords], nz.inputs["Vector"])
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = 0.3; mr.inputs["From Max"].default_value = 0.7
        mr.inputs["To Min"].default_value = rough[0]; mr.inputs["To Max"].default_value = rough[1]
        lk(nz.outputs["Fac"], mr.inputs["Value"]); lk(mr.outputs["Result"], b.inputs["Roughness"])
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
        bp.inputs["Distance"].default_value = 0.02
        lk(nz.outputs["Fac"], bp.inputs["Height"]); lk(bp.outputs["Normal"], b.inputs["Normal"])
        if ao:
            base = tuple(b.inputs["Base Color"].default_value)
            aon = nt.nodes.new("ShaderNodeAmbientOcclusion"); aon.inputs["Distance"].default_value = 0.35
            mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = ao
            mix.inputs["A"].default_value = base if len(mix.inputs["A"].default_value) == 4 else base[:3]
            a_sock = [i for i in mix.inputs if i.identifier == "A_Color"][0]
            b_sock = [i for i in mix.inputs if i.identifier == "B_Color"][0]
            a_sock.default_value = base
            lk(aon.outputs["AO"], b_sock)
            lk([o for o in mix.outputs if o.identifier == "Result_Color"][0], b.inputs["Base Color"])

    detail(WALL, 14, 0.05, (0.35, 0.55))
    detail(BIN, 20, 0.04, (0.25, 0.45))
    detail(SEAT, 90, 0.35, (0.75, 0.95))          # fabric weave feel
    detail(HEAD, 70, 0.25, (0.6, 0.85))
    FLOOR.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.1, 0.11, 0.14, 1)
    detail(FLOOR, 6, 0.03, (0.06, 0.22), ao=0.4)  # polished floor -> reflections
    # subsurface scattering for the mascot
    yb = YEL.node_tree.nodes["Principled BSDF"]
    yb.inputs["Subsurface Weight"].default_value = 0.45
    yb.inputs["Subsurface Radius"].default_value = (1.0, 0.45, 0.2)
    yb.inputs["Subsurface Scale"].default_value = 0.12
    detail(YEL, 30, 0.02, (0.35, 0.5), ao=0.0)

    # real window openings: cutters + boolean, remove the glowing panes
    for o in WIN_OBJS: bpy.data.objects.remove(o, do_unlink=True)
    cut_col = bpy.data.collections.new("cutters"); sc.collection.children.link(cut_col)
    for (x, y, ang) in WIN_POS:
        bpy.ops.mesh.primitive_cube_add(location=(x * 1.02, y, 0.35), rotation=(0, -ang, 0))
        c = bpy.context.object; c.scale = (0.25, 0.19, 0.29)
        bpy.ops.object.transform_apply(scale=True)
        bv = c.modifiers.new("bev", "BEVEL"); bv.width = 0.12; bv.segments = 6
        for col in c.users_collection: col.objects.unlink(c)
        cut_col.objects.link(c)
        c.visible_camera = c.visible_diffuse = c.visible_glossy = False
        c.visible_transmission = c.visible_volume_scatter = c.visible_shadow = False
        c.display_type = "WIRE"
    so = cab.modifiers.new("thick", "SOLIDIFY"); so.thickness = 0.08; so.offset = 1.0
    bo = cab.modifiers.new("windows", "BOOLEAN"); bo.operation = "DIFFERENCE"
    bo.operand_type = "COLLECTION"; bo.collection = cut_col; bo.solver = "EXACT"

    # sun with soft shadows + physical sky
    sd = bpy.data.lights.new("sun", "SUN"); sd.energy = 22.0; sd.angle = math.radians(3.5)
    sd.color = (1.0, 0.9, 0.75)
    so_ = bpy.data.objects.new("sun", sd); sc.collection.objects.link(so_)
    dvec = mathutils.Vector((-1.0, -0.25, -0.62)).normalized()
    so_.rotation_euler = dvec.to_track_quat("-Z", "Y").to_euler()
    wn = world.node_tree.nodes; sky = wn.new("ShaderNodeTexSky")
    for t in ("MULTIPLE_SCATTERING", "NISHITA", "SINGLE_SCATTERING", "PREETHAM", "HOSEK_WILKIE"):
        try: sky.sky_type = t; break
        except Exception: pass
    for attr, val in (("sun_disc", False), ("sun_elevation", math.radians(28)), ("sun_rotation", math.radians(70))):
        if hasattr(sky, attr): setattr(sky, attr, val)
    world.node_tree.links.new(sky.outputs["Color"], wn["Background"].inputs["Color"])
    wn["Background"].inputs["Strength"].default_value = 0.25

    # volumetric light: low-density scattering medium filling the cabin
    bpy.ops.mesh.primitive_cube_add(location=(0, 5, 0.2)); vol = bpy.context.object
    vol.scale = (2.3, L / 2 + 0.5, 2.0); vol.name = "fog"
    vm = bpy.data.materials.new("fog"); vm.use_nodes = True; vn = vm.node_tree.nodes
    vn.remove(vn["Principled BSDF"])
    pv = vn.new("ShaderNodeVolumePrincipled"); pv.inputs["Density"].default_value = 0.13
    pv.inputs["Anisotropy"].default_value = 0.55
    vm.node_tree.links.new(pv.outputs["Volume"], vn["Material Output"].inputs["Volume"])
    vol.data.materials.append(vm)

    # particles: floating dust motes
    dust_m = mat("dust", (1, 0.95, 0.85), 0.3, emit=0.25)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1, location=(0, -20, 0)); mote = bpy.context.object
    mote.data.materials.append(dust_m)
    bpy.ops.mesh.primitive_cube_add(location=(0, 1.5, 0.1)); em = bpy.context.object
    em.scale = (1.4, 3.5, 1.1); em.name = "dust_emitter"
    bpy.ops.object.particle_system_add()
    ps = em.particle_systems[0].settings
    ps.count = 900; ps.frame_start = 1; ps.frame_end = 1; ps.lifetime = 1000
    ps.emit_from = "VOLUME"; ps.physics_type = "NEWTON"; ps.normal_factor = 0.0
    ps.effector_weights.gravity = 0.0; ps.brownian_factor = 0.02
    ps.render_type = "OBJECT"; ps.instance_object = mote
    ps.particle_size = 0.0035; ps.size_random = 0.6
    em.show_instancer_for_render = False

    # dim the fake fill so the sunlight reads
    ld.energy = 35
    LAMP.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.5
    sc.view_settings.exposure = 0.35
    sc.cycles.volume_step_rate = 3.0; sc.cycles.volume_bounces = 0

# ---------------------------------------------------------------- render settings
r = sc.render
r.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4 if FX else 3; r.use_persistent_data = True
r.resolution_x, r.resolution_y = RESX, int(RESX * 16 / 9); r.fps = FPS
sc.view_settings.view_transform = "Standard"
sc.view_settings.exposure = 0.35 if FX else -0.2
os.makedirs(os.path.join(OUT, "frames"), exist_ok=True)
if STILL:
    sc.frame_set(RFRAME); r.filepath = os.path.join(OUT, "still.png")
    bpy.ops.render.render(write_still=True)
else:
    if "--start" in args: sc.frame_start = int(args[args.index("--start") + 1])
    if "--end" in args: sc.frame_end = int(args[args.index("--end") + 1])
    r.filepath = os.path.join(OUT, "frames", "f_"); r.image_settings.file_format = "PNG"
    bpy.ops.render.render(animation=True)
print("RENDER DONE")
