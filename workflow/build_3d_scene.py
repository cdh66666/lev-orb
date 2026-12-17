# -*- coding: utf-8 -*-
"""lev-orb 整机 3D 建模 + Cycles 渲染（Blender 无头）。
读取 hardware/spec/lev-orb-mech.json，导入真实 PCB 3D（hardware/build/3d/lev-orb-base.obj.zip），
搭底座（外壳/PCB/4 线圈/环磁/LED 环/顶盖）与悬浮球（亚克力壳/悬浮磁体/立轴/双叶片 POV 转子），
按 --shot 输出单张渲染图（raw，后续由 workflow/postfx_3d.py 加辉光/标注）。

用法:
  blender --background --python workflow/build_3d_scene.py -- --shot full_hero --res 1200x1500 --samples 64 --out out.png
shots: base_assembled | base_internals | base_exploded | orb_detail | orb_exploded | full_hero | full_night | full_front
"""
import bpy, bmesh, json, math, os, sys, argparse, zipfile, tempfile, shutil
from mathutils import Vector, Matrix, noise

S = 0.001  # mm -> m at final scale step
PI = math.pi


def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--shot", default="full_hero")
    ap.add_argument("--res", default="1200x1500")
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--out", required=True)
    ap.add_argument("--root", default=".")
    ap.add_argument("--obj", default="")
    ap.add_argument("--pov", type=int, default=1)
    return ap.parse_args(argv)


A = parse_args()
ROOT = os.path.abspath(A.root)
SPEC = json.load(open(os.path.join(ROOT, "hardware", "spec", "lev-orb-mech.json"), encoding="utf-8"))
B = SPEC["base"]; O = SPEC["orb"]; R = O["rotor"]
OBJ_ZIP = A.obj or os.path.join(ROOT, "hardware", "build", "3d", "lev-orb-base.obj.zip")

# ---------------------------------------------------------------- scene reset
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 1.0

cols = {}
for n in ["BaseBody", "BasePCB", "BaseCoils", "BaseMagnet", "BaseStand", "BaseLED", "BaseCover",
          "OrbShell", "OrbFloat", "Rotor", "POV", "Studio"]:
    c = bpy.data.collections.new(n)
    scene.collection.children.link(c)
    cols[n] = c


def link(ob, col):
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    cols[col].objects.link(ob)


# ---------------------------------------------------------------- materials
def mat(name, base=(0.5, 0.5, 0.5), metallic=0.0, rough=0.4, ior=1.45, trans=0.0, emit=None, emit_strength=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes.get("Principled BSDF")
    def si(k, v):
        if k in b.inputs:
            b.inputs[k].default_value = v
    si("Base Color", (base[0], base[1], base[2], 1.0))
    si("Metallic", metallic)
    si("Roughness", rough)
    si("IOR", ior)
    si("Transmission Weight", trans)
    if emit is not None:
        si("Emission Color", (emit[0], emit[1], emit[2], 1.0))
        si("Emission Strength", emit_strength)
    return m


M = {
    "body": mat("M_body_alu", (0.035, 0.038, 0.045), 0.85, 0.34),
    "rim": mat("M_rim_alu", (0.055, 0.058, 0.066), 0.9, 0.26),
    "dark": mat("M_dark_plastic", (0.012, 0.013, 0.016), 0.0, 0.55),
    "rubber": mat("M_rubber", (0.008, 0.008, 0.009), 0.0, 0.85),
    "brass": mat("M_brass", (0.72, 0.52, 0.20), 1.0, 0.28),
    "steel": mat("M_steel", (0.62, 0.64, 0.67), 1.0, 0.25),
    "copper": mat("M_copper", (0.80, 0.36, 0.13), 1.0, 0.30),
    "copper_d": mat("M_copper_dark", (0.55, 0.22, 0.08), 1.0, 0.42),
    "ferrite": mat("M_ferrite", (0.03, 0.03, 0.035), 0.3, 0.6),
    "magnet_base": mat("M_magnet_base", (0.045, 0.047, 0.055), 0.25, 0.52),
    "n52": mat("M_n52_ni", (0.78, 0.79, 0.82), 1.0, 0.16),
    "pcb_black": mat("M_pcb_black", (0.02, 0.03, 0.045), 0.1, 0.42),
    "pcb_rotor": mat("M_pcb_rotor", (0.015, 0.06, 0.11), 0.15, 0.38),
    "glass_cover": mat("M_glass_cover", (0.70, 0.79, 0.90), 0.0, 0.025, ior=1.49, trans=1.0),
    "glass_acr": mat("M_acrylic", (0.92, 0.97, 1.0), 0.0, 0.07, ior=1.46, trans=1.0),
    "diffuser": mat("M_diffuser", (0.72, 0.85, 0.95), 0.0, 0.45, ior=1.4, trans=0.65),
    "pc_clear": mat("M_pc_blade", (0.72, 0.86, 0.95), 0.0, 0.25, ior=1.5, trans=0.85),
    "lipop": mat("M_lipo", (0.55, 0.62, 0.75), 0.35, 0.32),
    "label": mat("M_label", (0.82, 0.84, 0.86), 0.0, 0.6),
    "white_led": mat("M_led_pkg", (0.16, 0.17, 0.19), 0.1, 0.5),
    "gold": mat("M_gold", (0.85, 0.62, 0.22), 1.0, 0.25),
    "ir_dark": mat("M_ir_led", (0.12, 0.02, 0.02), 0.0, 0.3, emit=(1.0, 0.08, 0.03), emit_strength=2.5),
}
E_LED = {
    28.0: mat("E_led_warm", (0.05, 0.03, 0.01), 0.0, 0.3, emit=(1.0, 0.30, 0.03), emit_strength=2.6),
    36.0: mat("E_led_cyan", (0.01, 0.04, 0.05), 0.0, 0.3, emit=(0.0, 0.52, 1.0), emit_strength=2.8),
    44.0: mat("E_led_blue", (0.01, 0.02, 0.06), 0.0, 0.3, emit=(0.08, 0.18, 1.0), emit_strength=3.0),
}
E_RING = mat("E_led_ring", (0.01, 0.04, 0.06), 0.0, 0.3, emit=(0.05, 0.62, 1.0), emit_strength=4.2)
M_FL = mat("M_floor", (0.006, 0.007, 0.010), 0.35, 0.30)

# ---------------------------------------------------------------- geometry helpers
def _finish(ob, m, col, smooth=False):
    if m:
        ob.data.materials.append(m)
    if smooth and hasattr(ob.data, "polygons"):
        for p in ob.data.polygons:
            p.use_smooth = True
    link(ob, col)
    return ob


def cyl(name, r, h, x, y, z, m, col, segs=96, axis="Z", smooth=False):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=r, depth=h, location=(x, y, z))
    ob = bpy.context.object
    ob.name = name
    if axis == "X":
        ob.rotation_euler[1] = PI / 2
    elif axis == "Y":
        ob.rotation_euler[0] = PI / 2
    return _finish(ob, m, col, smooth)


