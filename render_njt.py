"""
NANO: JALAN TERAKHIR — Neon-Noir 3D Cinematic Action-Drama (Blender 4.5 Cycles)
150s @ 24 fps = 3,600 frames across 15 storyboard panels.
Supports resume, configurable samples/pct, motion blur, DoF, AgX High Contrast.
"""
import argparse, math, os, pathlib, sys, time
import bpy
from mathutils import Vector, Euler

parser = argparse.ArgumentParser()
parser.add_argument("--out", default="frames")
parser.add_argument("--start", type=int, default=0)
parser.add_argument("--end", type=int, default=3599)
parser.add_argument("--step", type=int, default=1)
parser.add_argument("--fps", type=int, default=24)
parser.add_argument("--samples", type=int, default=12)
parser.add_argument("--pct", type=int, default=75)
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
cy.adaptive_threshold = 0.08
cy.use_denoising = True
cy.max_bounces = 4
cy.diffuse_bounces = 2
cy.glossy_bounces = 2
cy.volume_bounces = 0
sc.render.use_persistent_data = True
sc.render.resolution_x = 1280
sc.render.resolution_y = 720
sc.render.resolution_percentage = args.pct
sc.render.image_settings.file_format = 'JPEG'
sc.render.image_settings.quality = 94
sc.render.use_motion_blur = True
sc.render.motion_blur_shutter = 0.35
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - High Contrast'
sc.view_settings.exposure = 0.35

# --- World: Dark Neon-Noir Night + Subtle City Mist ---
w = bpy.data.worlds.new("NightNoir")
sc.world = w
w.use_nodes = True
wn = w.node_tree.nodes
wl = w.node_tree.links
bg = wn["Background"]
bg.inputs["Color"].default_value = (0.015, 0.025, 0.048, 1.0)
bg.inputs["Strength"].default_value = 0.45

