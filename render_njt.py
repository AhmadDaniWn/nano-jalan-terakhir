"""
NANO: JALAN TERAKHIR — Neon-Noir 3D Cinematic Action-Drama (Blender 4.5 Cycles)
Upgraded Edition: Realistic Superbike / Sport Motorcycles + Leaning Riders + Wet Neon Asphalt
150s @ 24 fps = 3,600 frames across 15 storyboard panels.
"""
import argparse, math, pathlib, sys, time
import bpy
from mathutils import Vector

parser = argparse.ArgumentParser()
parser.add_argument("--out", default="frames")
parser.add_argument("--start", type=int, default=0)
parser.add_argument("--end", type=int, default=3599)
parser.add_argument("--step", type=int, default=1)
parser.add_argument("--fps", type=int, default=24)
parser.add_argument("--samples", type=int, default=14)
parser.add_argument("--pct", type=int, default=100)
args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:])

out_dir = pathlib.Path(args.out)
out_dir.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
cy = sc.cycles
cy.device = 'CPU'
cy.samples = args.samples
cy.use_adaptive_sampling = True
cy.adaptive_threshold = 0.07
cy.use_denoising = True
cy.max_bounces = 4
cy.diffuse_bounces = 2
cy.glossy_bounces = 3
cy.volume_bounces = 0
sc.render.use_persistent_data = True
sc.render.resolution_x = 1280
sc.render.resolution_y = 720
sc.render.resolution_percentage = args.pct
sc.render.image_settings.file_format = 'JPEG'
sc.render.image_settings.quality = 94
sc.render.use_motion_blur = True
sc.render.motion_blur_shutter = 0.32
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - High Contrast'
sc.view_settings.exposure = 0.45

# Night World
w = bpy.data.worlds.new("NightNoir")
sc.world = w
w.use_nodes = True
bg = w.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.018, 0.032, 0.058, 1.0)
bg.inputs["Strength"].default_value = 0.55