def box(name, sx, sy, sz, x, y, z, m, col, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z))
    ob = bpy.context.object
    ob.name = name
    ob.scale = (sx, sy, sz)
    ob.rotation_euler = rot
    return _finish(ob, m, col)


def sphere(name, r, x, y, z, m, col, segs=128, rings=64, smooth=True):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=r, location=(x, y, z))
    ob = bpy.context.object
    ob.name = name
    return _finish(ob, m, col, smooth)


def torus(name, major, minor, x, y, z, m, col, mseg=64, nseg=12):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, major_segments=mseg,
                                     minor_segments=nseg, location=(x, y, z))
    ob = bpy.context.object
    ob.name = name
    return _finish(ob, m, col, True)


def mesh_obj(name, verts, faces, m, col, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    # recalc normals
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    col_obj = cols[col]
    col_obj.objects.link(ob)
    if m:
        me.materials.append(m)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    return ob


def ring_mesh(name, r_in, r_out, z0, z1, m, col, seg=128):
    verts = []; faces = []
    for z in (z0, z1):
        for r in (r_in, r_out):
            for i in range(seg):
                a = 2 * PI * i / seg
                verts.append((r * math.cos(a), r * math.sin(a), z))
    # index: layer z (0/1), radius (0=in,1=out), i
    def idx(zl, rl, i):
        return (zl * 2 + rl) * seg + (i % seg)
    for i in range(seg):
        j = i + 1
        faces.append((idx(0, 1, i), idx(0, 1, j), idx(1, 1, j), idx(1, 1, i)))  # outer
        faces.append((idx(1, 0, i), idx(1, 0, j), idx(0, 0, j), idx(0, 0, i)))  # inner
        faces.append((idx(1, 1, i), idx(1, 1, j), idx(1, 0, j), idx(1, 0, i)))  # top
        faces.append((idx(0, 0, i), idx(0, 0, j), idx(0, 1, j), idx(0, 1, i)))  # bottom
    return mesh_obj(name, verts, faces, m, col)


def arc_strip(name, rc, t0, t1, w, th, side, m, col, seg=48, zoff=0.0):
    """半圆弧带：在 XZ 平面内，圆心在 (0,zoff)，半径 rc；side=+1 在 +X 侧，-1 在 -X 侧。"""
    verts = []; faces = []
    for k in range(seg + 1):
        t = t0 + (t1 - t0) * k / seg
        rad = Vector((side * math.sin(t), 0.0, math.cos(t)))
        c = Vector((side * rc * math.sin(t), 0.0, rc * math.cos(t) + zoff))
        for dr in (-w / 2, w / 2):
            for dy in (-th / 2, th / 2):
                p = c + rad * dr + Vector((0, dy, 0))
                verts.append(tuple(p))
    # each station: 4 verts: (dr-,dy-), (dr-,dy+), (dr+,dy-), (dr+,dy+)
    def idx(k, dr_i, dy_i):
        return k * 4 + dr_i * 2 + dy_i
    for k in range(seg):
        # side faces (4 sides of rectangular cross-section)
        faces.append((idx(k, 0, 0), idx(k + 1, 0, 0), idx(k + 1, 0, 1), idx(k, 0, 1)))
        faces.append((idx(k, 1, 1), idx(k + 1, 1, 1), idx(k + 1, 1, 0), idx(k, 1, 0)))
        faces.append((idx(k, 0, 1), idx(k + 1, 0, 1), idx(k + 1, 1, 1), idx(k, 1, 1)))
        faces.append((idx(k, 1, 0), idx(k + 1, 1, 0), idx(k + 1, 0, 0), idx(k, 0, 0)))
    # end caps
    faces.append((idx(0, 0, 0), idx(0, 0, 1), idx(0, 1, 1), idx(0, 1, 0)))
    faces.append((idx(seg, 0, 0), idx(seg, 1, 0), idx(seg, 1, 1), idx(seg, 0, 1)))
    return mesh_obj(name, verts, faces, m, col)


def wire(name, pts, radius, m, col):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (p[0], p[1], p[2], 1.0)
    cu.bevel_depth = radius
    cu.bevel_resolution = 3
    ob = bpy.data.objects.new(name, cu)
    cols[col].objects.link(ob)
    cu.materials.append(m)
    return ob


# ================================================================ BASE
BASE_COL = 2.0  # feet top / body bottom z

# feet
for i, ang in enumerate(B["feet"]["angles_deg"]):
    a = math.radians(ang)
    cyl(f"foot{i}", B["feet"]["r"], B["feet"]["h"], B["feet"]["ring_r"] * math.cos(a),
        B["feet"]["ring_r"] * math.sin(a), B["feet"]["h"] / 2, M["rubber"], "BaseBody", segs=48)

# body: bottom plate + wall tube
cyl("base_bottom", B["outer_d"] / 2, B["floor_z1"], 0, 0, (B["floor_z0"] + B["floor_z1"]) / 2, M["body"], "BaseBody", segs=160)
ring_mesh("base_wall", B["outer_d"] / 2 - B["wall_t"], B["outer_d"] / 2, B["floor_z1"], B["body_top_z"], M["body"], "BaseBody", seg=160)
# subtle decorative groove ring on outer wall
ring_mesh("base_groove", B["outer_d"] / 2 - 0.2, B["outer_d"] / 2 + 0.35, 9.6, 10.4, M["rim"], "BaseBody", seg=160)
# inner bottom ring for cable/PCB clearance
ring_mesh("base_floor_step", 54.0, 56.0, B["floor_z1"], B["floor_z1"] + 2.0, M["body"], "BaseBody", seg=160)

# port bezels on wall (east USB-C / west DC)
box("usbc_bezel", 1.4, 12.0, 5.4, B["outer_d"] / 2 + 0.3, 0.0, 31.0, M["dark"], "BaseBody")
box("usbc_bezel_rim", 1.5, 13.0, 6.4, B["outer_d"] / 2 + 0.15, 0.0, 31.0, M["steel"], "BaseBody")
box("usbc_slot", 1.6, 9.6, 3.6, B["outer_d"] / 2 + 0.35, 0.0, 31.0, M["rubber"], "BaseBody")
cyl("dc_bezel", 5.6, 1.2, -B["outer_d"] / 2 - 0.25, 0.0, 29.8, M["dark"], "BaseBody", segs=64, axis="X")
cyl("dc_ring", 3.6, 1.4, -B["outer_d"] / 2 - 0.35, 0.0, 29.8, M["steel"], "BaseBody", segs=64, axis="X")
cyl("dc_hole", 2.0, 1.5, -B["outer_d"] / 2 - 0.4, 0.0, 29.8, M["rubber"], "BaseBody", segs=64, axis="X")
# inner port tunnels from PCB connector to wall
box("usbc_tunnel", 11.0, 10.0, 4.6, 54.6, 0.0, 30.8, M["dark"], "BaseBody")
cyl("dc_tunnel", 4.2, 10.0, -54.5, 0.0, 29.8, M["dark"], "BaseBody", segs=48, axis="X")

# standoffs (M3 hex brass) at mounting holes
for (hx, hy) in B["mount_holes"]["xy"]:
    cyl(f"standoff_{hx:.0f}_{hy:.0f}", B["mount_holes"]["standoff_d"] / 2, B["mount_holes"]["standoff_h"],
        hx, hy, B["floor_z1"] + B["mount_holes"]["standoff_h"] / 2, M["brass"], "BaseStand", segs=6)
# PCB mounting screws (from top)
for (hx, hy) in B["mount_holes"]["xy"]:
    cyl(f"screw_{hx:.0f}_{hy:.0f}", 2.75, 1.6, hx, hy, B["pcb_top_z"] + 0.8, M["steel"], "BasePCB", segs=48)
    cyl(f"screw_socket_{hx:.0f}_{hy:.0f}", 1.3, 1.7, hx, hy, B["pcb_top_z"] + 0.85, M["dark"], "BasePCB", segs=24)

# coils
coil_col = "BaseCoils"
for ci, (cx, cy) in enumerate(B["coils"]["xy"]):
    z0 = B["coils"]["z0"]; h = B["coils"]["height"]
    cyl(f"coil{ci}_ferrite", 16.0, 2.0, cx, cy, z0 + 1.0, M["ferrite"], coil_col, segs=72)
    cyl(f"coil{ci}_bobbin", 15.0, h - 2.0, cx, cy, z0 + 2.0 + (h - 2.0) / 2, M["dark"], coil_col, segs=72)
    ring_mesh(f"coil{ci}_rim_t", 14.6, 16.2, z0 + h - 1.1, z0 + h, M["dark"], coil_col, seg=72)
    cyl(f"coil{ci}_flange_b", 16.2, 1.0, cx, cy, z0 + 2.6, M["dark"], coil_col, segs=72)
    cyl(f"coil{ci}_wind", 14.7, h - 3.2, cx, cy, z0 + 2.2 + (h - 3.2) / 2, M["copper"], coil_col, segs=72)
    cyl(f"coil{ci}_core", 4.6, h - 2.4, cx, cy, z0 + 3.0 + (h - 2.4) / 2, M["ferrite"], coil_col, segs=40)
    torus(f"coil{ci}_core_ring", 5.6, 0.5, cx, cy, z0 + h - 0.2, M["steel"], coil_col, mseg=48, nseg=8)
    for wi in range(6):
        zz = z0 + 4.4 + wi * 1.25
        torus(f"coil{ci}_turn{wi}", 14.7, 0.45, cx, cy, zz, M["copper_d"], coil_col, mseg=72, nseg=8)
    # solder tabs
    box(f"coil{ci}_tab", 2.2, 0.6, 4.0, cx, cy, z0 + h + 1.6, M["steel"], coil_col)

# base ring magnet
z0 = B["ring_magnet"]["z0"]; zh = B["ring_magnet"]["h"]
ring_mesh("base_ring_magnet", B["ring_magnet"]["id"] / 2, B["ring_magnet"]["od"] / 2, z0, z0 + zh, M["magnet_base"], "BaseMagnet", seg=160)
ring_mesh("base_ring_magnet_top", B["ring_magnet"]["id"] / 2 + 0.2, B["ring_magnet"]["od"] / 2 - 0.2, z0 + zh - 0.3, z0 + zh + 0.05, M["steel"], "BaseMagnet", seg=160)

# ------------------------------------------------ real PCB 3D import
tmpd = tempfile.mkdtemp(prefix="levorb3d_")
try:
    with zipfile.ZipFile(OBJ_ZIP) as z:
        names = z.namelist()
        objn = [n for n in names if n.lower().endswith(".obj")][0]
        z.extractall(tmpd)
    obj_path = os.path.join(tmpd, objn)
    bpy.ops.wm.obj_import(filepath=obj_path, forward_axis="Y", up_axis="Z")
    imported = [o for o in bpy.context.selected_objects if o.type == "MESH"]
    for ob in imported:
        ob.location.z += B["pcb_top_z"]
        link(ob, "BasePCB")
        # recolour EasyEDA OBJ's generic mtl* palette (OBJ export has no solder-mask colour)
        PALETTE = {
            "mtl30": ((0.020, 0.105, 0.30), 0.0, 0.40),     # board top/bottom (solder mask blue)
            "mtl31": ((0.014, 0.070, 0.215), 0.0, 0.44),    # copper under mask
            "mtl1": ((0.025, 0.026, 0.030), 0.0, 0.5), "mtl8": ((0.035, 0.036, 0.040), 0.0, 0.5),
            "mtl10": ((0.015, 0.015, 0.018), 0.0, 0.42), "mtl14": ((0.05, 0.05, 0.055), 0.0, 0.5),
            "mtl21": ((0.02, 0.02, 0.024), 0.0, 0.5), "mtl26": ((0.028, 0.028, 0.032), 0.0, 0.5),
            "mtl27": ((0.04, 0.04, 0.045), 0.0, 0.45), "mtl28": ((0.07, 0.068, 0.065), 0.2, 0.45),
            "mtl2": ((0.80, 0.82, 0.85), 0.9, 0.26), "mtl3": ((0.72, 0.73, 0.75), 0.6, 0.32),
            "mtl5": ((0.85, 0.86, 0.88), 0.0, 0.42), "mtl7": ((0.76, 0.78, 0.81), 0.85, 0.28),
            "mtl9": ((0.82, 0.83, 0.85), 0.0, 0.45), "mtl11": ((0.74, 0.76, 0.79), 0.9, 0.24),
            "mtl12": ((0.50, 0.52, 0.55), 0.7, 0.35), "mtl13": ((0.80, 0.81, 0.83), 0.8, 0.30),
            "mtl15": ((0.62, 0.63, 0.66), 0.8, 0.28), "mtl16": ((0.62, 0.65, 0.68), 0.85, 0.26),
            "mtl17": ((0.64, 0.67, 0.70), 0.85, 0.26), "mtl19": ((0.86, 0.87, 0.89), 0.0, 0.4),
            "mtl20": ((0.78, 0.79, 0.82), 0.85, 0.28), "mtl25": ((0.62, 0.63, 0.66), 0.6, 0.32),
            "mtl29": ((0.84, 0.85, 0.87), 0.7, 0.3),
            "mtl4": ((0.58, 0.07, 0.05), 0.0, 0.42),
            "mtl6": ((0.86, 0.63, 0.20), 1.0, 0.26), "mtl22": ((0.93, 0.74, 0.20), 1.0, 0.24),
            "mtl23": ((0.52, 0.27, 0.06), 1.0, 0.32), "mtl24": ((0.85, 0.66, 0.18), 1.0, 0.26),
            "mtl18": ((0.07, 0.28, 0.62), 0.0, 0.36),
        }
        for ms in ob.data.materials:
            if not (ms and ms.use_nodes):
                continue
            key = ms.name.split(".")[0]
            if key in PALETTE:
                col, met, rgh = PALETTE[key]
                bs = ms.node_tree.nodes.get("Principled BSDF")
                if bs:
                    bs.inputs["Base Color"].default_value = (col[0], col[1], col[2], 1.0)
                    bs.inputs["Metallic"].default_value = met
                    bs.inputs["Roughness"].default_value = rgh
    print("OBJ_IMPORTED", len(imported), [(o.name, tuple(round(v, 2) for v in o.dimensions)) for o in imported])
finally:
    shutil.rmtree(tmpd, ignore_errors=True)

# wires (visual): J3 -> Y coil, J2 -> X coil, J5 -> LED ring
wire("wire_y_coil_a", [(0, 45.2, 32.5), (3.0, 47.0, 26.0), (3.0, 39.0, 18.5), (0.5, 34.5, 17.2)], 0.55, M["copper_d"], "BasePCB")
wire("wire_y_coil_b", [(4.2, 45.2, 32.5), (7.0, 46.5, 25.0), (6.0, 38.0, 14.0), (15.0, 34.0, 12.0)], 0.55, M["dark"], "BasePCB")
wire("wire_x_coil_a", [(0, -45.2, 32.5), (-3.0, -47.0, 26.0), (-3.0, -39.0, 18.5), (-0.5, -34.5, 17.2)], 0.55, M["copper_d"], "BasePCB")
wire("wire_x_coil_b", [(-4.2, -45.2, 32.5), (-7.0, -46.5, 25.0), (-6.0, -38.0, 14.0), (-15.0, -34.0, 12.0)], 0.55, M["dark"], "BasePCB")
wire("wire_ledring", [(-15.0, 31.5, 32.0), (-24.0, 42.0, 36.5), (-44.0, 48.0, 40.5), (-52.4, 20.0, 41.6), (-52.4, 0.0, 41.6)], 0.6, M["label"], "BasePCB")

# LED ring (on ring PCB at z=41.2..42.4, LEDs z=42.4..43.8)
lr = B["led_ring"]
ring_mesh("ledring_pcb", lr["pcb_r0"], lr["pcb_r1"], 41.2, 42.4, M["pcb_black"], "BaseLED", seg=160)
for i in range(lr["count"]):
    a = 2 * PI * i / lr["count"]
    x = lr["r"] * math.cos(a); y = lr["r"] * math.sin(a)
    box(f"ringled_pkg{i}", 3.4, 3.4, 1.0, x, y, 42.9, M["white_led"], "BaseLED", rot=(0, 0, a))
    cyl(f"ringled_lens{i}", 1.45, 0.9, x, y, 43.55, E_RING, "BaseLED", segs=24)
    box(f"ringled_cap{i}", 1.2, 2.0, 0.5, x * 0.94, y * 0.94, 42.9, M["dark"], "BaseLED", rot=(0, 0, a))

# top cover: rim ring + diffuser ring + smoky acrylic center
tc = B["top_cover"]
ring_mesh("cover_rim", tc["rim_r0"], tc["rim_r1"], tc["z0"], tc["z1"], M["rim"], "BaseCover", seg=160)
ring_mesh("cover_diffuser", tc["diffuser_r0"], tc["diffuser_r1"], tc["z0"], tc["z1"], M["diffuser"], "BaseCover", seg=160)
cyl("cover_glass", tc["glass_r"], tc["t"], 0, 0, (tc["z0"] + tc["z1"]) / 2, M["glass_cover"], "BaseCover", segs=160)
# thin top rim highlight line
ring_mesh("cover_inlay", 55.2, 55.8, tc["z1"] - 0.15, tc["z1"] + 0.05, M["brass"], "BaseCover", seg=160)
# button pinholes on glass top
for (bx, by) in B["buttons_xy"]:
    cyl(f"btn_hole_{bx:.0f}", 1.7, 0.5, bx, by, tc["z1"] + 0.02, M["dark"], "BaseCover", segs=32)
    cyl(f"btn_ring_{bx:.0f}", 2.2, 0.35, bx, by, tc["z1"] + 0.01, M["rim"], "BaseCover", segs=32)

# ================================================================ ORB
ZC = O["center_z"]; R_OUT = O["outer_d"] / 2; R_WALL = O["wall_t"]

# shell: transparent acrylic hollow sphere (solidify inward)
shell = sphere("orb_shell", R_OUT, 0, 0, ZC, M["glass_acr"], "OrbShell", segs=128, rings=80)
mod = shell.modifiers.new("solid", "SOLIDIFY")
mod.thickness = R_WALL
mod.offset = -1.0
mod.use_even_offset = True

# floating magnet + yoke + shaft + pivot cups
fm = O["float_magnet"]
ring_mesh("orb_yoke", fm["yoke_id"] / 2, fm["yoke_od"] / 2, ZC + fm["yoke_z_local"][0], ZC + fm["yoke_z_local"][1], M["steel"], "OrbFloat", seg=128)
ring_mesh("orb_float_magnet", fm["magnet_id"] / 2, fm["magnet_od"] / 2, ZC + fm["magnet_z_local"][0], ZC + fm["magnet_z_local"][1], M["n52"], "OrbFloat", seg=128)
ring_mesh("orb_magnet_band", fm["magnet_id"] / 2 + 0.05, fm["magnet_od"] / 2 - 0.05, ZC + fm["magnet_z_local"][1] - 0.4, ZC + fm["magnet_z_local"][1] + 0.05, M["steel"], "OrbFloat", seg=128)
sh = O["shaft"]
cyl("orb_shaft", sh["d"] / 2, sh["length"], 0, 0, ZC, M["steel"], "OrbFloat", segs=48)
cyl("pivot_bottom_cup", 5.0, 3.0, 0, 0, ZC - R_OUT + 2.0, M["dark"], "OrbFloat", segs=48)
cyl("pivot_top_cup", 5.0, 3.0, 0, 0, ZC + R_OUT - 2.0, M["dark"], "OrbFloat", segs=48)
sphere("pivot_bottom_ball", 2.4, 0, 0, ZC - sh["length"] / 2 + 1.0, M["steel"], "OrbFloat", segs=32, rings=16)
sphere("pivot_top_ball", 2.4, 0, 0, ZC + sh["length"] / 2 - 1.0, M["steel"], "OrbFloat", segs=32, rings=16)

# rotor: hub + PCB + electronics
rpcb_z0 = ZC + R["pcb_z_local"][0]; rpcb_z1 = ZC + R["pcb_z_local"][1]
cyl("rotor_hub", R["hub"]["d"] / 2, 6.0, 0, 0, ZC - 3.0, M["dark"], "Rotor", segs=64)
cyl("rotor_flange", R["hub"]["d"] / 2 + 4.0, 1.2, 0, 0, ZC + 0.6, M["ferrite"], "Rotor", segs=64)
cyl("rotor_pcb", R["pcb_d"] / 2, R["pcb_t"], 0, 0, (rpcb_z0 + rpcb_z1) / 2, M["pcb_rotor"], "Rotor", segs=128)
torus("rotor_pcb_goldring", R["pcb_d"] / 2 - 0.3, 0.25, 0, 0, rpcb_z1 + 0.02, M["gold"], "Rotor", mseg=128, nseg=6)
# LiPo under PCB
box("rotor_lipo", 30.0, 20.0, 6.0, 0.0, 0.0, ZC + 3.0, M["lipop"], "Rotor")
box("rotor_lipo_label", 20.0, 11.0, 0.08, 0.0, 0.0, ZC + 6.03, M["label"], "Rotor")
# ESP32-C3 SuperMini on top
box("rotor_c3_pcb", 22.0, 18.0, 1.4, -3.0, 4.0, rpcb_z1 + 0.75, M["pcb_black"], "Rotor", rot=(0, 0, math.radians(8)))
box("rotor_c3_shield", 12.5, 11.0, 2.6, -4.5, 5.5, rpcb_z1 + 2.8, M["steel"], "Rotor", rot=(0, 0, math.radians(8)))
box("rotor_c3_usb", 8.0, 5.0, 3.0, -3.0, -5.4, rpcb_z1 + 2.6, M["steel"], "Rotor", rot=(0, 0, math.radians(8)))
box("rotor_c3_ant", 5.0, 3.0, 0.5, -9.0, -3.5, rpcb_z1 + 2.2, M["gold"], "Rotor", rot=(0, 0, math.radians(8)))
# TP4056 module + USB-C
box("rotor_tp4056", 21.0, 15.0, 1.5, 12.0, 10.0, rpcb_z1 + 0.8, M["pcb_rotor"], "Rotor", rot=(0, 0, math.radians(-38)))
box("rotor_tp4056_usb", 8.5, 5.5, 3.0, 19.0, 4.2, rpcb_z1 + 2.4, M["steel"], "Rotor", rot=(0, 0, math.radians(-38)))
# MT3608 boost
box("rotor_mt3608", 19.0, 13.0, 1.5, 10.5, -11.0, rpcb_z1 + 0.8, M["pcb_rotor"], "Rotor", rot=(0, 0, math.radians(22)))
cyl("rotor_mt3608_ind", 4.0, 5.0, 8.0, -12.0, rpcb_z1 + 3.8, M["ferrite"], "Rotor", segs=32)
# IR sync LED at PCB edge
cyl("rotor_ir_led", 1.6, 3.0, 22.0, 0.0, rpcb_z1 + 1.6, M["ir_dark"], "Rotor", segs=24)
# radial drive magnets on hub rim
for sgn in (-1, 1):
    cyl(f"rotor_drive_mag_{sgn}", 4.0, 3.0, sgn * (R["hub"]["d"] / 2 + 1.2), 0.0, ZC + 0.6, M["n52"], "Rotor", segs=48, axis="X")

# blades: arcs + LEDs (children of empty? keep absolute coords)
T0 = math.radians(16.0); T1 = math.radians(164.0)
led_positions = []  # (Vector pos, rc)
for side in (1, -1):
    # support arm from hub to outer arc
    box(f"rotor_arm_{side}", 36.0, 4.0, 1.8, side * 28.0, 0.0, ZC, M["pc_clear"], "Rotor")
    for rc in R["arcs_radius"]:
        arc_strip(f"rotor_arc_{side}_{int(rc)}", rc, T0, T1, R["arc_width"], R["arc_thickness"], side, M["pc_clear"], "Rotor", seg=56, zoff=ZC)
        nled = R["leds_per_arc"]
        for i in range(nled):
            t = T0 + (T1 - T0) * (i + 0.5) / nled
            rad = Vector((side * math.sin(t), 0.0, math.cos(t)))
            tan = Vector((side * math.cos(t), 0.0, -math.sin(t)))
            yv = Vector((0.0, 1.0, 0.0))
            pos = Vector((side * rc * math.sin(t), 0.0, rc * math.cos(t) + ZC))
            # package box oriented (radial, Y, tangent)
            ob = box(f"led_{side}_{int(rc)}_{i}", 4.6, 1.25, 4.6, pos.x, pos.y, pos.z, M["white_led"], "Rotor")
            rz = rad.cross(yv).normalized()
            mm = Matrix(((rad.x, yv.x, rz.x), (rad.y, yv.y, rz.y), (rad.z, yv.z, rz.z)))
            ob.rotation_euler = mm.to_euler()
            # emissive lens cylinder along Y
            sphere(f"ledlens_{side}_{int(rc)}_{i}", 1.85, pos.x, pos.y, pos.z, E_LED[rc], "Rotor", segs=16, rings=8)
            # add lens orientation override: cylinder axis Y already aligns with world Y; mm has Y column = yv, so rotation keeps Y->Y
            led_positions.append((pos.copy(), rc, side, t))

# ---------------------------------------------------------------- POV long-exposure trails (96 LEDs x 128 slices)
# 物理对应：每颗 LED 绕立轴旋转时在半径 rc、高度 z=rc*cos(t) 划出一个纬圈；
# 128 切片 = 128 个方位角采样，颜色由“地球贴图”(经度=方位角, 纬度=弧角) 决定。
if A.pov:
    slices = SPEC["pov"]["slices"]

    def wrap180(d):
        return ((d + 180.0) % 360.0) - 180.0

    # 大陆椭圆块 (lon0, lat0, 经度半径, 纬度半径, 权重) —— 近似真实海陆分布，便于一眼读成地球
    BLOBS = [
        (-100, 48, 32, 19, 1.00), (-92, 26, 14, 10, 0.85), (-84, 14, 8, 5, 0.7),
        (-60, -16, 16, 23, 1.00), (-70, -38, 6, 12, 0.85),
        (18, 8, 20, 24, 1.00), (26, -22, 10, 12, 0.9), (44, 8, 9, 8, 0.75),
        (14, 50, 22, 10, 0.90), (-4, 40, 10, 5, 0.7),
        (88, 48, 46, 19, 1.00), (78, 22, 11, 10, 0.90), (105, 12, 8, 8, 0.7),
        (60, 32, 14, 10, 0.8), (134, -25, 14, 8, 0.90),
        (-42, 72, 15, 7, 0.85),
    ]

    def earth_color(lat_d, lon_d, d):
        n1 = noise.noise(d * 4.2)
        n2 = noise.noise(d * 9.5)
        n = 0.62 * n1 + 0.38 * n2
        v = 0.0
        for (lo, la, wl, wt, w) in BLOBS:
            dx = wrap180(lon_d - lo) / wl
            dy = (lat_d - la) / wt
            v = max(v, w * (1.0 - (dx * dx + dy * dy)))
        v += 0.30 * n
        if lat_d < -68.0:
            v = max(v, 0.9 + 0.1 * n)
        if v > 0.26:
            # 陆地：金橙 (外圈最亮)
            k = 0.92 + 0.08 * n
            return (1.00 * k, 0.56 * k, 0.12 * k)
        edge = max(0.0, (v + 0.10) / 0.36)
        # 海洋：深海蓝 → 近岸青蓝
        return (0.008 + 0.020 * edge, 0.10 + 0.22 * edge, 0.56 + 0.36 * edge)

    verts = []; faces = []; vcols = []
    seg = slices
    wline = 0.78
    n_shell = {28.0: 0.80, 36.0: 0.92, 44.0: 1.0}
    for rc in R["arcs_radius"]:
        for i in range(R["leds_per_arc"]):
            t = T0 + (T1 - T0) * (i + 0.5) / R["leds_per_arc"]
            rho = rc * math.sin(t); z = rc * math.cos(t) + ZC
            lat = 90.0 - math.degrees(t)
            br = n_shell[rc]
            for k in range(seg):
                a0 = 2 * PI * k / seg; a1 = 2 * PI * (k + 1) / seg
                am = 0.5 * (a0 + a1)
                lon0 = math.degrees(a0); lon1 = math.degrees(a1); lonm = math.degrees(am)
                d = Vector((rho * math.cos(am), rho * math.sin(am), z - ZC)).normalized()
                c0 = earth_color(lat, lon0, d); c1 = earth_color(lat, lon1, d); cm = earth_color(lat, lonm, d)
                # 端面稍暗以标出切片
                e = 1.0 - 0.10 * abs(math.sin(am * seg * 0.5))
                base = len(verts)
                verts += [(rho * math.cos(a0), rho * math.sin(a0), z - wline / 2),
                          (rho * math.cos(a0), rho * math.sin(a0), z + wline / 2),
                          (rho * math.cos(a1), rho * math.sin(a1), z + wline / 2),
                          (rho * math.cos(a1), rho * math.sin(a1), z - wline / 2)]
                faces.append((base, base + 1, base + 2, base + 3))
                vcols += [tuple(x * br * e for x in c0), tuple(x * br * e for x in cm),
                          tuple(x * br * e for x in c1), tuple(x * br * e for x in cm)]
    # 展开为三角形 + 每 loop 颜色
    tris = []; lcols = []
    for fi, q in enumerate(faces):
        c4 = vcols[fi * 4: fi * 4 + 4]
        tris += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
        lcols += [c4[0], c4[1], c4[2], c4[0], c4[2], c4[3]]
    me = bpy.data.meshes.new("pov_trails")
    me.from_pydata(verts, [], tris)
    me.update()
    ca = me.color_attributes.new(name="Col", type="FLOAT_COLOR", domain="CORNER")

    def srgb2lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    data = []
    for c in lcols:
        data += [srgb2lin(c[0]), srgb2lin(c[1]), srgb2lin(c[2]), 1.0]
    ca.data.foreach_set("color", data)
    ob = bpy.data.objects.new("pov_trails", me)
    cols["POV"].objects.link(ob)
    pm = bpy.data.materials.new("M_pov_emit")
    pm.use_nodes = True
    nt = pm.node_tree
    for nd in list(nt.nodes):
        if nd.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(nd)
    outn = [n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"][0]
    attr = nt.nodes.new("ShaderNodeAttribute"); attr.attribute_name = "Col"
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 2.7
    nt.links.new(attr.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], outn.inputs["Surface"])
    me.materials.append(pm)
    print("POV_TRAILS", len(tris), "tris", len(verts), "verts")

# ================================================================ STUDIO
# floor
bpy.ops.mesh.primitive_plane_add(size=6.0, location=(0, 0, 0))
floor = bpy.context.object; floor.name = "floor"
_ = _finish(floor, M_FL, "Studio")

# world
world = bpy.data.worlds.new("W"); scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.004, 0.006, 0.012, 1.0)
bg.inputs[1].default_value = 0.12