# Helper functions
def make_mat(name, color=(0.1,0.1,0.1,1), metallic=0.0, rough=0.4, emit=None, emit_str=0.0, puddle=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = rough
    if emit is not None:
        bsdf.inputs["Emission Color"].default_value = (*emit, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_str
    if puddle:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = 2.8
        nz.inputs["Detail"].default_value = 6.0
        nz.inputs["Roughness"].default_value = 0.62
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = 0.36
        mr.inputs["From Max"].default_value = 0.62
        mr.inputs["To Min"].default_value = 0.04   # wet mirror puddle
        mr.inputs["To Max"].default_value = 0.46   # damp asphalt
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
    o.name = name
    o.scale = scale
    if mat:
        o.data.materials.append(mat)
    if bevel > 0:
        mod = o.modifiers.new("Bevel", 'BEVEL')
        mod.width = bevel
        mod.segments = 2
        bpy.ops.object.shade_smooth()
    return o

def add_cyl(name, loc, radius, depth, mat, rot=(0,0,0), segs=20):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=radius, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return o

# Materials palette (Teal-Orange + Cyan-Magenta + Warm Streetlight)
mat_asphalt = make_mat("Asphalt", (0.045, 0.05, 0.06, 1), metallic=0.1, rough=0.22, puddle=True)
mat_line = make_mat("LaneLine", (0.95, 0.72, 0.18, 1), rough=0.4, emit=(0.95, 0.65, 0.1), emit_str=0.4)
mat_build = make_mat("Building", (0.05, 0.055, 0.075, 1), rough=0.65)
mat_cyan = make_mat("NeonCyan", (0.0, 0.9, 1.0, 1), emit=(0.05, 0.85, 1.0), emit_str=14.0)
mat_magenta = make_mat("NeonMagenta", (1.0, 0.1, 0.55, 1), emit=(1.0, 0.08, 0.55), emit_str=14.0)
mat_amber = make_mat("AmberLamp", (1.0, 0.62, 0.18, 1), emit=(1.0, 0.58, 0.15), emit_str=12.0)
mat_head = make_mat("Headlight", (0.9, 0.96, 1.0, 1), emit=(0.85, 0.95, 1.0), emit_str=28.0)
mat_tail = make_mat("Taillight", (1.0, 0.05, 0.08, 1), emit=(1.0, 0.05, 0.05), emit_str=22.0)
mat_pol_red = make_mat("PolRed", (1.0, 0.03, 0.03, 1), emit=(1.0, 0.02, 0.02), emit_str=34.0)
mat_pol_blue = make_mat("PolBlue", (0.05, 0.35, 1.0, 1), emit=(0.05, 0.35, 1.0), emit_str=34.0)
mat_spark = make_mat("Spark", (1.0, 0.65, 0.15, 1), emit=(1.0, 0.55, 0.08), emit_str=45.0)
mat_nano_car = make_mat("NanoCar", (0.025, 0.03, 0.04, 1), metallic=0.88, rough=0.14)
mat_dimas_car = make_mat("DimasCar", (0.85, 0.28, 0.06, 1), metallic=0.85, rough=0.16)
mat_pol_car = make_mat("PolCar", (0.07, 0.085, 0.12, 1), metallic=0.75, rough=0.22)
mat_glass = make_mat("CarGlass", (0.02, 0.04, 0.07, 1), metallic=0.65, rough=0.06)
mat_wheel = make_mat("Wheel", (0.03, 0.03, 0.035, 1), rough=0.72)
mat_rim = make_mat("Rim", (0.72, 0.78, 0.85, 1), metallic=0.95, rough=0.18)
mat_jacket = make_mat("Jacket", (0.03, 0.03, 0.035, 1), rough=0.38)
mat_skin = make_mat("Skin", (0.72, 0.52, 0.38, 1), rough=0.55)
mat_uniform = make_mat("Uniform", (0.08, 0.12, 0.20, 1), rough=0.6)
mat_cuff = make_mat("Handcuff", (0.88, 0.90, 0.94, 1), metallic=0.98, rough=0.12)

# --- Build Wet Neon City Avenue (along Y axis: -20 to +280) ---
add_box("Road", (0, 130, -0.05), (16, 320, 0.1), mat_asphalt)
for y in range(-10, 290, 9):
    add_box(f"Dash_{y}", (0, y, 0.008), (0.18, 4.2, 0.015), mat_line)

# Buildings & Neon Signs lining both sides
for idx, y in enumerate(range(-5, 275, 18)):
    for side in (-1, 1):
        h = 12 + ((idx * 7 + (0 if side < 0 else 3)) % 14)
        bx = side * (12.5 + (idx % 3) * 0.8)
        add_box(f"B_{idx}_{side}", (bx, y, h/2), (9.0, 15.5, h), mat_build)
        # Neon sign strips
        nm = mat_cyan if (idx + (1 if side > 0 else 0)) % 2 == 0 else mat_magenta
        add_box(f"Neon_{idx}_{side}", (side * 7.85, y, 4.5 + (idx % 4) * 1.4), (0.25, 5.2, 0.42), nm)
        # Vertical neon accent
        add_box(f"NeonV_{idx}_{side}", (side * 7.85, y + 3.8, 6.2), (0.2, 0.22, 4.8), nm)
        # Streetlamp pole + amber head
        if idx % 2 == 0:
            add_cyl(f"Pole_{idx}_{side}", (side * 6.8, y, 3.6), 0.09, 7.2, mat_build, segs=8)
            add_box(f"Lamp_{idx}_{side}", (side * 5.8, y, 7.2), (1.8, 0.35, 0.18), mat_amber)
            lt = bpy.data.lights.new(f"SL_{idx}_{side}", 'POINT')
            lt.energy = 650.0
            lt.color = (1.0, 0.65, 0.28) if side > 0 else (0.25, 0.85, 1.0)
            lt.shadow_soft_size = 0.8
            lo = bpy.data.objects.new(f"SL_{idx}_{side}", lt)
            lo.location = (side * 5.6, y, 6.9)
            sc.collection.objects.link(lo)

# Overhead Traffic Light (at y=42)
add_cyl("TL_Pole", (6.8, 42, 4.2), 0.12, 8.4, mat_build, segs=8)
add_box("TL_Arm", (2.0, 42, 7.8), (10.0, 0.22, 0.22), mat_build)
add_box("TL_Box", (0.0, 42, 7.3), (1.8, 0.45, 0.55), mat_build)
add_cyl("TL_Red", (0.0, 41.72, 7.3), 0.2, 0.1, mat_tail, rot=(math.pi/2,0,0), segs=16)

# Helper: Stylized Sports/Police Car with articulated wheel refs
def build_car(prefix, body_mat, is_police=False):
    root = bpy.data.objects.new(f"{prefix}_Root", None)
    sc.collection.objects.link(root)
    def par(obj):
        obj.parent = root
        return obj
    # Main chassis & cabin
    par(add_box(f"{prefix}_Body", (0, 0, 0.55), (1.92, 4.35, 0.62), body_mat, bevel=0.14))
    par(add_box(f"{prefix}_Cabin", (0, -0.25, 1.05), (1.58, 2.05, 0.56), mat_glass, bevel=0.18))
    par(add_box(f"{prefix}_Hood", (0, 1.25, 0.82), (1.68, 1.45, 0.18), body_mat, bevel=0.06))
    par(add_box(f"{prefix}_Wing", (0, -1.95, 1.08), (1.78, 0.34, 0.08), body_mat))
    # Headlights & Taillights
    for sx in (-0.68, 0.68):
        par(add_box(f"{prefix}_HL_{sx}", (sx, 2.18, 0.58), (0.42, 0.08, 0.14), mat_head))
        par(add_box(f"{prefix}_TL_{sx}", (sx, -2.18, 0.62), (0.52, 0.08, 0.14), mat_tail))
    # Headlight spot beams
    spot = bpy.data.lights.new(f"{prefix}_Beam", 'SPOT')
    spot.energy = 1400.0
    spot.color = (0.85, 0.94, 1.0)
    spot.spot_size = math.radians(48)
    spot.spot_blend = 0.45
    so = bpy.data.objects.new(f"{prefix}_Beam", spot)
    so.location = (0, 2.25, 0.62)
    so.rotation_euler = (math.radians(82), 0, 0)
    sc.collection.objects.link(so)
    par(so)
    wheels = []
    for wx in (-0.98, 0.98):
        for wy in (-1.32, 1.32):
            w_obj = par(add_cyl(f"{prefix}_W_{wx}_{wy}", (wx, wy, 0.36), 0.36, 0.28, mat_wheel, rot=(0, math.pi/2, 0), segs=22))
            r_obj = par(add_cyl(f"{prefix}_R_{wx}_{wy}", (wx*1.03, wy, 0.36), 0.21, 0.30, mat_rim, rot=(0, math.pi/2, 0), segs=12))
            wheels.append(w_obj)
    red_l = blue_l = None
    if is_police:
        par(add_box(f"{prefix}_BarBase", (0, -0.1, 1.40), (1.15, 0.28, 0.10), mat_build))
        par(add_box(f"{prefix}_BarR", (-0.36, -0.1, 1.46), (0.42, 0.22, 0.12), mat_pol_red))
        par(add_box(f"{prefix}_BarB", (0.36, -0.1, 1.46), (0.42, 0.22, 0.12), mat_pol_blue))
        rl = bpy.data.lights.new(f"{prefix}_RedL", 'POINT'); rl.energy = 1200; rl.color = (1.0, 0.05, 0.05)
        bl = bpy.data.lights.new(f"{prefix}_BlueL", 'POINT'); bl.energy = 1200; bl.color = (0.05, 0.35, 1.0)
        red_l = par(bpy.data.objects.new(f"{prefix}_RedL", rl)); red_l.location = (-0.5, -0.1, 1.75); sc.collection.objects.link(red_l)
        blue_l = par(bpy.data.objects.new(f"{prefix}_BlueL", bl)); blue_l.location = (0.5, -0.1, 1.75); sc.collection.objects.link(blue_l)
    return root, wheels, red_l, blue_l

car_nano, wn_list, _, _ = build_car("Nano", mat_nano_car)
car_dimas, wd_list, _, _ = build_car("Dimas", mat_dimas_car)
car_pol1, wp1, p1_r, p1_b = build_car("Pol1", mat_pol_car, is_police=True)
car_pol2, wp2, p2_r, p2_b = build_car("Pol2", mat_pol_car, is_police=True)
car_pol3, wp3, p3_r, p3_b = build_car("Pol3", mat_pol_car, is_police=True)

# Articulated Characters (Nano & Bripka Rizal for Scene 5)
def build_char(prefix, torso_mat, back_label=None):
    root = bpy.data.objects.new(f"{prefix}_Char", None)
    sc.collection.objects.link(root)
    def par(obj):
        obj.parent = root
        return obj
    par(add_box(f"{prefix}_Torso", (0, 0, 1.25), (0.48, 0.26, 0.62), torso_mat, bevel=0.06))
    par(add_cyl(f"{prefix}_Head", (0, 0, 1.73), 0.145, 0.29, mat_skin, segs=18))
    par(add_box(f"{prefix}_Hair", (0, -0.02, 1.84), (0.31, 0.29, 0.14), mat_wheel, bevel=0.04))
    la = par(add_cyl(f"{prefix}_LArm", (-0.31, 0, 1.26), 0.065, 0.56, torso_mat, segs=12))
    ra = par(add_cyl(f"{prefix}_RArm", (0.31, 0, 1.26), 0.065, 0.56, torso_mat, segs=12))
    par(add_cyl(f"{prefix}_LLeg", (-0.13, 0, 0.48), 0.085, 0.88, mat_wheel, segs=12))
    par(add_cyl(f"{prefix}_RLeg", (0.13, 0, 0.48), 0.085, 0.88, mat_wheel, segs=12))
    if back_label:
        bpy.ops.object.text_add(location=(0, -0.145, 1.28), rotation=(math.pi/2, 0, math.pi))
        txt = bpy.context.active_object
        txt.data.body = back_label
        txt.data.size = 0.13
        txt.data.align_x = 'CENTER'
        txt.data.materials.append(mat_cyan)
        par(txt)
    return root, la, ra

ch_nano, nano_la, nano_ra = build_char("Nano", mat_jacket, back_label="NANO")
ch_rizal, riz_la, riz_ra = build_char("Rizal", mat_uniform)
cuff_l = add_cyl("CuffL", (0, 0, -5), 0.055, 0.03, mat_cuff, segs=16)
cuff_r = add_cyl("CuffR", (0, 0, -5), 0.055, 0.03, mat_cuff, segs=16)

# Sparks pool (glowing particles for slow-mo & collision)
sparks = []
for i in range(18):
    sparks.append(add_box(f"Spark_{i}", (0, 0, -10), (0.04, 0.34, 0.04), mat_spark))

# Camera setup
cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 35
cam_obj = bpy.data.objects.new("Cam", cam_data)
sc.collection.objects.link(cam_obj)
sc.camera = cam_obj
cam_data.dof.use_dof = True

def lerp(a, b, t):
    t = max(0.0, min(1.0, t))
    return a + (b - a) * t

def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)

def set_police_flash(t, r_obj, b_obj, intensity=1400.0):
    on_r = math.sin(t * 16.0) > 0
    if r_obj: r_obj.data.energy = intensity if on_r else 80.0
    if b_obj: b_obj.data.energy = 80.0 if on_r else intensity

def place_cam(loc, target, lens=35, fstop=2.8):
    cam_obj.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    cam_data.lens = lens
    cam_data.dof.focus_distance = max(0.5, direction.length)
    cam_data.dof.aperture_fstop = fstop

def update_scene(f):
    t = f / float(args.fps)
    # Hide characters/cuffs/sparks by default
    ch_nano.location = (0, 0, -20)
    ch_rizal.location = (0, 0, -20)
    cuff_l.location = (0, 0, -20)
    cuff_r.location = (0, 0, -20)
    for sp in sparks:
        sp.location = (0, 0, -20)

    # Default police car parks
    car_pol1.location = (0, 250, -20)
    car_pol2.location = (0, 250, -20)
    car_pol3.location = (0, 250, -20)
    set_police_flash(t, p1_r, p1_b, 1400)
    set_police_flash(t + 0.2, p2_r, p2_b, 1400)
    set_police_flash(t + 0.4, p3_r, p3_b, 1400)

    # Wheel spin helper
    spin = t * 18.0
    for w_list in (wn_list, wd_list):
        for w_o in w_list:
            w_o.rotation_euler = (spin, math.pi/2, 0)

    if t < 5.0:
        # P1: Drone descend over wet glowing city
        u = smooth(t / 5.0)
        car_nano.location = (-2.1, 10.0, 0); car_nano.rotation_euler = (0,0,0)
        car_dimas.location = (2.1, 10.0, 0); car_dimas.rotation_euler = (0,0,0)
        place_cam((0.5, -10.0 + u*9.0, 14.0 - u*10.5), (0, 16, 1.2), lens=28, fstop=4.0)

    elif t < 10.0:
        # P2: Close-up Nano car + rim light slow push-in
        u = smooth((t - 5.0) / 5.0)
        car_nano.location = (-2.1, 10.0, 0); car_nano.rotation_euler = (0,0,0)
        car_dimas.location = (2.1, 10.0, 0); car_dimas.rotation_euler = (0,0,0)
        place_cam((-0.8, 12.6 - u*1.1, 1.35), (-2.1, 10.2, 0.95), lens=50, fstop=1.8)

    elif t < 15.0:
        # P3: Over-shoulder Nano vs Dimas stare-down
        u = smooth((t - 10.0) / 5.0)
        car_nano.location = (-2.1, 10.0, 0); car_nano.rotation_euler = (0,0,0)
        car_dimas.location = (2.1, 10.0, 0); car_dimas.rotation_euler = (0,0,0)
        place_cam((-4.2, 6.8 + u*0.8, 1.45), (1.8, 11.2, 0.9), lens=38, fstop=2.4)

    elif t < 20.0:
        # P4: Low-angle launch under red traffic light
        u = (t - 15.0) / 5.0
        y_base = 10.0 + (u*u) * 34.0
        car_nano.location = (-2.1, y_base, 0); car_nano.rotation_euler = (0,0,0)
        car_dimas.location = (2.1, y_base + 1.2, 0); car_dimas.rotation_euler = (0,0,0)
        place_cam((0.0, 6.0, 0.65), (0.0, y_base + 4.0, 1.3), lens=24, fstop=3.2)

    elif t < 28.0:
        # P5: High-speed side tracking
        u = (t - 20.0) / 8.0
        yn = 44.0 + u * 64.0
        yd = 45.2 + u * 62.0
        car_nano.location = (-2.1, yn, 0); car_nano.rotation_euler = (0,0,0)
        car_dimas.location = (2.1, yd, 0); car_dimas.rotation_euler = (0,0,0)
        place_cam((-7.2, yn + 1.5, 1.25), (0.0, yn + 3.0, 0.9), lens=32, fstop=2.8)

    elif t < 36.0:
        # P6: Slow-motion wheel close-up + sparks spray!
        u = (t - 28.0) / 8.0
        yn = 108.0 + u * 16.0
        car_nano.location = (-2.1, yn, 0); car_nano.rotation_euler = (0,0,0)
        car_dimas.location = (2.1, yn + 2.5, 0)
        for i, sp in enumerate(sparks):
            phase = ((u * 2.5) + i * 0.08) % 1.0
            sp.location = (-1.15 - phase*0.65, yn - 1.2 - phase*2.6, 0.12 + math.sin(phase*math.pi)*0.55)
            sp.rotation_euler = (0.1, 0.0, (i % 5 - 2) * 0.15)
        place_cam((-4.1, yn - 1.8, 0.42), (-1.4, yn - 0.6, 0.36), lens=55, fstop=1.6)

    elif t < 45.0:
        # P7: Overtake + side swipe impact flash!
        u = (t - 36.0) / 9.0
        yn = 124.0 + u * 48.0
        swerve = math.sin(max(0, min(1, (u - 0.22)/0.25)) * math.pi) * -2.2
        car_nano.location = (-1.8, yn + u*2.8, 0); car_nano.rotation_euler = (0,0,0)
        car_dimas.location = (2.1 + swerve, yn + 1.0, 0); car_dimas.rotation_euler = (0,0, swerve*0.04)
        if 0.24 < u < 0.42:
            for i, sp in enumerate(sparks):
                sp.location = (-0.75 + math.sin(i*3.1+t*20)*0.4, yn + 0.4 - i*0.22, 0.55 + (i%4)*0.12)
        shake = math.sin(t * 28.0) * 0.08
        place_cam((0.2 + shake, yn - 6.8, 1.8 + shake*0.5), (0.0, yn + 4.0, 1.0), lens=28, fstop=2.8)

    elif t < 52.0:
        # P8: Wide crane up revealing police blockade
        u = smooth((t - 45.0) / 7.0)
        car_nano.location = (-1.8, 178.0, 0); car_nano.rotation_euler = (0,0,0)
        car_dimas.location = (2.2, 180.0, 0); car_dimas.rotation_euler = (0,0,0)
        car_pol1.location = (-2.2, 206.0, 0); car_pol1.rotation_euler = (0,0, math.radians(78))
        car_pol2.location = (2.2, 206.0, 0); car_pol2.rotation_euler = (0,0, math.radians(-78))
        place_cam((1.0, 171.0, 1.6 + u*6.5), (0.0, 202.0, 1.2), lens=28, fstop=3.5)

    elif t < 60.0:
        # P9: Dimas escapes down side alley
        u = (t - 52.0) / 8.0
        car_nano.location = (-1.8, 182.0, 0); car_nano.rotation_euler = (0,0,0)
        car_dimas.location = (2.2 + u*10.0, 182.0 + u*14.0, 0); car_dimas.rotation_euler = (0,0, -u*0.85)
        car_pol1.location = (-2.2, 206.0, 0); car_pol1.rotation_euler = (0,0, math.radians(78))
        car_pol2.location = (2.2, 206.0, 0); car_pol2.rotation_euler = (0,0, math.radians(-78))
        place_cam((-4.5, 176.0, 2.0), (car_dimas.location.x, car_dimas.location.y, 1.0), lens=32, fstop=2.8)

    elif t < 70.0:
        # P10: Nano boxed in close-up shake
        u = (t - 60.0) / 10.0
        car_nano.location = (-1.8, 182.0, 0); car_nano.rotation_euler = (0,0,0)
        car_pol1.location = (-2.2, 206.0, 0); car_pol1.rotation_euler = (0,0, math.radians(78))
        car_pol2.location = (2.2, 206.0, 0); car_pol2.rotation_euler = (0,0, math.radians(-78))
        car_pol3.location = (-1.8, 170.0 + u*3.0, 0); car_pol3.rotation_euler = (0,0,0)
        sh = math.sin(t * 14.0) * 0.06
        place_cam((-0.6 + sh, 184.4, 1.28 + sh*0.4), (-1.8, 182.1, 0.95), lens=45, fstop=1.8)

    elif t < 85.0:
        # P11: High-speed chase dashcam handheld
        u = (t - 70.0) / 15.0
        yn = 60.0 + u * 115.0
        sw = math.sin(u * math.pi * 3.0) * 2.1
        car_nano.location = (sw, yn, 0); car_nano.rotation_euler = (0,0, -math.cos(u*math.pi*3.0)*0.12)
        car_pol3.location = (sw * 0.7, yn - 8.5, 0); car_pol3.rotation_euler = (0,0, -math.cos(u*math.pi*3.0)*0.1)
        sh = math.sin(t * 22.0) * 0.07
        place_cam((sw*0.7 + sh, yn - 6.6, 1.35 + sh*0.3), (sw, yn + 2.0, 0.9), lens=26, fstop=2.8)

    elif t < 100.0:
        # P12: Dead-end alley blockade, hard brake stop inches from bumper
        u = (t - 85.0) / 15.0
        brk = 1.0 - (1.0 - min(1.0, u / 0.78)) ** 3
        yn = lerp(172.0, 200.5, brk)
        car_nano.location = (0.0, yn, 0); car_nano.rotation_euler = (0,0,0)
        car_pol1.location = (-2.3, 205.2, 0); car_pol1.rotation_euler = (0,0, math.radians(82))
        car_pol2.location = (2.3, 205.2, 0); car_pol2.rotation_euler = (0,0, math.radians(-82))
        place_cam((4.6, 199.5, 0.9), (0.0, 203.0, 0.9), lens=28, fstop=2.8)

    elif t < 110.0:
        # P13: Bripka Rizal steps out, approaches calmly
        u = smooth((t - 100.0) / 10.0)
        car_nano.location = (0.0, 200.5, 0)
        car_pol1.location = (-2.3, 205.2, 0); car_pol1.rotation_euler = (0,0, math.radians(82))
        car_pol2.location = (2.3, 205.2, 0); car_pol2.rotation_euler = (0,0, math.radians(-82))
        ch_nano.location = (-1.65, 200.5, 0); ch_nano.rotation_euler = (0,0, math.radians(-20))
        # Subtle breathing & raised hands
        breath = math.sin(t * 2.2) * 0.015
        nano_la.rotation_euler = (math.radians(-65), 0, 0)
        nano_ra.rotation_euler = (math.radians(-65), 0, 0)
        ch_rizal.location = (-1.5, lerp(203.8, 201.7, u), breath)
        ch_rizal.rotation_euler = (0,0, math.radians(175))
        place_cam((-4.6, 201.2, 1.45), (-1.5, 201.6, 1.25), lens=38, fstop=2.0)

    elif t < 125.0:
        # P14: Emotional dialogue + handcuffs extreme close-up!
        u = (t - 110.0) / 15.0
        car_nano.location = (0.0, 200.5, 0)
        car_pol1.location = (-2.3, 205.2, 0); car_pol1.rotation_euler = (0,0, math.radians(82))
        car_pol2.location = (2.3, 205.2, 0); car_pol2.rotation_euler = (0,0, math.radians(-82))
        ch_nano.location = (-1.65, 200.5, math.sin(t*2.0)*0.012); ch_nano.rotation_euler = (0,0, math.radians(180))
        ch_rizal.location = (-1.55, 201.4, math.sin(t*2.0+1)*0.012); ch_rizal.rotation_euler = (0,0, math.radians(180))
        cuff_l.location = (-1.70, 200.28, 1.08)
        cuff_r.location = (-1.60, 200.28, 1.08)
        if 7.0 < u*15.0 < 10.5:
            place_cam((-2.45, 199.7, 1.15), (-1.65, 200.28, 1.08), lens=65, fstop=1.6)
        else:
            place_cam((-3.4, 198.2, 1.52), (-1.6, 200.9, 1.38), lens=50, fstop=2.0)

    else:
        # P15: Aerial drone pull-back as patrol car leaves quiet neon street
        u = smooth((t - 125.0) / 25.0)
        car_pol3.location = (0.0, lerp(196.0, 140.0, u), 0); car_pol3.rotation_euler = (0,0, math.pi)
        place_cam((1.8, lerp(208.0, 224.0, u), lerp(4.0, 20.0, u)), (0.0, 175.0, 1.0), lens=26, fstop=4.0)

# Render loop with resume
frames = list(range(args.start, args.end + 1, args.step))
print(f"Rendering {len(frames)} frames ({args.start}..{args.end}, step={args.step}, {args.samples} samples, {args.pct}%)", flush=True)
for idx, f in enumerate(frames):
    fp = out_dir / f"{f:05d}.jpg"
    if fp.exists() and fp.stat().st_size > 1000:
        continue
    t0 = time.time()
    update_scene(f)
    sc.render.filepath = str(fp.resolve())
    bpy.ops.render.render(write_still=True)
    if idx % 20 == 0 or idx < 3 or idx == len(frames) - 1:
        print(f"[{idx+1}/{len(frames)}] frame {f:05d}: {time.time()-t0:.2f}s", flush=True)
print("RENDER COMPLETE!", flush=True)