def make_mat(name, color=(0.1,0.1,0.1,1), metallic=0.0, rough=0.4, emit=None, emit_str=0.0, clearcoat=0.0, puddle=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = rough
    if "Coat Weight" in bsdf.inputs and clearcoat > 0:
        bsdf.inputs["Coat Weight"].default_value = clearcoat
        bsdf.inputs["Coat Roughness"].default_value = 0.06
    if emit is not None:
        bsdf.inputs["Emission Color"].default_value = (*emit, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_str
    if puddle:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = 2.6
        nz.inputs["Detail"].default_value = 6.0
        nz.inputs["Roughness"].default_value = 0.62
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = 0.35
        mr.inputs["From Max"].default_value = 0.62
        mr.inputs["To Min"].default_value = 0.035
        mr.inputs["To Max"].default_value = 0.44
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = 0.14
        bp.inputs["Distance"].default_value = 0.02
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        nt.links.new(nz.outputs["Fac"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
        nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return m

def add_box(name, loc, scale, mat, rot=(0,0,0), bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name; o.scale = scale
    if mat: o.data.materials.append(mat)
    if bevel > 0:
        mod = o.modifiers.new("Bevel", 'BEVEL')
        mod.width = bevel; mod.segments = 2
        bpy.ops.object.shade_smooth()
    return o

def add_cyl(name, loc, radius, depth, mat, rot=(0,0,0), segs=24):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=radius, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name; o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return o

def add_sphere(name, loc, scale, mat, segs=20, rings=12):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=1.0, location=loc)
    o = bpy.context.active_object
    o.name = name; o.scale = scale
    o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return o

def add_torus(name, loc, major_r, minor_r, mat, rot=(0,math.pi/2,0), maj_seg=36, min_seg=14):
    bpy.ops.mesh.primitive_torus_add(major_segments=maj_seg, minor_segments=min_seg,
                                      major_radius=major_r, minor_radius=minor_r,
                                      location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name; o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return o

# Palette
mat_asphalt = make_mat("Asphalt", (0.045, 0.05, 0.062, 1), metallic=0.1, rough=0.22, puddle=True)
mat_line = make_mat("LaneLine", (0.95, 0.72, 0.18, 1), rough=0.4, emit=(0.95, 0.65, 0.1), emit_str=0.45)
mat_build = make_mat("Building", (0.05, 0.055, 0.075, 1), rough=0.65)
mat_cyan = make_mat("NeonCyan", (0.0, 0.9, 1.0, 1), emit=(0.05, 0.85, 1.0), emit_str=16.0)
mat_magenta = make_mat("NeonMagenta", (1.0, 0.1, 0.55, 1), emit=(1.0, 0.08, 0.55), emit_str=16.0)
mat_amber = make_mat("AmberLamp", (1.0, 0.62, 0.18, 1), emit=(1.0, 0.58, 0.15), emit_str=14.0)
mat_head = make_mat("Headlight", (0.9, 0.97, 1.0, 1), emit=(0.88, 0.96, 1.0), emit_str=36.0)
mat_tail = make_mat("Taillight", (1.0, 0.04, 0.06, 1), emit=(1.0, 0.04, 0.04), emit_str=28.0)
mat_pol_red = make_mat("PolRed", (1.0, 0.03, 0.03, 1), emit=(1.0, 0.02, 0.02), emit_str=38.0)
mat_pol_blue = make_mat("PolBlue", (0.05, 0.35, 1.0, 1), emit=(0.05, 0.35, 1.0), emit_str=38.0)
mat_spark = make_mat("Spark", (1.0, 0.68, 0.16, 1), emit=(1.0, 0.55, 0.06), emit_str=55.0)
mat_flame = make_mat("ExhaustFlame", (0.35, 0.72, 1.0, 1), emit=(0.3, 0.7, 1.0), emit_str=40.0)

mat_nano_body = make_mat("NanoBike", (0.022, 0.028, 0.038, 1), metallic=0.9, rough=0.14, clearcoat=1.0)
mat_dimas_body = make_mat("DimasBike", (0.92, 0.22, 0.04, 1), metallic=0.88, rough=0.14, clearcoat=1.0)
mat_carbon = make_mat("Carbon", (0.045, 0.048, 0.052, 1), metallic=0.3, rough=0.28, clearcoat=0.6)
mat_tire = make_mat("RubberTire", (0.022, 0.024, 0.028, 1), rough=0.78)
mat_rim = make_mat("AlloyRim", (0.78, 0.82, 0.88, 1), metallic=0.96, rough=0.18)
mat_gold = make_mat("USDGold", (0.92, 0.70, 0.22, 1), metallic=0.95, rough=0.18)
mat_steel = make_mat("BrakeSteel", (0.72, 0.75, 0.79, 1), metallic=0.96, rough=0.22)
mat_caliper = make_mat("CaliperRed", (0.85, 0.08, 0.06, 1), metallic=0.6, rough=0.25)
mat_visor = make_mat("TintedVisor", (0.02, 0.08, 0.14, 1), metallic=0.92, rough=0.05, clearcoat=1.0)
mat_jacket = make_mat("LeatherJacket", (0.03, 0.032, 0.038, 1), rough=0.34, clearcoat=0.45)
mat_skin = make_mat("Skin", (0.74, 0.54, 0.40, 1), rough=0.52)
mat_uniform = make_mat("PolUniform", (0.07, 0.11, 0.20, 1), rough=0.58)
mat_pol_car = make_mat("PolCar", (0.065, 0.08, 0.115, 1), metallic=0.78, rough=0.20, clearcoat=0.8)
mat_glass = make_mat("CarGlass", (0.02, 0.04, 0.07, 1), metallic=0.65, rough=0.06)
mat_cuff = make_mat("Handcuff", (0.92, 0.94, 0.98, 1), metallic=0.98, rough=0.10)

# --- City Avenue ---
add_box("Road", (0, 130, -0.05), (16, 320, 0.1), mat_asphalt)
for y in range(-10, 290, 9):
    add_box(f"Dash_{y}", (0, y, 0.008), (0.18, 4.2, 0.015), mat_line)

for idx, y in enumerate(range(-5, 275, 18)):
    for side in (-1, 1):
        h = 12 + ((idx * 7 + (0 if side < 0 else 3)) % 14)
        bx = side * (12.5 + (idx % 3) * 0.8)
        add_box(f"B_{idx}_{side}", (bx, y, h/2), (9.0, 15.5, h), mat_build)
        nm = mat_cyan if (idx + (1 if side > 0 else 0)) % 2 == 0 else mat_magenta
        add_box(f"Neon_{idx}_{side}", (side * 7.85, y, 4.5 + (idx % 4) * 1.4), (0.25, 5.2, 0.42), nm)
        add_box(f"NeonV_{idx}_{side}", (side * 7.85, y + 3.8, 6.2), (0.2, 0.22, 4.8), nm)
        if idx % 2 == 0:
            add_cyl(f"Pole_{idx}_{side}", (side * 6.8, y, 3.6), 0.09, 7.2, mat_build, segs=8)
            add_box(f"Lamp_{idx}_{side}", (side * 5.8, y, 7.2), (1.8, 0.35, 0.18), mat_amber)
            lt = bpy.data.lights.new(f"SL_{idx}_{side}", 'POINT')
            lt.energy = 720.0
            lt.color = (1.0, 0.65, 0.28) if side > 0 else (0.25, 0.88, 1.0)
            lt.shadow_soft_size = 0.8
            lo = bpy.data.objects.new(f"SL_{idx}_{side}", lt)
            lo.location = (side * 5.6, y, 6.9)
            sc.collection.objects.link(lo)

# Traffic light overhead
add_cyl("TL_Pole", (6.8, 42, 4.2), 0.12, 8.4, mat_build, segs=8)
add_box("TL_Arm", (2.0, 42, 7.8), (10.0, 0.22, 0.22), mat_build)
add_box("TL_Box", (0.0, 42, 7.3), (1.8, 0.45, 0.55), mat_build)
add_cyl("TL_Red", (0.0, 41.72, 7.3), 0.2, 0.1, mat_tail, rot=(math.pi/2,0,0), segs=16)

# --- REALISTIC SPORT MOTORCYCLE (SUPERBIKE) BUILDER ---
def build_superbike(prefix, body_mat, accent_mat, with_rider=True, back_label=None):
    root = bpy.data.objects.new(f"{prefix}_Bike", None)
    sc.collection.objects.link(root)
    def par(o): o.parent = root; return o

    wheel_groups = []
    # Front (y=+0.74, r=0.29) & Rear (y=-0.72, r=0.30, wider!)
    for tag, wy, maj_r, min_r, rim_r, disc_x in [("F", 0.74, 0.23, 0.085, 0.20, (-0.09, 0.09)), ("R", -0.72, 0.235, 0.102, 0.205, (-0.11,))]:
        wg = bpy.data.objects.new(f"{prefix}_WG_{tag}", None)
        wg.location = (0, wy, maj_r + min_r * 0.96)
        sc.collection.objects.link(wg)
        par(wg)
        def wpar(o): o.parent = wg; return o
        # Chunky rounded rubber tire
        wpar(add_torus(f"{prefix}_Tire_{tag}", (0,0,0), maj_r, min_r, mat_tire, rot=(0,math.pi/2,0), maj_seg=40, min_seg=16))
        # Outer alloy lip ring
        wpar(add_torus(f"{prefix}_Lip_{tag}", (0,0,0), rim_r, 0.022, accent_mat, rot=(0,math.pi/2,0), maj_seg=32, min_seg=10))
        # Center hub
        wpar(add_cyl(f"{prefix}_Hub_{tag}", (0,0,0), 0.065, 0.16, mat_carbon, rot=(0,math.pi/2,0), segs=18))
        # 5 Y-style racing spokes
        for s in range(5):
            ang = s * (2 * math.pi / 5)
            for off in (-0.12, 0.12):
                sp = wpar(add_box(f"{prefix}_Spk_{tag}_{s}_{off}", (0, math.sin(ang+off)*rim_r*0.52, math.cos(ang+off)*rim_r*0.52),
                                  (0.024, 0.028, rim_r*0.92), mat_rim, rot=(-(ang+off), 0, 0)))
        # Dual front / single rear drilled steel brake discs
        for dx in disc_x:
            wpar(add_cyl(f"{prefix}_Disc_{tag}_{dx}", (dx, 0, 0), 0.155, 0.012, mat_steel, rot=(0,math.pi/2,0), segs=28))
        wheel_groups.append(wg)

    # Upside-down (USD) Gold Front Forks + Triple Clamps + Brake Calipers
    for sx in (-0.115, 0.115):
        par(add_cyl(f"{prefix}_ForkUp_{sx}", (sx, 0.56, 0.62), 0.028, 0.52, mat_gold, rot=(math.radians(-24), 0, 0), segs=16))
        par(add_cyl(f"{prefix}_ForkLo_{sx}", (sx, 0.69, 0.36), 0.021, 0.28, mat_steel, rot=(math.radians(-24), 0, 0), segs=14))
        par(add_box(f"{prefix}_Cal_{sx}", (sx*0.86, 0.64, 0.28), (0.045, 0.09, 0.07), mat_caliper))
    # Front mudguard fender
    par(add_sphere(f"{prefix}_FenderF", (0, 0.78, 0.62), (0.12, 0.22, 0.06), body_mat))
    # Triple clamp & Clip-on handlebars
    par(add_box(f"{prefix}_Clamp", (0, 0.44, 0.84), (0.28, 0.10, 0.035), mat_carbon, bevel=0.01))
    for sx in (-1, 1):
        par(add_cyl(f"{prefix}_Bar_{sx}", (sx*0.24, 0.40, 0.82), 0.016, 0.26, mat_carbon, rot=(0, math.pi/2, sx*math.radians(-18)), segs=12))
        par(add_box(f"{prefix}_Lev_{sx}", (sx*0.28, 0.45, 0.81), (0.12, 0.012, 0.014), mat_rim, rot=(0,0,sx*math.radians(-16))))

    # Sculpted Engine Block & Exposed Chassis/Trellis
    par(add_box(f"{prefix}_Engine", (0, -0.02, 0.44), (0.36, 0.48, 0.34), mat_carbon, bevel=0.04))
    par(add_cyl(f"{prefix}_Clutch", (0.20, -0.05, 0.40), 0.105, 0.06, mat_gold, rot=(0,math.pi/2,0), segs=20))
    # Twin aluminum chassis spars
    for sx in (-0.17, 0.17):
        par(add_box(f"{prefix}_Spar_{sx}", (sx, 0.12, 0.66), (0.045, 0.72, 0.09), mat_rim, rot=(math.radians(16), 0, 0), bevel=0.01))
        # Rear swingarm
        par(add_box(f"{prefix}_Swing_{sx}", (sx*0.92, -0.44, 0.34), (0.045, 0.66, 0.085), mat_carbon, rot=(math.radians(-6), 0, 0), bevel=0.01))
    # Rear mono-shock spring
    par(add_cyl(f"{prefix}_Shock", (0, -0.34, 0.48), 0.038, 0.26, mat_caliper, rot=(math.radians(32),0,0), segs=14))

    # Sculpted Fairings, Nose Cowl, Windscreen, Tank & Aggressive Tail
    par(add_sphere(f"{prefix}_Tank", (0, 0.10, 0.82), (0.21, 0.34, 0.18), body_mat))
    for sx in (-0.19, 0.19):
        # Side aerodynamic fairing panel
        par(add_box(f"{prefix}_Fair_{sx}", (sx, 0.24, 0.58), (0.06, 0.58, 0.36), body_mat, rot=(math.radians(-14), 0, sx*math.radians(-8)), bevel=0.03))
        # Glowing neon trim stripe along fairing
        par(add_box(f"{prefix}_Trim_{sx}", (sx*1.12, 0.26, 0.62), (0.018, 0.48, 0.035), accent_mat, rot=(math.radians(-14), 0, sx*math.radians(-8))))
    # Front aggressive nose cowl & clear tinted windscreen bubble
    par(add_sphere(f"{prefix}_Nose", (0, 0.56, 0.78), (0.21, 0.30, 0.16), body_mat))
    par(add_sphere(f"{prefix}_Screen", (0, 0.48, 0.96), (0.16, 0.22, 0.13), mat_visor))
    # Dual aggressive LED headlights
    for sx in (-0.095, 0.095):
        par(add_box(f"{prefix}_HL_{sx}", (sx, 0.80, 0.76), (0.10, 0.04, 0.042), mat_head, rot=(0, math.radians(-12 if sx>0 else 12), 0)))
    # Seat & sharp raised racing tail cowl + red LED taillight
    par(add_box(f"{prefix}_Seat", (0, -0.26, 0.76), (0.28, 0.38, 0.08), mat_tire, bevel=0.03))
    par(add_sphere(f"{prefix}_Tail", (0, -0.62, 0.88), (0.15, 0.34, 0.12), body_mat))
    par(add_box(f"{prefix}_TL", (0, -0.92, 0.90), (0.19, 0.04, 0.04), mat_tail))
    # Under-seat license plate bracket
    par(add_box(f"{prefix}_Plate", (0, -0.88, 0.72), (0.16, 0.018, 0.11), mat_carbon, rot=(math.radians(32),0,0)))

    # Titanium/Carbon Side Exhaust Muffler + glowing blue flame cone!
    par(add_cyl(f"{prefix}_ExPipe", (0.21, -0.26, 0.34), 0.028, 0.52, mat_gold, rot=(math.radians(82),0,0), segs=12))
    par(add_cyl(f"{prefix}_Muffler", (0.23, -0.58, 0.44), 0.056, 0.42, mat_carbon, rot=(math.radians(66),0,0), segs=18))
    par(add_cyl(f"{prefix}_ExTip", (0.23, -0.78, 0.52), 0.048, 0.04, mat_rim, rot=(math.radians(66),0,0), segs=18))
    flame = par(add_cyl(f"{prefix}_Flame", (0.23, -0.94, 0.58), 0.038, 0.30, mat_flame, rot=(math.radians(66),0,0), segs=12))

    # Headlight spot beam onto wet asphalt
    spot = bpy.data.lights.new(f"{prefix}_Beam", 'SPOT')
    spot.energy = 1800.0
    spot.color = (0.88, 0.96, 1.0)
    spot.spot_size = math.radians(46)
    spot.spot_blend = 0.5
    so = bpy.data.objects.new(f"{prefix}_Beam", spot)
    so.location = (0, 0.85, 0.78)
    so.rotation_euler = (math.radians(78), 0, 0)
    sc.collection.objects.link(so)
    par(so)

    # Articulated Hunched Sportbike Rider
    rider = bpy.data.objects.new(f"{prefix}_Rider", None)
    sc.collection.objects.link(rider)
    par(rider)
    if with_rider:
        def rpar(o): o.parent = rider; return o
        # Hunched leather torso
        rpar(add_box(f"{prefix}_Torso", (0, -0.02, 1.08), (0.40, 0.24, 0.54), mat_jacket, rot=(math.radians(-42),0,0), bevel=0.07))
        # Racing aero hump on back
        rpar(add_sphere(f"{prefix}_Hump", (0, -0.14, 1.24), (0.12, 0.16, 0.08), accent_mat))
        # Full-face glossy helmet + reflective tinted visor
        rpar(add_sphere(f"{prefix}_Helmet", (0, 0.22, 1.32), (0.15, 0.18, 0.155), body_mat))
        rpar(add_sphere(f"{prefix}_Visor", (0, 0.31, 1.31), (0.125, 0.11, 0.08), mat_visor))
        # Arms gripping clip-ons
        for sx in (-1, 1):
            rpar(add_cyl(f"{prefix}_Arm_{sx}", (sx*0.23, 0.22, 1.02), 0.055, 0.44, mat_jacket, rot=(math.radians(52),0,sx*math.radians(14)), segs=12))
            # Thigh + knee + boot tucked against tank/pegs
            rpar(add_cyl(f"{prefix}_Thigh_{sx}", (sx*0.21, -0.16, 0.72), 0.072, 0.42, mat_tire, rot=(math.radians(-58),0,0), segs=12))
            rpar(add_cyl(f"{prefix}_Shin_{sx}", (sx*0.22, -0.18, 0.48), 0.056, 0.38, mat_tire, rot=(math.radians(24),0,0), segs=12))
        if back_label:
            bpy.ops.object.text_add(location=(0, -0.21, 1.14), rotation=(math.radians(52), 0, math.pi))
            tx = bpy.context.active_object
            tx.data.body = back_label; tx.data.size = 0.10; tx.data.align_x = 'CENTER'
            tx.data.materials.append(mat_cyan)
            rpar(tx)

    return root, wheel_groups, flame, rider

# Police Cruiser Builder
def build_police_car(prefix):
    root = bpy.data.objects.new(f"{prefix}_Root", None)
    sc.collection.objects.link(root)
    def par(o): o.parent = root; return o
    par(add_box(f"{prefix}_Body", (0, 0, 0.55), (1.92, 4.35, 0.62), mat_pol_car, bevel=0.14))
    par(add_box(f"{prefix}_Cabin", (0, -0.25, 1.05), (1.58, 2.05, 0.56), mat_glass, bevel=0.18))
    for sx in (-0.68, 0.68):
        par(add_box(f"{prefix}_HL_{sx}", (sx, 2.18, 0.58), (0.42, 0.08, 0.14), mat_head))
        par(add_box(f"{prefix}_TL_{sx}", (sx, -2.18, 0.62), (0.52, 0.08, 0.14), mat_tail))
    for wx in (-0.98, 0.98):
        for wy in (-1.32, 1.32):
            par(add_cyl(f"{prefix}_W_{wx}_{wy}", (wx, wy, 0.36), 0.36, 0.28, mat_tire, rot=(0,math.pi/2,0), segs=22))
    par(add_box(f"{prefix}_BarBase", (0, -0.1, 1.40), (1.15, 0.28, 0.10), mat_build))
    par(add_box(f"{prefix}_BarR", (-0.36, -0.1, 1.46), (0.42, 0.22, 0.12), mat_pol_red))
    par(add_box(f"{prefix}_BarB", (0.36, -0.1, 1.46), (0.42, 0.22, 0.12), mat_pol_blue))
    rl = bpy.data.lights.new(f"{prefix}_RedL", 'POINT'); rl.energy = 1400; rl.color = (1.0, 0.05, 0.05)
    bl = bpy.data.lights.new(f"{prefix}_BlueL", 'POINT'); bl.energy = 1400; bl.color = (0.05, 0.35, 1.0)
    red_l = par(bpy.data.objects.new(f"{prefix}_RedL", rl)); red_l.location = (-0.5, -0.1, 1.75); sc.collection.objects.link(red_l)
    blue_l = par(bpy.data.objects.new(f"{prefix}_BlueL", bl)); blue_l.location = (0.5, -0.1, 1.75); sc.collection.objects.link(blue_l)
    return root, red_l, blue_l

bike_nano, wn_list, flame_n, rider_n = build_superbike("Nano", mat_nano_body, mat_cyan, True, "NANO")
bike_dimas, wd_list, flame_d, rider_d = build_superbike("Dimas", mat_dimas_body, mat_amber, True, None)
car_pol1, p1_r, p1_b = build_police_car("Pol1")
car_pol2, p2_r, p2_b = build_police_car("Pol2")
car_pol3, p3_r, p3_b = build_police_car("Pol3")

# Standing Characters (Scene 5)
def build_char(prefix, torso_mat, back_label=None):
    root = bpy.data.objects.new(f"{prefix}_Char", None)
    sc.collection.objects.link(root)
    def par(o): o.parent = root; return o
    par(add_box(f"{prefix}_Torso", (0, 0, 1.25), (0.48, 0.26, 0.62), torso_mat, bevel=0.07))
    par(add_sphere(f"{prefix}_Head", (0, 0, 1.72), (0.145, 0.16, 0.165), mat_skin))
    par(add_sphere(f"{prefix}_Hair", (0, -0.02, 1.80), (0.155, 0.165, 0.11), mat_tire))
    la = par(add_cyl(f"{prefix}_LArm", (-0.30, 0, 1.24), 0.062, 0.56, torso_mat, segs=14))
    ra = par(add_cyl(f"{prefix}_RArm", (0.30, 0, 1.24), 0.062, 0.56, torso_mat, segs=14))
    par(add_cyl(f"{prefix}_LLeg", (-0.13, 0, 0.48), 0.082, 0.88, mat_tire, segs=14))
    par(add_cyl(f"{prefix}_RLeg", (0.13, 0, 0.48), 0.082, 0.88, mat_tire, segs=14))
    if back_label:
        bpy.ops.object.text_add(location=(0, -0.15, 1.28), rotation=(math.pi/2, 0, math.pi))
        tx = bpy.context.active_object
        tx.data.body = back_label; tx.data.size = 0.13; tx.data.align_x = 'CENTER'
        tx.data.materials.append(mat_cyan); par(tx)
    return root, la, ra

ch_nano, nano_la, nano_ra = build_char("NanoStand", mat_jacket, "NANO")
ch_rizal, riz_la, riz_ra = build_char("Rizal", mat_uniform)
cuff_l = add_torus("CuffL", (0,0,-20), 0.055, 0.014, mat_cuff, rot=(0,0,0), maj_seg=20, min_seg=10)
cuff_r = add_torus("CuffR", (0,0,-20), 0.055, 0.014, mat_cuff, rot=(0,0,0), maj_seg=20, min_seg=10)

# Dedicated rim light for dramatic close-ups (Scene 2 P6 & Scene 5 P14)
rim_data = bpy.data.lights.new("HeroRim", 'AREA')
rim_data.energy = 0.0; rim_data.size = 2.2; rim_data.color = (0.25, 0.88, 1.0)
rim_obj = bpy.data.objects.new("HeroRim", rim_data)
sc.collection.objects.link(rim_obj)

sparks = [add_box(f"Spark_{i}", (0,0,-20), (0.025, 0.42, 0.025), mat_spark) for i in range(22)]

cam_data = bpy.data.cameras.new("Cam")
cam_obj = bpy.data.objects.new("Cam", cam_data)
sc.collection.objects.link(cam_obj)
sc.camera = cam_obj
cam_data.dof.use_dof = True

def lerp(a, b, t): t = max(0.0, min(1.0, t)); return a + (b - a) * t
def smooth(t): t = max(0.0, min(1.0, t)); return t * t * (3.0 - 2.0 * t)
def set_pol(t, r, b, e=1600):
    on = math.sin(t * 16.0) > 0
    r.data.energy = e if on else 90.0
    b.data.energy = 90.0 if on else e

def place_cam(loc, target, lens=35, fstop=2.8):
    cam_obj.location = Vector(loc)
    d = Vector(target) - Vector(loc)
    cam_obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    cam_data.lens = lens
    cam_data.dof.focus_distance = max(0.4, d.length)
    cam_data.dof.aperture_fstop = fstop

def update_scene(f):
    t = f / float(args.fps)
    ch_nano.location = (0,0,-20); ch_rizal.location = (0,0,-20)
    cuff_l.location = (0,0,-20); cuff_r.location = (0,0,-20)
    car_pol1.location = (0,250,-20); car_pol2.location = (0,250,-20); car_pol3.location = (0,250,-20)
    rider_n.hide_render = False; rider_d.hide_render = False
    flame_n.hide_render = True; flame_d.hide_render = True
    rim_data.energy = 0.0
    for sp in sparks: sp.location = (0,0,-20)
    set_pol(t, p1_r, p1_b); set_pol(t+0.2, p2_r, p2_b); set_pol(t+0.4, p3_r, p3_b)

    spin = t * 24.0
    for wg in wn_list + wd_list:
        wg.rotation_euler = (spin, 0, 0)

    if t < 5.0:
        # P1: Drone descend over wet glowing street & 2 superbikes
        u = smooth(t / 5.0)
        bike_nano.location = (-1.6, 10.0, 0); bike_nano.rotation_euler = (0,0,0)
        bike_dimas.location = (1.6, 10.0, 0); bike_dimas.rotation_euler = (0,0,0)
        place_cam((0.4, -8.5 + u*8.0, 12.5 - u*9.2), (0, 13, 1.0), lens=28, fstop=4.0)

    elif t < 10.0:
        # P2: Hero close-up Nano superbike nose & helmet
        u = smooth((t - 5.0) / 5.0)
        bike_nano.location = (-1.6, 10.0, 0); bike_nano.rotation_euler = (0,0,0)
        bike_dimas.location = (1.6, 10.0, 0); bike_dimas.rotation_euler = (0,0,0)
        rim_data.energy = 260.0; rim_obj.location = (-3.6, 10.8, 2.2)
        place_cam((-0.3, 12.8 - u*0.8, 1.15), (-1.6, 10.2, 0.85), lens=45, fstop=2.0)

    elif t < 15.0:
        # P3: Over-shoulder both superbikes side-by-side staring down
        u = smooth((t - 10.0) / 5.0)
        bike_nano.location = (-1.5, 10.0, 0); bike_nano.rotation_euler = (0,0,0)
        bike_dimas.location = (1.5, 10.0, 0); bike_dimas.rotation_euler = (0,0,0)
        rim_data.energy = 280.0; rim_obj.location = (-4.0, 9.0, 2.6)
        place_cam((-3.4, 7.6 + u*0.4, 1.32), (0.8, 10.6, 0.85), lens=36, fstop=2.4)

    elif t < 20.0:
        # P4: Low-angle launch with exhaust flames!
        u = (t - 15.0) / 5.0
        yb = 10.0 + (u*u)*34.0
        bike_nano.location = (-1.5, yb, 0); bike_nano.rotation_euler = (0,0,0)
        bike_dimas.location = (1.5, yb+0.9, 0); bike_dimas.rotation_euler = (0,0,0)
        flame_n.hide_render = False; flame_d.hide_render = False
        place_cam((0.0, 6.2, 0.58), (0.0, yb+3.0, 1.0), lens=24, fstop=3.2)

    elif t < 28.0:
        # P5: Side tracking high speed
        u = (t - 20.0) / 8.0
        yn = 44.0 + u * 64.0
        bike_nano.location = (-1.5, yn, 0); bike_nano.rotation_euler = (0,0,0)
        bike_dimas.location = (1.5, yn+0.8, 0); bike_dimas.rotation_euler = (0,0,0)
        flame_n.hide_render = False; flame_d.hide_render = False
        place_cam((-5.4, yn + 0.5, 0.95), (0.0, yn + 0.5, 0.72), lens=32, fstop=2.8)

    elif t < 36.0:
        # P6: Slow-mo leaning superbike rear wheel & BRIGHT orange spark shower!
        u = (t - 28.0) / 8.0
        yn = 108.0 + u * 14.0
        bike_nano.location = (-1.5, yn, 0); bike_nano.rotation_euler = (0, math.radians(-16), 0)
        bike_dimas.location = (1.5, yn + 1.8, 0); bike_dimas.rotation_euler = (0, math.radians(-12), 0)
        flame_n.hide_render = False
        rim_data.energy = 420.0; rim_obj.location = (-3.6, yn - 0.5, 1.8)
        for i, sp in enumerate(sparks):
            ph = ((u * 2.2) + i * 0.065) % 1.0
            sp.location = (-1.45 - ph*0.95 + math.sin(i*1.9)*0.12, yn - 0.85 - ph*2.4, 0.08 + math.sin(ph*math.pi)*0.65)
            sp.rotation_euler = (math.radians(15), 0, (i % 5 - 2)*0.12)
        place_cam((-3.9, yn - 2.3, 0.52), (-1.45, yn - 0.35, 0.45), lens=38, fstop=2.2)

    elif t < 45.0:
        # P7: Overtake & side-swipe sparks
        u = (t - 36.0) / 9.0
        yn = 122.0 + u * 48.0
        sw = math.sin(max(0, min(1, (u-0.22)/0.25))*math.pi) * -1.4
        bike_nano.location = (-1.4, yn+u*2.4, 0); bike_nano.rotation_euler = (0, math.radians(-14), 0)
        bike_dimas.location = (1.6+sw, yn+0.8, 0); bike_dimas.rotation_euler = (0, math.radians(10), sw*0.05)
        flame_n.hide_render = False; flame_d.hide_render = False
        if 0.24 < u < 0.42:
            for i, sp in enumerate(sparks):
                sp.location = (-0.5 + math.sin(i*3.1+t*20)*0.3, yn+0.2-i*0.18, 0.55+(i%4)*0.1)
        place_cam((0.1, yn - 5.2, 1.35), (0.0, yn + 2.0, 0.8), lens=28, fstop=2.8)

    elif t < 52.0:
        # P8: Wide crane up police blockade + both superbikes
        u = smooth((t - 45.0) / 7.0)
        bike_nano.location = (-1.5, 178.0, 0); bike_nano.rotation_euler = (0,0,0)
        bike_dimas.location = (1.7, 180.0, 0); bike_dimas.rotation_euler = (0,0,0)
        car_pol1.location = (-2.2, 206.0, 0); car_pol1.rotation_euler = (0,0, math.radians(78))
        car_pol2.location = (2.2, 206.0, 0); car_pol2.rotation_euler = (0,0, math.radians(-78))
        place_cam((0.9, 171.5, 1.6 + u*6.0), (0.0, 202.0, 1.1), lens=28, fstop=3.5)

    elif t < 60.0:
        # P9: Dimas escapes into side alley
        u = (t - 52.0) / 8.0
        bike_nano.location = (-1.5, 182.0, 0); bike_nano.rotation_euler = (0,0,0)
        bike_dimas.location = (1.7+u*9.5, 182.0+u*13.0, 0); bike_dimas.rotation_euler = (0, math.radians(-22), -u*0.85)
        car_pol1.location = (-2.2, 206.0, 0); car_pol1.rotation_euler = (0,0, math.radians(78))
        car_pol2.location = (2.2, 206.0, 0); car_pol2.rotation_euler = (0,0, math.radians(-78))
        place_cam((-4.2, 176.5, 1.8), (bike_dimas.location.x, bike_dimas.location.y, 0.9), lens=32, fstop=2.8)

    elif t < 70.0:
        # P10: Nano boxed in
        u = (t - 60.0) / 10.0
        bike_nano.location = (-1.5, 182.0, 0); bike_nano.rotation_euler = (0,0,0)
        car_pol1.location = (-2.2, 206.0, 0); car_pol1.rotation_euler = (0,0, math.radians(78))
        car_pol2.location = (2.2, 206.0, 0); car_pol2.rotation_euler = (0,0, math.radians(-78))
        car_pol3.location = (-1.5, 170.0+u*3.0, 0)
        sh = math.sin(t * 14.0) * 0.05
        place_cam((-0.4+sh, 184.2, 1.25+sh*0.3), (-1.5, 182.1, 0.95), lens=42, fstop=2.0)

    elif t < 85.0:
        # P11: High-speed alley chase
        u = (t - 70.0) / 15.0
        yn = 60.0 + u * 115.0
        sw = math.sin(u * math.pi * 3.0) * 2.0
        lean = -math.cos(u * math.pi * 3.0) * 0.36
        bike_nano.location = (sw, yn, 0); bike_nano.rotation_euler = (0, lean, lean*0.25)
        car_pol3.location = (sw*0.7, yn - 8.5, 0)
        flame_n.hide_render = False
        sh = math.sin(t * 20.0) * 0.06
        place_cam((sw*0.7+sh, yn-6.2, 1.28+sh*0.3), (sw, yn+1.5, 0.85), lens=26, fstop=2.8)

    elif t < 100.0:
        # P12: Dead-end blockade hard brake stop inches from police bumper!
        u = (t - 85.0) / 15.0
        brk = 1.0 - (1.0 - min(1.0, u / 0.78)) ** 3
        yn = lerp(172.0, 201.4, brk)
        bike_nano.location = (0.0, yn, 0); bike_nano.rotation_euler = (0,0,0)
        car_pol1.location = (-2.3, 205.2, 0); car_pol1.rotation_euler = (0,0, math.radians(82))
        car_pol2.location = (2.3, 205.2, 0); car_pol2.rotation_euler = (0,0, math.radians(-82))
        place_cam((3.8, 200.4, 0.85), (0.0, 202.8, 0.78), lens=28, fstop=2.8)

    elif t < 110.0:
        # P13: Rizal steps out calmly
        u = smooth((t - 100.0) / 10.0)
        bike_nano.location = (0.4, 201.4, 0); bike_nano.rotation_euler = (0, math.radians(8), math.radians(-12))
        rider_n.hide_render = True
        car_pol1.location = (-2.3, 205.2, 0); car_pol1.rotation_euler = (0,0, math.radians(82))
        car_pol2.location = (2.3, 205.2, 0); car_pol2.rotation_euler = (0,0, math.radians(-82))
        ch_nano.location = (-0.9, 201.2, 0); ch_nano.rotation_euler = (0,0, math.radians(-20))
        nano_la.rotation_euler = (math.radians(-62), 0, 0); nano_ra.rotation_euler = (math.radians(-62), 0, 0)
        ch_rizal.location = (-0.85, lerp(203.8, 202.2, u), math.sin(t*2.2)*0.015); ch_rizal.rotation_euler = (0,0, math.radians(175))
        rim_data.energy = 320.0; rim_obj.location = (-3.4, 201.6, 2.3)
        place_cam((-3.8, 200.8, 1.42), (-0.7, 201.6, 1.15), lens=36, fstop=2.2)

    elif t < 125.0:
        # P14: Emotional dialogue + well-lit metallic handcuffs close-up!
        bike_nano.location = (0.65, 201.4, 0); bike_nano.rotation_euler = (0, math.radians(8), math.radians(-14))
        rider_n.hide_render = True
        car_pol1.location = (-2.3, 205.2, 0); car_pol1.rotation_euler = (0,0, math.radians(82))
        car_pol2.location = (2.3, 205.2, 0); car_pol2.rotation_euler = (0,0, math.radians(-82))
        ch_nano.location = (-0.95, 201.0, math.sin(t*2.0)*0.012); ch_nano.rotation_euler = (0,0, math.radians(180))
        nano_la.rotation_euler = (math.radians(15), 0, 0); nano_ra.rotation_euler = (math.radians(15), 0, 0)
        ch_rizal.location = (-0.85, 202.05, math.sin(t*2.0+1)*0.012); ch_rizal.rotation_euler = (0,0, math.radians(180))
        cuff_l.location = (-1.01, 200.78, 1.05)
        cuff_r.location = (-0.89, 200.78, 1.05)
        rim_data.energy = 380.0; rim_obj.location = (-2.6, 199.8, 2.1)
        place_cam((-2.85, 198.9, 1.45), (-0.8, 201.4, 1.25), lens=42, fstop=2.4)

    else:
        # P15: Aerial pull-back ending
        u = smooth((t - 125.0) / 25.0)
        car_pol3.location = (0.0, lerp(196.0, 140.0, u), 0); car_pol3.rotation_euler = (0,0, math.pi)
        place_cam((1.8, lerp(208.0, 224.0, u), lerp(4.0, 20.0, u)), (0.0, 175.0, 1.0), lens=26, fstop=4.0)

frames = list(range(args.start, args.end + 1, args.step))
print(f"Rendering {len(frames)} frames ({args.start}..{args.end}, step={args.step}, {args.samples}s, {args.pct}%)", flush=True)
for idx, f in enumerate(frames):
    fp = out_dir / f"{f:05d}.jpg"
    if fp.exists() and fp.stat().st_size > 1000: continue
    t0 = time.time()
    update_scene(f)
    sc.render.filepath = str(fp.resolve())
    bpy.ops.render.render(write_still=True)
    print(f"[{idx+1}/{len(frames)}] frame {f:05d}: {time.time()-t0:.2f}s", flush=True)