def light(name, loc_mm, energy, size_mm, color=(1, 1, 1), target=(0, 0, 100), glossy=True):
    bpy.ops.object.light_add(type="AREA", location=Vector(loc_mm) * S)
    ob = bpy.context.object; ob.name = name
    d = Vector(target) * S - ob.location
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    ob.data.energy = energy
    ob.data.size = size_mm * S
    ob.data.color = color
    if not glossy:
        try:
            ob.visible_glossy = False
        except Exception:
            pass
    try:
        ob.visible_camera = False
        ob.visible_transmission = False
    except Exception:
        pass
    link(ob, "Studio")
    return ob


def point_light(name, loc_mm, energy, radius_mm, color=(1, 1, 1)):
    bpy.ops.object.light_add(type="POINT", location=Vector(loc_mm) * S)
    ob = bpy.context.object; ob.name = name
    ob.data.energy = energy
    ob.data.shadow_soft_size = radius_mm * S
    ob.data.color = color
    try:
        ob.visible_camera = False
        ob.visible_transmission = False
        ob.visible_glossy = False
    except Exception:
        pass
    link(ob, "Studio")
    return ob


def camera(name, loc_mm, target_mm, lens=62.0, ortho=None):
    bpy.ops.object.camera_add(location=Vector(loc_mm) * S)
    ob = bpy.context.object; ob.name = name
    d = Vector(target_mm) * S - ob.location
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    if ortho:
        ob.data.type = "ORTHO"; ob.data.ortho_scale = ortho * S
    else:
        ob.data.lens = lens
    scene.camera = ob
    return ob


# ---- shot configuration ------------------------------------------------
shot = A.shot
hide = set()            # collection names to hide
explode = {}            # collection -> dz mm
cam_cfg = dict(loc=(330, -560, 300), target=(0, 0, 96), lens=60)
night = False

if shot == "base_assembled":
    hide = {"OrbShell", "OrbFloat", "Rotor", "POV"}
    cam_cfg = dict(loc=(190, -315, 225), target=(0, 0, 24), lens=76)
elif shot == "base_open":
    hide = {"OrbShell", "OrbFloat", "Rotor", "POV", "BaseCover"}
    cam_cfg = dict(loc=(190, -310, 270), target=(0, 0, 24), lens=72)
elif shot == "base_coils":
    hide = {"OrbShell", "OrbFloat", "Rotor", "POV", "BaseCover", "BasePCB", "BaseLED", "BaseStand", "BaseMagnet"}
    cam_cfg = dict(loc=(80, -230, 390), target=(0, 0, 10), lens=80)
elif shot == "base_exploded":
    hide = {"OrbShell", "OrbFloat", "Rotor", "POV"}
    explode = {"BaseStand": 0, "BaseCoils": 10, "BaseMagnet": 34, "BasePCB": 72, "BaseLED": 112, "BaseCover": 150}
    cam_cfg = dict(loc=(370, -620, 430), target=(0, 0, 92), lens=62)
elif shot == "orb_detail":
    hide = {"BaseBody", "BasePCB", "BaseCoils", "BaseMagnet", "BaseStand", "BaseLED", "BaseCover", "OrbShell", "POV"}
    cam_cfg = dict(loc=(150, -260, 205), target=(0, 0, 137), lens=72)
elif shot == "orb_exploded":
    hide = {"BaseBody", "BasePCB", "BaseCoils", "BaseMagnet", "BaseStand", "BaseLED", "BaseCover", "POV"}
    hide = {"BaseBody", "BasePCB", "BaseCoils", "BaseMagnet", "BaseStand", "BaseLED", "BaseCover", "POV"}
    # 三级爆炸：立轴/悬浮磁体 +55、转子 +90、亚克力球壳 +210
    explode = {"OrbFloat": 55, "Rotor": 90, "OrbShell": 210}
    cam_cfg = dict(loc=(300, -520, 340), target=(0, 0, 272), lens=76)
elif shot == "full_hero":
    hide = {"Rotor"}
    cam_cfg = dict(loc=(235, -430, 248), target=(0, 0, 100), lens=68)
elif shot == "full_night":
    hide = {"Rotor"}
    cam_cfg = dict(loc=(215, -415, 235), target=(0, 0, 102), lens=68)
    night = True
elif shot == "full_front":
    # orthographic front-ish (slightly tilted 3/4 for glass readability)
    hide = {"Rotor"}
    cam_cfg = dict(loc=(0, -900, 175), target=(0, 0, 98), lens=0, ortho=232)
else:
    raise SystemExit("unknown shot " + shot)

# apply hide / explode (before global scale!)
for name in hide:
    cols[name].hide_render = True
    cols[name].hide_viewport = True
print("HIDE_DEBUG", [(n, cols[n].hide_render, len(cols[n].objects)) for n in hide])
if "Rotor" in hide:
    print("ROTOR_OBJ", [(o.name, [c.name for c in o.users_collection]) for o in list(cols["Rotor"].objects)[:3]])
for cname, dz in explode.items():
    for ob in cols[cname].objects:
        ob.location.z += dz

if shot == "orb_exploded":
    try:
        sh_ob = bpy.data.objects.get("orb_shell")
        if sh_ob:
            sh_ob.data.materials[0] = mat("M_acrylic_frost", (0.76, 0.86, 0.96), 0.0, 0.30, ior=1.45, trans=0.86)
    except Exception as e:
        print("FROST_ERR", e)

# POV visibility: show only on hero/night/front
if not A.pov or shot in ("base_assembled", "base_open", "base_coils", "base_exploded", "orb_detail", "orb_exploded"):
    cols["POV"].hide_render = True

# scale all renderable mesh/curve objects mm -> m
for c in cols.values():
    if c.name == "Studio":
        continue
    for ob in c.objects:
        if ob.type in ("MESH", "CURVE"):
            ob.location = ob.location * S
            ob.scale = ob.scale * S

# lights
if not night:
    light("key", (-260, -360, 430), 6.5, 320, (1.0, 0.97, 0.93), glossy=False)
    light("fill", (330, -240, 240), 1.8, 300, (0.82, 0.90, 1.0), glossy=False)
    light("rim", (40, 330, 380), 11.0, 280, (0.55, 0.72, 1.0))
    light("top", (0, 0, 520), 3.0, 260, (0.95, 0.97, 1.0), glossy=False)
    if shot == "full_front":
        light("front_fill", (0, -700, 190), 7.0, 520, (0.85, 0.92, 1.0), glossy=False)
else:
    light("rim_cool", (0, 300, 330), 17.0, 260, (0.35, 0.6, 1.0))
    light("low_fill", (-260, -300, 120), 5.0, 200, (0.4, 0.6, 1.0), glossy=False)
    # extra local glow around orb/ring for volumetric feel
    point_light("orb_glow", (0, 0, 137), 4.2, 20, (0.25, 0.75, 1.0))
    point_light("ring_glow", (0, 0, 58), 2.4, 30, (0.2, 0.75, 1.0))

camera("cam", cam_cfg["loc"], cam_cfg["target"], lens=cam_cfg.get("lens", 62), ortho=cam_cfg.get("ortho"))

# render settings
rx, ry = [int(x) for x in A.res.split("x")]
scene.render.resolution_x = rx
scene.render.resolution_y = ry
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.filepath = A.out
# GPU
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = (d.type in ("OPTIX", "CUDA"))
    scene.cycles.device = "GPU"
except Exception as e:
    print("GPU_SETUP_ERR", e)
    scene.cycles.device = "CPU"
scene.cycles.samples = A.samples
scene.cycles.use_denoising = True
try:
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
except Exception:
    pass
scene.cycles.max_bounces = 10
scene.cycles.transmission_bounces = 8
scene.cycles.glossy_bounces = 4
scene.cycles.transparent_max_bounces = 8
scene.render.film_transparent = False
try:
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
except Exception as e:
    print("VIEW_ERR", e)
scene.view_settings.exposure = 0.25 if not night else 0.0

print("RENDER_START", shot, rx, ry, A.samples, "night", night)
bpy.ops.render.render(write_still=True)
print("RENDER_DONE", A.out)
