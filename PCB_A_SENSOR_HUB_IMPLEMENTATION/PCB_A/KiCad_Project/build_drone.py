# AI helper drone v2 - printable, fully separated parts. 1 Blender unit = 1 mm.
# Assembled reference in collection "A_Assembled_Drone"; every separate part laid out in rows in "B_Exploded_Print_Layout".
import bpy, bmesh, math, os, json, traceback, struct
from mathutils import Vector, Matrix, Quaternion

OUT = r"C:\Users\HP\Downloads\A1.1_REPAIRED_r5\A1.1_REPAIRED\PCB_A_SENSOR_HUB_IMPLEMENTATION\PCB_A\KiCad_Project\Drone_Model"
os.makedirs(OUT, exist_ok=True)
STL_DIR = os.path.join(OUT, "STL_print_parts"); os.makedirs(STL_DIR, exist_ok=True)
for _f in os.listdir(STL_DIR):          # every STL is regenerated below, so clear old ones (e.g. the old one-piece arm)
    if _f.lower().endswith(".stl"): os.remove(os.path.join(STL_DIR, _f))
LOG = os.path.join(OUT, "build_log.txt")
open(LOG, "w").write("v2 build started\n")
def log(*a):
    with open(LOG, "a") as f: f.write(" ".join(str(x) for x in a) + "\n")

# ---------------- key dimensions (mm) ----------------
R_OUT = 100.0; WALL = 1.8; R_IN = R_OUT - WALL
BAY_FLOOR = 70.0; BAY_HW = 21.0; BAY_Z0 = -75.0; BAY_Z1 = 54.0   # side pockets ~30 mm deep: folded arms tuck in here
DIAG = [45, 135, 225, 315]
ARM_Z0, ARM_Z1, ARM_HW = 15.0, 27.0, 7.0          # arm: 14 wide x 12 tall, z 15..27
ARM_R0, MOTOR_R = 40.0, 160.0
HX, PZ, KR = 83.0, 20.5, 5.5                       # arm hinge: pivot 83 mm out, 20.5 mm up, knuckle radius 5.5 (M3 bolt)
SLV_L, SLV_TRAVEL = 22.0, 24.0                     # lock sleeve length and how far it slides out to unlock
FLOOR_Z = -151.0
DOWEL_AZ = [75, 195, 285]                          # asymmetric -> halves only fit one way
CAP_IN = 98.8                                      # radius used to seat add-on blocks inside the wall

def az_dir(az):
    a = math.radians(az); return Vector((math.sin(a), -math.cos(a), 0.0))
def normal(az, el):
    a, e = math.radians(az), math.radians(el)
    return Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
def frame_q(az, el=0.0):
    """local z -> outward normal, local y -> up, local x -> tangent"""
    return normal(az, el).to_track_quat('Z', 'Y')
def arm_q(az):
    d = az_dir(az); return Quaternion((0, 0, 1), math.atan2(d.y, d.x))   # local x -> along the arm

# ---------------- scene reset ----------------
scn = bpy.context.scene
for ob in list(bpy.data.objects): bpy.data.objects.remove(ob, do_unlink=True)
for c in list(bpy.data.collections): bpy.data.collections.remove(c)
for me in list(bpy.data.meshes): bpy.data.meshes.remove(me)
for cu in list(bpy.data.curves): bpy.data.curves.remove(cu)
scn.unit_settings.system = 'METRIC'; scn.unit_settings.scale_length = 0.001; scn.unit_settings.length_unit = 'MILLIMETERS'
def coll(name, parent=None):
    c = bpy.data.collections.new(name); (parent or scn.collection).children.link(c); return c
CA = coll("A_Assembled_Drone"); CE = coll("B_Exploded_Print_Layout"); CX = coll("zz_cutters")
SUB = {n: coll(n, CA) for n in ["A1_Shell_Locks", "A2_Frame_Decks_Arms", "A3_Props_Flight", "A3b_Outer_Arms_Flight", "A4_Props_Folded",
                                "A5_Landing_Stands", "A5b_Prop_Guards", "A6_Camera_Pod", "A7_Electronics_Purchased", "A8_Hardware", "A9_Scene"]}

def mat(name, col, rough=0.45, metal=0.0, emit=None, strength=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit is not None:
        b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = strength
    return m
M = {"white": mat("PLA_White", (0.92, 0.93, 0.94), 0.35), "grey": mat("PLA_Grey", (0.45, 0.47, 0.5)),
     "dark": mat("PLA_DarkGrey", (0.08, 0.08, 0.09), 0.4), "black": mat("Black", (0.02, 0.02, 0.025), 0.35),
     "cyan": mat("Cyan_Glow", (0.0, 0.8, 0.9), 0.3, emit=(0.0, 0.85, 1.0), strength=6.0),
     "glass": mat("Dark_Glass", (0.0, 0.0, 0.0), 0.05), "pcb": mat("PCB_Green", (0.02, 0.25, 0.1)),
     "conn": mat("Connector", (0.85, 0.8, 0.65)), "steel": mat("Steel", (0.7, 0.7, 0.72), 0.3, 0.9),
     "magnet": mat("Magnet_Nickel", (0.8, 0.8, 0.82), 0.2, 1.0), "batt": mat("Battery", (0.1, 0.25, 0.6)),
     "copper": mat("Motor_Copper", (0.7, 0.35, 0.1), 0.35, 0.8), "prop": mat("Prop_Grey", (0.85, 0.86, 0.88), 0.4),
     "sensor": mat("ToF_Carrier_Blue", (0.05, 0.1, 0.45)), "floor": mat("Floor", (0.8, 0.81, 0.83), 0.9),
     "orange": mat("PLA_Accent", (0.95, 0.45, 0.05), 0.4), "label": mat("Label", (0.05, 0.05, 0.06), 0.6)}

# ---------------- bmesh helpers ----------------
def merge(dst, src):
    me = bpy.data.meshes.new("tmpm"); src.to_mesh(me); dst.from_mesh(me); bpy.data.meshes.remove(me); src.free()
def rot(bm, q):
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=q.to_matrix(), verts=bm.verts); return bm
def move(bm, v):
    bmesh.ops.translate(bm, vec=Vector(v), verts=bm.verts); return bm
def box(x0, x1, y0, y1, z0, z1, bevel=0.0, bevel_axis=None):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector(((x0 + x1) / 2 + v.co.x * (x1 - x0), (y0 + y1) / 2 + v.co.y * (y1 - y0), (z0 + z1) / 2 + v.co.z * (z1 - z0)))
    if bevel > 0:
        edges = bm.edges[:]
        if bevel_axis is not None:
            k = "xyz".index(bevel_axis)
            edges = [e for e in edges if abs((e.verts[0].co - e.verts[1].co)[k]) > 1e-6]
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=3, affect='EDGES', profile=0.5)
    return bm
def capbox(x0, x1, y0, y1, z0, z1, cap_lo=None, cap_hi=None, cuts=6):
    """Box in a radial frame (z = outward). Low/high z faces can be bent onto spheres of radius cap_lo / cap_hi."""
    bm = box(x0, x1, y0, y1, z0, z1)
    if cap_lo or cap_hi:
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
        for v in bm.verts:
            x, y = v.co.x, v.co.y
            if cap_lo and abs(v.co.z - z0) < 1e-5: v.co.z = math.sqrt(max(cap_lo ** 2 - x * x - y * y, 1.0))
            elif cap_hi and abs(v.co.z - z1) < 1e-5: v.co.z = math.sqrt(max(cap_hi ** 2 - x * x - y * y, 1.0))
    return bm
def cyl(r, h, c=(0, 0, 0), axis='z', seg=40, r2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r, radius2=(r if r2 is None else r2), depth=h)
    if axis == 'x': rot(bm, Quaternion((0, 1, 0), math.radians(90)))
    elif axis == 'y': rot(bm, Quaternion((1, 0, 0), math.radians(-90)))
    return move(bm, c)
def frustum(hx0, hy0, z0, hx1, hy1, z1):
    bm = bmesh.new()
    lo = [bm.verts.new((sx * hx0, sy * hy0, z0)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    hi = [bm.verts.new((sx * hx1, sy * hy1, z1)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    bm.faces.new(lo[::-1]); bm.faces.new(hi)
    for i in range(4): bm.faces.new((lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
def prism_yz(pts, x0, x1):
    """Polygon in (y,z) extruded along x."""
    bm = bmesh.new()
    a = [bm.verts.new((x0, y, z)) for y, z in pts]; b = [bm.verts.new((x1, y, z)) for y, z in pts]
    bm.faces.new(a); bm.faces.new(b[::-1])
    n = len(pts)
    for i in range(n): bm.faces.new((a[i], b[i], b[(i + 1) % n], a[(i + 1) % n]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
def prism_xz(pts, y0, y1):
    """Polygon in (x,z) extruded along y (local up)."""
    bm = bmesh.new()
    a = [bm.verts.new((x, y0, z)) for x, z in pts]; b = [bm.verts.new((x, y1, z)) for x, z in pts]
    bm.faces.new(a); bm.faces.new(b[::-1])
    n = len(pts)
    for i in range(n): bm.faces.new((a[i], b[i], b[(i + 1) % n], a[(i + 1) % n]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
def snap_fingers(az, half_w, y0, y1, nub):
    """Two flexible snap fingers either side of a lever/tab, printed with the hatch.
    half_w = lever half width; nub = (outer r, ramp r, hold r top, hold r bottom) in the radial frame.
    Each finger is 1.6 mm thick, rooted in the shell wall; its nub overlaps the lever edge by 0.4 mm."""
    out = []
    a_r, b_r, c_r, d_r = nub
    for s in (1, -1):
        x0, x1 = half_w + 0.35, half_w + 1.95
        xi = half_w - 0.4
        bm = capbox(min(s * x0, s * x1), max(s * x0, s * x1), y0, y1, 95, a_r, cap_lo=CAP_IN)
        merge(bm, prism_xz([(s * x0, a_r), (s * xi, b_r), (s * xi, c_r), (s * x0, d_r)] if s > 0 else
                            [(s * x0, d_r), (s * xi, c_r), (s * xi, b_r), (s * x0, a_r)], y0, y1))
        out.append(in_frame(bm, az))
    return out
def annulus(r_out, r_in, z0, z1, a0=0.0, a1=360.0):
    bm = bmesh.new(); full = abs(a1 - a0 - 360.0) < 1e-6
    n = max(8, int(abs(a1 - a0) / 2.0)); cols = []
    for i in range(n + (0 if full else 1)):
        d = az_dir(a0 + (a1 - a0) * i / n)
        cols.append([bm.verts.new((d.x * r, d.y * r, z)) for (r, z) in ((r_out, z0), (r_out, z1), (r_in, z1), (r_in, z0))])
    m = len(cols)
    for i in range(m if full else m - 1):
        A, B = cols[i], cols[(i + 1) % m]
        for k in range(4): bm.faces.new((A[k], B[k], B[(k + 1) % 4], A[(k + 1) % 4]))
    if not full: bm.faces.new(cols[0][::-1]); bm.faces.new(cols[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
def sph_annulus(rho0, rho1, f_top, f_bot, n=96, nr=8):
    """Ring around the z axis whose top/bottom surfaces follow f_top(rho)/f_bot(rho) (used to hug the sphere)."""
    bm = bmesh.new(); T = []; B = []
    for i in range(n):
        a = 2 * math.pi * i / n; ca, sa = math.cos(a), math.sin(a)
        rs = [rho0 + (rho1 - rho0) * j / nr for j in range(nr + 1)]
        T.append([bm.verts.new((ca * r, sa * r, f_top(r))) for r in rs])
        B.append([bm.verts.new((ca * r, sa * r, f_bot(r))) for r in rs])
    for i in range(n):
        i2 = (i + 1) % n
        for j in range(nr):
            bm.faces.new((T[i][j], T[i2][j], T[i2][j + 1], T[i][j + 1])); bm.faces.new((B[i][j], B[i][j + 1], B[i2][j + 1], B[i2][j]))
        bm.faces.new((T[i][nr], T[i2][nr], B[i2][nr], B[i][nr])); bm.faces.new((T[i][0], B[i][0], B[i2][0], T[i2][0]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
def line_cyl(p1, p2, r, seg=24):
    p1, p2 = Vector(p1), Vector(p2); d = p2 - p1
    bm = cyl(r, d.length, (0, 0, 0), 'z', seg)
    rot(bm, d.normalized().to_track_quat('Z', 'Y')); return move(bm, (p1 + p2) / 2)
def pocket_displace(bm, floor, half_w, z0, z1, soft=5.0):
    def ss(e0, e1, x):
        t = max(0.0, min(1.0, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t)
    for v in bm.verts:
        p = v.co.copy()
        for az in DIAG:
            a = az_dir(az); t = Vector((-a.y, a.x, 0.0)); x = p.dot(a)
            if x <= floor: continue
            w = (1.0 - ss(half_w - soft, half_w, abs(p.dot(t)))) * (1.0 - ss(z1 - soft, z1, p.z)) * ss(z0, z0 + soft, p.z)
            if w > 0: p = p - a * ((x - floor) * w)
        v.co = p
def hollow_half(r_out, r_in, plane_no, seg, rings, pocket=False, spin=0.0):
    """Hollow half sphere (outer skin + inner skin + flat rim), keeps the side plane_no points to."""
    def half(r, pk):
        b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=seg, v_segments=rings, radius=r)
        if spin: rot(b, Quaternion((0, 0, 1), spin))
        bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], dist=1e-4, plane_co=(0, 0, 0),
                               plane_no=plane_no, clear_inner=True, clear_outer=False)
        if pk is not None: pocket_displace(b, *pk)
        return b
    bo = half(r_out, (BAY_FLOOR, BAY_HW, BAY_Z0, BAY_Z1) if pocket else None)
    bi = half(r_in, (BAY_FLOOR - WALL, BAY_HW + WALL, BAY_Z0 - WALL, BAY_Z1 + WALL) if pocket else None)
    for f in bi.faces: f.normal_flip()
    merge(bo, bi)
    bmesh.ops.bridge_loops(bo, edges=[e for e in bo.edges if e.is_boundary])
    bmesh.ops.recalc_face_normals(bo, faces=bo.faces); return bo

PARTS = []
def new_obj(name, bm, m, col):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    if m: me.materials.append(m)
    col.objects.link(ob); return ob
def volume(ob):
    bm = bmesh.new(); bm.from_mesh(ob.data); v = bm.calc_volume(signed=False); bm.free(); return v
def bbox(ob):
    vs = [ob.matrix_world @ v.co for v in ob.data.vertices]
    if not vs: return Vector((0, 0, 0)), Vector((0, 0, 0))
    return Vector([min(v[i] for v in vs) for i in range(3)]), Vector([max(v[i] for v in vs) for i in range(3)])
def nonmanifold(me):
    bm = bmesh.new(); bm.from_mesh(me); n = sum(1 for e in bm.edges if not e.is_manifold); bm.free(); return n
def boolean(target, tools, op, label, best=False):
    """One boolean with a batch of tool meshes; result checked by volume and bounds, several solvers tried."""
    tb = bmesh.new()
    for b in tools: merge(tb, b)
    if len(tb.verts) == 0: tb.free(); return True
    tool = new_obj("tool_" + label, tb, None, CX)
    v0 = volume(target); lo0, hi0 = bbox(target); ok = False; cand = None
    for solver in ("EXACT", "MANIFOLD", "FLOAT"):
        mod = None
        try:
            mod = target.modifiers.new("b", 'BOOLEAN'); mod.operation = op; mod.object = tool; mod.solver = solver
            if solver == "EXACT":
                mod.use_self = True; mod.use_hole_tolerant = True
        except Exception:
            if mod is not None:
                try: target.modifiers.remove(mod)
                except Exception: pass
            continue
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        new = bpy.data.meshes.new_from_object(target.evaluated_get(dg), depsgraph=dg)
        target.modifiers.remove(mod)
        bmn = bmesh.new(); bmn.from_mesh(new); v1 = bmn.calc_volume(signed=False); bmn.free()
        nv = len(new.vertices); good = False
        if nv:
            xs = [v.co for v in new.vertices]
            lo1 = Vector([min(v[i] for v in xs) for i in range(3)]); hi1 = Vector([max(v[i] for v in xs) for i in range(3)])
            if op == 'UNION':
                good = v1 >= v0 * 0.999 and all(lo1[i] <= lo0[i] + 0.05 and hi1[i] >= hi0[i] - 0.05 for i in range(3))
            else:
                good = v1 <= v0 * 1.001 and v1 > v0 * 0.4 and all(lo1[i] >= lo0[i] - 0.05 and hi1[i] <= hi0[i] + 0.05 for i in range(3))
        if good and best:
            nm = nonmanifold(new); log("    candidate %s non-manifold %d" % (solver, nm))
            if cand is None or nm < cand[1]:
                if cand is not None: bpy.data.meshes.remove(cand[0])
                cand = (new, nm, solver, v1)
            else:
                bpy.data.meshes.remove(new)
            continue
        if good:
            old = target.data; new.materials.clear()
            for m_ in old.materials: new.materials.append(m_)
            target.data = new
            if old.users == 0: bpy.data.meshes.remove(old)
            log("  bool %-10s %-22s %-8s vol %.0f -> %.0f" % (op, label, solver, v0, v1)); ok = True; break
        bpy.data.meshes.remove(new)
        log("  bool %s %s solver %s rejected (vol %.0f -> %.0f, verts %d)" % (op, label, solver, v0, v1, nv))
    if cand is not None:
        new, nm, solver, v1 = cand; old = target.data; new.materials.clear()
        for m_ in old.materials: new.materials.append(m_)
        target.data = new
        if old.users == 0: bpy.data.meshes.remove(old)
        log("  bool %-10s %-22s %-8s vol %.0f -> %.0f (best, non-manifold %d)" % (op, label, solver, v0, v1, nm)); ok = True
    if not ok and op == 'UNION':
        bmj = bmesh.new(); bmj.from_mesh(target.data); bmt = bmesh.new(); bmt.from_mesh(tool.data); merge(bmj, bmt)
        bmj.to_mesh(target.data); bmj.free(); log("  bool UNION %s FALLBACK: joined as overlapping shells" % label)
    if not ok and op == 'DIFFERENCE': log("  bool DIFFERENCE %s FAILED - cut not applied" % label)
    bpy.data.objects.remove(tool, do_unlink=True)
    return ok
def finish_shading(ob, angle=32):
    bm = bmesh.new(); bm.from_mesh(ob.data)
    for f in bm.faces: f.smooth = True
    for e in bm.edges:
        if len(e.link_faces) != 2 or e.calc_face_angle(0) > math.radians(angle): e.smooth = False
    bm.to_mesh(ob.data); bm.free()
def register(ob, pid, name, row, printed, qty="1", note="", stl=True):
    if printed: finish_shading(ob)
    PARTS.append(dict(obj=ob, pid=pid, name=name, row=row, printed=printed, qty=qty, note=note, stl=stl))
def step(name, fn):
    try:
        fn(); log("OK  ", name)
    except Exception:
        log("FAIL", name); log(traceback.format_exc())
def in_frame(bm, az, el=0.0): return rot(bm, frame_q(az, el))

# ======================= 1. HATCHES =======================
SCREEN = dict(az=0, el=25)
TOF = [("ToF1_front_left", -18, -8, "lo"), ("ToF2_front_right", 18, -8, "lo"), ("ToF3_left", -90, 16, "up"),
       ("ToF4_right", 90, 16, "up"), ("ToF5_rear", 180, 16, "up"), ("ToF6_top", 0, 90, "up")]
LOCK_A = [0, 180]; LOCK_B = [90, 270]
def tof_frame_tools(az, el):
    add = [in_frame(capbox(-17.5, 17.5, -11, 11, 91.9, 98.8, cap_hi=98.8), az, el)]
    cut = [in_frame(frustum(7.0, 4.5, 93.0, 15.5, 13.0, 101.5), az, el),          # 14x9 window, 45 deg flare
           in_frame(box(-11.8, 11.8, -6.7, 6.7, 85.0, 93.5), az, el)]             # carrier pocket 23.6 x 13.4 x 1.6
    for sx in (-14.8, 14.8): cut.append(in_frame(cyl(0.9, 11, (sx, 0, 90.5)), az, el))   # M2 self-tap
    return add, cut
def build_upper():
    ob = new_obj("P01_Upper_Hatch", hollow_half(R_OUT, R_IN, (0, 0, 1), 160, 81, pocket=True), M["white"], SUB["A1_Shell_Locks"])
    log("  base upper shell non-manifold edges", nonmanifold(ob.data))
    add, cut = [], []
    for (a0, a1) in [(az + 18, az + 72) for az in DIAG]: add.append(annulus(98.6, 91.2, 0.0, 6.0, a0, a1))   # rim flange
    for az in LOCK_A:
        add.append(in_frame(capbox(-6.5, 6.5, 0, 8, 95, 101.4, cap_lo=CAP_IN, cap_hi=101.4), az))  # low magnet pad the tab folds onto
        add += snap_fingers(az, 6.5, 0.0, 4.0, (105.55, 105.05, 104.85, 104.6))                  # click-shut fingers
    for az in LOCK_B:                                                                                        # catch lip
        add.append(in_frame(capbox(-8, 8, 7.2, 10.5, 95, 102.0, cap_lo=CAP_IN, cap_hi=102.0), az))
        add.append(in_frame(prism_yz([(7.2, 98.6), (7.2, 101.4), (4.4, 98.6)], -8, 8), az))
        add += snap_fingers(az, 7.5, 0.0, 3.8, (105.95, 105.4, 105.2, 104.95))                   # click-shut fingers
    add.append(in_frame(capbox(-31, 31, -26, 26, 88.0, 98.8, cap_hi=98.8), SCREEN["az"], SCREEN["el"]))       # screen seat
    for nm, az, el, cp in TOF:
        if cp == "up":
            a, c = tof_frame_tools(az, el); add += a; cut += c
    boolean(ob, add, 'UNION', "upper_add", best=True)
    for az in DIAG:      # open-bottom arm slots so the hatch lifts straight off the arms
        cut.append(in_frame(box(-7.5, 7.5, -1.0, 21.0, BAY_FLOOR - 6, BAY_FLOOR + 6), az, 0)); cut.append(in_frame(cyl(7.5, 12, (0, 21.0, BAY_FLOOR), 'z'), az, 0))
    for a in DOWEL_AZ:
        p = az_dir(a) * 94.3
        cut.append(cyl(1.9, 6.0, (p.x, p.y, 2.0))); cut.append(cyl(2.4, 0.6, (p.x, p.y, 0.2), r2=1.9))
    for az in LOCK_A:
        cut.append(in_frame(cyl(3.2, 2.5, (0, 3.5, 100.45), 'z'), az))                                     # 6x2 magnet, flush with pad face
    s_az, s_el = SCREEN["az"], SCREEN["el"]
    cut.append(in_frame(frustum(20.0, 15.0, 91.0, 30.5, 25.5, 101.5), s_az, s_el))      # 40x30 window, 45 deg flare
    cut.append(in_frame(box(-25.4, 25.4, -20.4, 20.4, 85.0, 91.5), s_az, s_el))          # screen module pocket 50.8x40.8x3.5
    for sx in (-27.9, 27.9): cut.append(in_frame(cyl(0.9, 8.0, (sx, 0, 89.0)), s_az, s_el))
    for k in range(16):                                                                                  # exhaust vents
        cut.append(in_frame(box(-1.6, 1.6, -6, 6, 88, 106), 11.25 + 22.5 * k, 60))
    boolean(ob, cut, 'DIFFERENCE', "upper_cut", best=True)
    register(ob, "P01", "Upper hatch", 0, True, "1", "Print rim-down (dome up), 4 walls, 15% gyroid")
def build_lower():
    ob = new_obj("P02_Lower_Hatch", hollow_half(R_OUT, R_IN, (0, 0, -1), 160, 81, pocket=True), M["white"], SUB["A1_Shell_Locks"])
    add, cut = [], []
    for (a0, a1) in [(az + 18, az + 72) for az in DIAG]: add.append(annulus(98.6, 91.2, -6.0, 0.0, a0, a1))
    for a in DOWEL_AZ:
        p = az_dir(a) * 94.3
        add.append(cyl(1.75, 4.2, (p.x, p.y, 1.1))); add.append(cyl(1.75, 0.8, (p.x, p.y, 3.6), r2=0.95))
    for az in LOCK_A:
        for s in (1, -1): add.append(in_frame(capbox(min(3.5 * s, 6.5 * s), max(3.5 * s, 6.5 * s), -17, -11, 95, 106.75, cap_lo=CAP_IN), az))
    for az in LOCK_B:
        for s in (1, -1): add.append(in_frame(capbox(min(4.85 * s, 8.35 * s), max(4.85 * s, 8.35 * s), -12, -6, 95, 107.0, cap_lo=CAP_IN), az))
    for az in (0, 90, 180, 270): add.append(in_frame(capbox(-7, 7, -36, -31, 82, 98.9, cap_hi=98.9), az))   # deck ledges
    for nm, az, el, cp in TOF:
        if cp == "lo":
            a, c = tof_frame_tools(az, el); add += a; cut += c
    boolean(ob, add, 'UNION', "lower_add", best=True)
    for az in LOCK_A: cut.append(in_frame(cyl(0.925, 16, (0, -14, 103.25), 'x'), az))
    for az in LOCK_B: cut.append(in_frame(cyl(0.925, 20, (0, -9, 103.8), 'x'), az))
    for az in (0, 90, 180, 270): cut.append(in_frame(cyl(2.1, 6.0, (0, -33.5, 87.0), 'y'), az))           # M3 heat-set inserts
    cut.append(cyl(20.0, 16, (0, 0, -97)))                                                                 # camera + wire hole
    for a in (0, 90, 180, 270): cut.append(cyl(1.45, 20, (27 * math.cos(math.radians(a)), 27 * math.sin(math.radians(a)), -95)))
    for k in range(16):                                                                                  # intake vents
        cut.append(in_frame(box(-1.6, 1.6, -6, 6, 88, 106), 11.25 + 22.5 * k, -52))
    # 1. access ports: USB-C panel extension (front, low), power switch and XT60 charge port (rear)
    cut.append(in_frame(box(-6.5, 6.5, -3.5, 3.5, 88, 106), 0, -28))
    for sx in (-10, 10): cut.append(in_frame(cyl(0.9, 18, (sx, 0, 97)), 0, -28))
    cut.append(in_frame(cyl(6.1, 18, (0, 0, 97)), 200, -10))
    cut.append(in_frame(box(-8.3, 8.3, -4.3, 4.3, 88, 106), 160, -10))
    for sx in (-12.5, 12.5): cut.append(in_frame(cyl(1.6, 18, (sx, 0, 97)), 160, -10))
    boolean(ob, cut, 'DIFFERENCE', "lower_cut", best=True)
    register(ob, "P02", "Lower hatch", 0, True, "1", "Print rim-down (dome up); tree supports only under the 4 deck ledges")
step("upper hatch", build_upper)
step("lower hatch", build_lower)

# ======================= 2. LOCKS =======================
def build_locks():
    for i, az in enumerate(LOCK_A):
        side = "Front" if az == 0 else "Rear"
        ob = new_obj("P03_LockA_Magnet_Tab_" + side, in_frame(capbox(-6.5, 6.5, -10.6, 7.0, 101.75, 104.75, cap_lo=101.75, cap_hi=104.75), az),
                     M["dark"], SUB["A1_Shell_Locks"])
        boolean(ob, [in_frame(box(-3.15, 3.15, -14, -10.4, 102.15, 104.35), az), in_frame(cyl(2.8, 6.3, (0, -14, 103.25), 'x'), az),
                     in_frame(capbox(-6.5, 6.5, 5.0, 7.0, 104.6, 105.8, cap_lo=104.6, cap_hi=105.8), az)], 'UNION', "tabA_add", best=True)
        boolean(ob, [in_frame(cyl(1.05, 10, (0, -14, 103.25), 'x'), az), in_frame(cyl(3.2, 2.5, (0, 3.5, 102.85), 'z'), az)], 'DIFFERENCE', "tabA_cut", best=True)
        register(ob, "P03", "Lock A magnetic tab", 0, True, "2", "Print flat, outer face down; 100% infill", stl=(i == 0))
        mg = new_obj("H01_Magnet_6x2_tab_" + side, in_frame(cyl(3.0, 2.0, (0, 3.5, 102.75), 'z', 24), az), M["magnet"], SUB["A8_Hardware"])
        register(mg, "H01", "Neodymium disc magnet 6x2 mm", 5, False, "4", "Glue with CA; check polarity before gluing", stl=False)
        mg = new_obj("H01_Magnet_6x2_receiver_" + side, in_frame(cyl(3.0, 2.0, (0, 3.5, 100.4), 'z', 24), az), M["magnet"], SUB["A8_Hardware"])
        pn = new_obj("H02_Pin_1.75_x13_" + side, in_frame(cyl(0.875, 13, (0, -14, 103.25), 'x', 16), az), M["orange"], SUB["A8_Hardware"])
        register(pn, "H02", "Hinge pin, 1.75 mm filament x 13 mm", 5, False, "2", "Cut from PLA/PETG filament", stl=False)
    for i, az in enumerate(LOCK_B):
        side = "Right" if az == 90 else "Left"
        ob = new_obj("P04_LockB_Flip_Lever_" + side, in_frame(capbox(-7.5, 7.5, -5.5, 13.4, 102.4, 105.2, cap_lo=102.4, cap_hi=105.2), az),
                     M["dark"], SUB["A1_Shell_Locks"])
        boolean(ob, [in_frame(cyl(3.0, 9.0, (0, -9, 103.8), 'x'), az), in_frame(box(-4.5, 4.5, -9, -5.3, 102.4, 105.2), az),
                     in_frame(capbox(-7.5, 7.5, 10.9, 13.4, 100.35, 102.7, cap_lo=100.35, cap_hi=102.7), az),
                     in_frame(capbox(-7.5, 7.5, 11.4, 13.4, 105.0, 107.2, cap_lo=105.0, cap_hi=107.2), az)], 'UNION', "leverB_add", best=True)
        boolean(ob, [in_frame(cyl(1.05, 12, (0, -9, 103.8), 'x'), az)], 'DIFFERENCE', "leverB_cut", best=True)
        register(ob, "P04", "Lock B flip-clip lever", 0, True, "2", "Print on its side (hinge axis vertical); PETG preferred", stl=(i == 0))
        pn = new_obj("H03_Pin_1.75_x17_" + side, in_frame(cyl(0.875, 17.4, (0, -9, 103.8), 'x', 16), az), M["orange"], SUB["A8_Hardware"])
        register(pn, "H03", "Hinge pin, 1.75 mm filament x 17.4 mm", 5, False, "2", "", stl=False)
step("locks", build_locks)

# ======================= 3. SCREEN + ToF HOLDERS =======================
def build_holders():
    s_az, s_el = SCREEN["az"], SCREEN["el"]
    r = new_obj("P10_Screen_Retainer", in_frame(box(-31, 31, -26, 26, 86.0, 88.0, bevel=0.6), s_az, s_el), M["grey"], SUB["A1_Shell_Locks"])
    boolean(r, [in_frame(cyl(1.2, 4, (sx, 0, 87)), s_az, s_el) for sx in (-27.9, 27.9)] + [in_frame(box(-10, 10, -24, -20, 84, 90), s_az, s_el)], 'DIFFERENCE', "scr_ret")
    register(r, "P10", "Screen retainer plate", 1, True, "1", "2x M2x6 self-tapping screws")
    disp = new_obj("E01_Display_2in_50x40", in_frame(box(-25, 25, -20, 20, 88.0, 91.5), s_az, s_el), M["black"], SUB["A7_Electronics_Purchased"])
    register(disp, "E01", "Display module ~2in (50x40x3.5 placeholder)", 4, False, "1", "Measure your module; pocket is 50.8x40.8x3.5, window 40x30", stl=False)
    for k, sx in enumerate((-9.0, 9.0)):
        new_obj("E01_Eye_%d" % k, in_frame(box(sx - 4.0, sx + 4.0, -6.0, 8.0, 91.5, 91.8, bevel=1.5), s_az, s_el), M["cyan"], SUB["A7_Electronics_Purchased"])
    for nm, az, el, cp in TOF:
        rr = new_obj("P11_ToF_Retainer_" + nm, in_frame(box(-17.5, 17.5, -6.0, 6.0, 90.3, 91.9, bevel=0.5), az, el), M["grey"], SUB["A1_Shell_Locks"])
        boolean(rr, [in_frame(cyl(1.2, 4, (sx, 0, 91)), az, el) for sx in (-14.8, 14.8)] + [in_frame(box(-5, 5, -2, 2, 89, 93), az, el)], 'DIFFERENCE', "tof_ret")
        register(rr, "P11", "ToF sensor retainer", 1, True, "6", "2x M2x6 self-tapping screws each", stl=(nm == TOF[0][0]))
        c = new_obj("E02_VL53L8CX_carrier_" + nm, in_frame(box(-11.45, 11.45, -6.35, 6.35, 91.9, 93.5), az, el), M["sensor"], SUB["A7_Electronics_Purchased"])
        if nm == TOF[0][0]:
            register(c, "E02", "Pololu 3419 VL53L8CX carrier", 4, False, "6", "Check sensor position on carrier vs window", stl=False)
        new_obj("E02_sensor_chip_" + nm, in_frame(box(-3.2, 3.2, -1.5, 1.5, 93.5, 95.2), az, el), M["black"], SUB["A7_Electronics_Purchased"])
step("holders", build_holders)

# ======================= 4. DECKS, ELECTRONICS =======================
def pol(rho, az): d = az_dir(az); return (d.x * rho, d.y * rho)
def build_decks():
    d1 = new_obj("P05_Deck1_Flight", cyl(78, 3.0, (0, 0, 13.5), seg=128), M["grey"], SUB["A2_Frame_Decks_Arms"])
    cut = []
    for sx in (-15.25, 15.25):
        for sy in (-15.25, 15.25): cut.append(cyl(1.7, 6, (sx, sy, 13.5), seg=20))
    for az in (0, 90, 180, 270):
        for rho in (59.4, 70.0):
            x, y = pol(rho, az); cut.append(cyl(1.7, 6, (x, y, 13.5), seg=20))
        x, y = pol(40, az); cut.append(cyl(5.0, 6, (x, y, 13.5), seg=24))
    for az in DIAG:
        for rho in (48, 60):
            x, y = pol(rho, az); cut.append(cyl(1.7, 6, (x, y, 13.5), seg=20))
        cut.append(in_frame(box(-24.5, 24.5, 0, 25, 66, 100), az))          # notch: clears the deeper arm pocket
    for k in range(8):
        x, y = pol(38, 22.5 + 45 * k); cut.append(cyl(8.0, 6, (x, y, 13.5), seg=32))
    for a in [90 * k + s for k in range(4) for s in (-15, 15)]:                 # zip-tie anchors for sensor/screen cables
        for rho in (69.5, 74.5):
            q = Quaternion((0, 0, 1), math.atan2(az_dir(a).y, az_dir(a).x))
            cut.append(move(rot(box(-1.0, 1.0, -2.0, 2.0, 10, 17), q), (pol(rho, a)[0], pol(rho, a)[1], 0)))
    boolean(d1, cut, 'DIFFERENCE', "deck1")
    register(d1, "P05", "Deck 1 flight deck (arms, FC stack, hub board)", 1, True, "1", "Print flat, 4 perimeters, 30% infill")
    d2 = new_obj("P06_Deck2_Power", cyl(90, 3.0, (0, 0, -29.5), seg=128), M["grey"], SUB["A2_Frame_Decks_Arms"])
    cut = [in_frame(box(-24.5, 24.5, -40, -20, 66, 100), az) for az in DIAG]     # notches clear the arm pockets
    for az in (0, 90, 180, 270):
        for rho in (85.0, 70.0):
            x, y = pol(rho, az); cut.append(cyl(1.7, 6, (x, y, -29.5), seg=20))
    for sx in (-18, 18):
        for sy in (-20.5, 20.5): cut.append(box(sx - 11, sx + 11, sy - 1.5, sy + 1.5, -33, -26))
    for sx in (-29, 29):
        for sy in (-42 - 11.5, -42 + 11.5): cut.append(cyl(1.35, 6, (sx, sy, -29.5), seg=20))
    cut.append(cyl(6, 6, (-46, -12, -29.5), seg=28)); cut.append(cyl(9, 6, (52, -30, -29.5), seg=28)); cut.append(cyl(6, 6, (25, -70, -29.5), seg=28))
    for sx in (-55, 55): cut.append(cyl(8, 6, (sx, 35, -29.5), seg=28))
    for a in [90 * k + s for k in range(4) for s in (-15, 15)]:
        for rho in (77.5, 82.5):
            q = Quaternion((0, 0, 1), math.atan2(az_dir(a).y, az_dir(a).x))
            cut.append(move(rot(box(-1.0, 1.0, -2.0, 2.0, -33, -26), q), (pol(rho, a)[0], pol(rho, a)[1], 0)))
    boolean(d2, cut, 'DIFFERENCE', "deck2")
    register(d2, "P06", "Deck 2 power deck (battery, compute)", 1, True, "1", "Print flat, 4 perimeters, 30% infill")
    for az in (0, 90, 180, 270):
        x, y = pol(70, az); s = new_obj("H04_Standoff_M3x40", cyl(2.75, 40, (x, y, -8), seg=6), M["steel"], SUB["A8_Hardware"])
        if az == 0: register(s, "H04", "Standoff M3 x 40 F-F (deck 2 to deck 1)", 5, False, "4", "", stl=False)
        x, y = pol(59.4, az); s = new_obj("H05_Standoff_M3x25", cyl(2.75, 25, (x, y, 27.5), seg=6), M["steel"], SUB["A8_Hardware"])
        if az == 0: register(s, "H05", "Standoff M3 x 25 M-F (deck 1 to hub board)", 5, False, "4", "", stl=False)
    for sx in (-15.25, 15.25):
        for sy in (-15.25, 15.25): new_obj("H06_FC_Standoff_M3", cyl(2.5, 18, (sx, sy, 24), seg=6), M["steel"], SUB["A8_Hardware"])
    for zz in (21, 30): new_obj("E03_FC_ESC_board", box(-18, 18, -18, 18, zz - 0.8, zz + 0.8), M["pcb"], SUB["A7_Electronics_Purchased"])
    pcb = box(-50, 50, -50, 50, 40.0, 41.6); rot(pcb, Quaternion((0, 0, 1), math.radians(45)))
    hub = new_obj("E04_PCB_A_Sensor_Hub_100x100", pcb, M["pcb"], SUB["A7_Electronics_Purchased"])
    register(hub, "E04", "PCB-A sensor hub (your board)", 4, False, "1", "Mounted at 45 deg; verify hole positions vs model", stl=False)
    PTS = {"J1": (15, 9), "J3": (45, 9), "J5": (75, 9), "J2": (23.5, 9), "J4": (53.5, 9), "J6": (83.5, 9),
           "J7": (15, 91), "J9": (45, 91), "J11": (75, 91), "J8": (23.5, 91), "J10": (53.5, 91), "J12": (83.5, 91), "J13": (50, 80), "J14": (87, 50)}
    for ref, (px, py) in PTS.items():
        w = 14.5 if ref in ("J1", "J3", "J5", "J7", "J9", "J11") else (8 if ref == "J14" else 9.5)
        c = box(px - 50 - w / 2, px - 50 + w / 2, py - 50 - 2.9, py - 50 + 2.9, 41.6, 46.0); rot(c, Quaternion((0, 0, 1), math.radians(45)))
        new_obj("E04_" + ref, c, M["conn"], SUB["A7_Electronics_Purchased"])
    b = new_obj("E05_Battery_3S_1300_72x35x28", box(-36, 36, -17.5, 17.5, -28, 0, bevel=1.5), M["batt"], SUB["A7_Electronics_Purchased"])
    register(b, "E05", "LiPo 3S ~1300 mAh (72x35x28)", 4, False, "1", "2x 20 mm velcro straps through deck slots", stl=False)
    p = new_obj("E06_Compute_PiZero2W_65x30", box(-32.5, 32.5, -57, -27, -23, -21.4), M["pcb"], SUB["A7_Electronics_Purchased"])
    register(p, "E06", "Compute board (Pi Zero 2 W size placeholder)", 4, False, "1", "M2.5 x 5 standoffs", stl=False)
step("decks", build_decks)

# ======================= 5. ARMS, MOTORS, FOLDING PROPS =======================
def blade_mesh(length=53.5, chord_max=15.0, thick=1.3):
    bm = bmesh.new(); N = 12; rings = []
    for i in range(N + 1):
        s = i / N; x = 3.0 + (length - 3.0) * s
        chord = chord_max * (math.sin(math.pi * min(1.0, 0.25 + 0.75 * s)) * 0.8 + 0.2 * (1 - s)) + 1.2
        sweep = 6.0 * s * s; le, te = -chord * 0.35 + sweep, chord * 0.65 + sweep; tw = math.radians(16.0 * (1.0 - 0.65 * s))
        pts = []
        for (yy, zz) in ((le, thick / 2), (te, thick / 2), (te, -thick / 2), (le, -thick / 2)):
            pts.append(bm.verts.new((x, yy * math.cos(tw) - zz * math.sin(tw), yy * math.sin(tw) + zz * math.cos(tw))))
        rings.append(pts)
    for i in range(N):
        a, b = rings[i], rings[i + 1]
        for k in range(4): bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    merge(bm, cyl(3.5, 3.0, (0, 0, 0), seg=20)); return bm
def build_arms():
    """Two-piece folding arms. Inner arm (fixed to deck 1) ends in a fork; the outer arm (motor end) has a tongue that
    sits in the fork on an M3 bolt. The arm can only fold DOWN: above the pivot the tongue's stop block butts against the
    end of the fork slot, so prop thrust (and landing loads) push the arm into that stop. A sliding sleeve covers the
    joint in flight and clicks into a dimple; slide it 24 mm out toward the motor to unlock, then swing the arm down."""
    A2 = SUB["A2_Frame_Decks_Arms"]; OF = SUB["A3b_Outer_Arms_Flight"]
    for i, az in enumerate(DIAG):
        q = arm_q(az); n = i + 1
        # ---- inner arm with hinge fork ----
        ia = new_obj("P07A_Arm_Inner_%d" % n, rot(box(ARM_R0, HX - KR - 0.3, -ARM_HW, ARM_HW, ARM_Z0, ARM_Z1, bevel=1.0, bevel_axis='x'), q), M["black"], A2)
        add = []
        for s in (1, -1):
            y0, y1 = sorted((s * 3.6, s * 7.0))
            add.append(rot(box(HX - KR - 0.5, HX, y0, y1, ARM_Z0 + 0.02, ARM_Z1 - 0.02), q))      # cheek below/inside pivot
            add.append(rot(box(HX, HX + KR, y0, y1, PZ, ARM_Z1 - 0.02), q))                        # cheek above pivot
            add.append(rot(cyl(KR, 3.4, (HX, s * 5.3, PZ), 'y', 40), q))                           # round cheek end
        boolean(ia, add, 'UNION', "arm_in_add_%d" % n, best=True)
        cut = [rot(cyl(1.7, 20, (x, 0, 21)), q) for x in (48, 60)]                                  # M3 bolts to deck 1
        cut.append(rot(cyl(1.6, 20, (HX, 0, PZ), 'y', 24), q))                                      # M3 pivot, 3.2 mm
        boolean(ia, cut, 'DIFFERENCE', "arm_in_cut_%d" % n, best=True)
        register(ia, "P07A", "Arm inner (fixed, hinge fork)", 2, True, "4",
                 "Print on its side (fork cheeks vertical), PETG/PLA+, 6 perimeters, 40% infill", stl=(i == 0))
        # ---- outer arm with tongue, stop block and motor pad ----
        oa = new_obj("P07B_Arm_Outer_%d" % n, rot(box(HX + KR + 0.3, MOTOR_R, -ARM_HW, ARM_HW, ARM_Z0, ARM_Z1, bevel=1.0, bevel_axis='x'), q), M["black"], OF)
        add = [rot(cyl(7.0, 8.0, (MOTOR_R, 0, 19.0), r2=15.0, seg=48), q), rot(cyl(15.0, 4.0, (MOTOR_R, 0, 25.0), seg=48), q),
               rot(box(HX, HX + KR + 0.5, -3.4, 3.4, ARM_Z0 + 0.02, ARM_Z1 - 0.02), q),                # tongue
               rot(box(HX - KR - 0.1, HX, -3.4, 3.4, PZ, ARM_Z1 - 0.02), q),                          # stop block (0.2 mm to fork end)
               rot(cyl(KR, 6.8, (HX, 0, PZ), 'y', 40), q)]                                            # knuckle
        boolean(oa, add, 'UNION', "arm_out_add_%d" % n, best=True)
        cut = [rot(cyl(1.6, 20, (MOTOR_R + sx, sy, 21), seg=20), q) for sx in (-8, 8) for sy in (-8, 8)]
        cut += [rot(cyl(4.25, 20, (MOTOR_R, 0, 21)), q), rot(box(HX + 9, 150, -4, 4, 14, 18), q), rot(cyl(2.5, 20, (146, 0, 21)), q),
                rot(cyl(1.65, 12, (HX, 0, PZ), 'y', 24), q)]                                          # 3.3 mm: turns freely on the bolt
        for xd in (HX + 8, HX + 8 + SLV_TRAVEL):                                                      # detent dimples: locked / parked
            cut.append(rot(cyl(0.9, 1.0, (xd, 0, ARM_Z1 - 0.4), r2=1.8, seg=20), q))
        boolean(oa, cut, 'DIFFERENCE', "arm_out_cut_%d" % n, best=True)
        register(oa, "P07B", "Arm outer (folding, motor mount)", 2, True, "4",
                 "Print bottom-down, PETG/PLA+, 6 perimeters, 40% infill", stl=(i == 0))
        # ---- lock sleeve ----
        x0, x1 = HX - SLV_L / 2, HX + SLV_L / 2
        sl = new_obj("P18_Arm_Lock_Sleeve_%d" % n, rot(box(x0, x1, -8.9, 8.9, 10.6, 28.9, bevel=0.8, bevel_axis='x'), q), M["orange"], OF)
        boolean(sl, [rot(box(x0 - 1, x1 + 1, -7.3, 7.3, 14.7, 27.3), q)], 'DIFFERENCE', "sleeve_bore_%d" % n, best=True)  # bore, 0.3 mm clearance
        cut = [rot(box(x0 - 1, x1 + 1, -3.6, 3.6, 12.2, 14.8), q)]                                    # motor-wire channel
        for s in (1, -1):
            y0, y1 = sorted((s * 7.0, s * 10.0))
            cut.append(rot(box(x0 - 1, HX, y0, y1, PZ - 3.2, PZ + 3.2), q))                           # slot for bolt head / nut
            cut.append(rot(cyl(3.2, 4.0, (HX, s * 8.5, PZ), 'y', 32), q))
            y0, y1 = sorted((s * 3.0, s * 3.8))
            cut.append(rot(box(HX + 1, HX + 9.8, y0, y1, 26.5, 30), q))                               # U-slot -> flexible snap tab
        cut.append(rot(box(HX + 9.0, HX + 9.8, -3.8, 3.8, 26.5, 30), q))
        boolean(sl, cut, 'DIFFERENCE', "sleeve_cut_%d" % n, best=True)
        boolean(sl, [rot(cyl(0.7, 0.75, (HX + 8, 0, 26.975), r2=1.5, seg=20), q)], 'UNION', "sleeve_bump_%d" % n, best=True)
        register(sl, "P18", "Arm lock sleeve (snap detent)", 2, True, "4",
                 "Print standing on its end (bore vertical), PETG, 100% infill. Slide onto the outer arm BEFORE bolting the hinge", stl=(i == 0))
        # ---- hinge bolt + lock nut ----
        b = cyl(1.5, 18, (HX, 2.0, PZ), 'y', 16); merge(b, cyl(2.75, 1.65, (HX, -7.0 - 0.825, PZ), 'y', 24))
        merge(b, cyl(3.15, 2.4, (HX, 7.0 + 1.2, PZ), 'y', 6))
        hb = new_obj("H07_M3x18_Hinge_Bolt_Nut_%d" % n, rot(b, q), M["steel"], SUB["A8_Hardware"])
        if i == 0:
            register(hb, "H07", "M3 x 18 bolt + M3 nylon lock nut (arm hinge)", 5, False, "4",
                     "Tighten until the arm swings with light friction and has no side play", stl=False)
        # ---- motor, prop hub, blades (ride on the outer arm) ----
        m = rot(cyl(14, 19, (MOTOR_R, 0, 36.5), seg=40), q); merge(m, rot(cyl(2.5, 8, (MOTOR_R, 0, 50), seg=16), q))
        mo = new_obj("E07_Motor_2207_%d" % n, m, M["copper"], OF)
        if i == 0: register(mo, "E07", "Brushless motor 2207 class, ~1700-1900 KV for quiet 4S (16x16 M3 mount)", 4, False, "4", "", stl=False)
        hub = new_obj("P12_Prop_Hub_%d" % n, rot(cyl(9, 5, (MOTOR_R, 0, 48.5), seg=40), q), M["dark"], OF)
        boolean(hub, [rot(box(MOTOR_R - 14, MOTOR_R + 14, -5, 5, 46, 51, bevel=1.0), q)], 'UNION', "hub")
        boolean(hub, [rot(cyl(2.6, 8, (MOTOR_R, 0, 48.5)), q), rot(cyl(1.1, 8, (MOTOR_R + 10, 3, 48.5)), q), rot(cyl(1.1, 8, (MOTOR_R - 10, -3, 48.5)), q)], 'DIFFERENCE', "hub_holes")
        register(hub, "P12", "Folding prop hub (blades hinge on M2 bolts)", 3, True, "4", "Prefer a bought 5in folding prop set; if printed use PETG/nylon", stl=(i == 0))
        for folded in (False, True):
            for k in range(2):
                bm = blade_mesh()
                piv = Vector((MOTOR_R + (10 if k == 0 else -10), 3 if k == 0 else -3, 52.5))
                ang = (0 if k == 0 else 180) if not folded else (186 if k == 0 else 174)
                rot(bm, Quaternion((0, 0, 1), math.radians(ang))); move(bm, piv); rot(bm, q)
                bl = new_obj("E08_Blade_%d%s%s" % (n, "ab"[k], "_folded" if folded else ""), bm, M["prop"], SUB["A4_Props_Folded" if folded else "A3_Props_Flight"])
                if not folded and k == 0 and i == 0:
                    register(bl, "E08", "Folding prop blade, 5in low-pitch (2 per motor)", 3, False, "8", "Buy; do not print blades", stl=False)
step("arms_props", build_arms)

def fold_matrix(az, deg=90.0):
    q = arm_q(az); p = q @ Vector((HX, 0, PZ)); ax = q @ Vector((0, 1, 0))
    return Matrix.Translation(p) @ Matrix.Rotation(math.radians(deg), 4, ax) @ Matrix.Translation(-p)
def build_folded():
    """Stowed state (collection A4_Props_Folded): sleeve slid out, outer arm + motor + blades swung 90 deg down into the pocket."""
    F = SUB["A4_Props_Folded"]
    for i, az in enumerate(DIAG):
        n = i + 1; R = fold_matrix(az); park = Matrix.Translation(arm_q(az) @ Vector((SLV_TRAVEL, 0, 0)))
        for nm, pre in (("P07B_Arm_Outer_%d" % n, None), ("E07_Motor_2207_%d" % n, None), ("P12_Prop_Hub_%d" % n, None), ("P18_Arm_Lock_Sleeve_%d" % n, park)):
            src = bpy.data.objects[nm]; me = src.data.copy(); me.transform(R @ pre if pre is not None else R)
            o = bpy.data.objects.new(nm + "_folded", me); F.objects.link(o)
        for k in "ab": bpy.data.objects["E08_Blade_%d%s_folded" % (n, k)].data.transform(R)
step("folded_state", build_folded)


# ======================= 6. LANDING STANDS (detachable snap clips) =======================
def build_stands():
    for s, pair, side in ((1, (45, 135), "Right"), (-1, (315, 225), "Left")):
        solid = []
        for az in pair:
            q = arm_q(az); d = az_dir(az)
            solid.append(rot(box(112, 124, -10.2, 10.2, 11, 29.4, bevel=1.0), q))
            solid.append(line_cyl(d * 118 + Vector((0, 0, 14)), Vector((s * 100, (96 if d.y > 0 else -96), -146)), 3.8))
        ob = new_obj("P08_Landing_Stand_" + side, cyl(4.5, 228, (s * 100, 0, -146), 'y', 28), M["black"], SUB["A5_Landing_Stands"])
        boolean(ob, solid, 'UNION', "stand_" + side)
        cut = []
        for az in pair:
            q = arm_q(az)
            cut.append(rot(box(100, 136, -7.2, 7.2, 14.8, 27.2), q))      # arm channel, 0.2 mm clearance
            cut.append(rot(box(100, 136, -6.2, 6.2, 26.0, 32.0), q))      # snap opening, 1 mm lips
        boolean(ob, cut, 'DIFFERENCE', "stand_clip_" + side)
        register(ob, "P08", "Landing stand " + side.lower() + " (snap-on, detachable)", 2, True, "1",
                 "Print on its side with tree supports; PETG for snap flex")
step("stands", build_stands)

def build_guards():
    """Snap-on prop guard per motor: 2.2 x 8 mm ring 4.5 mm outside the prop tips, two struts down to an arm clip."""
    for i, az in enumerate(DIAG):
        q = arm_q(az)
        ring = move(annulus(70.2, 68.0, 47.0, 55.0), (MOTOR_R, 0, 0))
        ob = new_obj("P09_Prop_Guard_%d" % (i + 1), rot(ring, q), M["black"], SUB["A5b_Prop_Guards"])
        add = [rot(box(128, 140, -10.2, 10.2, 11, 29.4, bevel=1.0), q)]
        for s in (1, -1):
            t = math.radians(50); end = Vector((MOTOR_R - 69.1 * math.cos(t), s * 69.1 * math.sin(t), 48.0))
            add.append(rot(line_cyl(Vector((134, s * 8.5, 27.5)), end, 2.2), q))
        boolean(ob, add, 'UNION', "guard_%d" % (i + 1))
        boolean(ob, [rot(box(120, 150, -7.2, 7.2, 14.8, 27.2), q), rot(box(120, 150, -6.2, 6.2, 26.0, 32.0), q)], 'DIFFERENCE', "guard_clip_%d" % (i + 1))
        register(ob, "P09", "Prop guard (snap-on)", 2, True, "4", "PETG. Print ring-down with tree supports under the struts. Unclip before opening the upper hatch", stl=(i == 0))
step("guards", build_guards)

# ======================= 7. CAMERA POD (360 yaw) =======================
def build_camera():
    top = lambda r: -math.sqrt(100.25 ** 2 - r * r)
    f = new_obj("P13_Camera_Outer_Flange", sph_annulus(20.4, 34.0, lambda r: top(r) - 4.0, top), M["dark"], SUB["A6_Camera_Pod"])
    boolean(f, [cyl(1.45, 20, (27 * math.cos(math.radians(a)), 27 * math.sin(math.radians(a)), -100)) for a in (0, 90, 180, 270)], 'DIFFERENCE', "cam_flange")
    register(f, "P13", "Camera outer flange", 3, True, "1", "Print curved face up")
    inner = lambda r: -math.sqrt((R_IN - 0.05) ** 2 - r * r)
    ir = new_obj("P14_Camera_Inner_Ring", sph_annulus(20.4, 34.0, lambda r: inner(r), lambda r: inner(r) + 4.0), M["grey"], SUB["A6_Camera_Pod"])
    boolean(ir, [cyl(1.45, 20, (27 * math.cos(math.radians(a)), 27 * math.sin(math.radians(a)), -92)) for a in (0, 90, 180, 270)], 'DIFFERENCE', "cam_ring")
    register(ir, "P14", "Camera inner clamp ring", 3, True, "1", "4x M2.5 x 12 + nuts clamp flange, shell and ring")
    br = new_obj("P15_Yaw_Servo_Bracket", box(-31, 31, -8, 8, -88.2, -85.7, bevel=0.6), M["grey"], SUB["A6_Camera_Pod"])
    boolean(br, [box(-11.7, 11.7, -6.3, 6.3, -90, -84), cyl(1.0, 5, (-13.75, 0, -87)), cyl(1.0, 5, (13.75, 0, -87)),
                 cyl(1.45, 5, (-27, 0, -87)), cyl(1.45, 5, (27, 0, -87))], 'DIFFERENCE', "servo_br")
    register(br, "P15", "Yaw servo bracket", 3, True, "1", "Bolts through the ring holes at 0/180 deg")
    sv = new_obj("E09_Yaw_Servo_360_micro", box(-11.25, 11.25, -6, 6, -104, -82), M["black"], SUB["A7_Electronics_Purchased"])
    register(sv, "E09", "360 deg micro servo (SG90 size) or small gimbal motor", 4, False, "1", "True endless 360 needs a slip ring; otherwise limit to +/-180", stl=False)
    y = new_obj("P16_Camera_Yoke", box(-21.5, 21.5, -4, 4, -108, -105, bevel=0.6), M["dark"], SUB["A6_Camera_Pod"])
    boolean(y, [box(sx - 1.5, sx + 1.5, -4, 4, -130, -106, bevel=0.5) for sx in (-19.5, 19.5)] + [cyl(10, 3, (0, 0, -106.5))], 'UNION', "yoke")
    boolean(y, [cyl(1.1, 50, (0, 0, -124), 'x'), cyl(3.5, 6, (0, 0, -106.5))], 'DIFFERENCE', "yoke_holes")
    register(y, "P16", "Camera yoke", 3, True, "1", "Print bridge-down")
    for nm, sign in (("Front", -1), ("Rear", 1)):
        bm = hollow_half(16.0, 14.4, (0, sign, 0), 64, 33, spin=math.pi / 64)
        move(bm, (0, 0, -124))
        ball = new_obj("P17_Camera_Ball_" + nm, bm, M["white"], SUB["A6_Camera_Pod"])
        cut = [cyl(1.1, 40, (0, 0, -124), 'x'), (cyl(4.5, 6, (0, -15, -124), 'y') if sign < 0 else cyl(3.0, 6, (0, 15, -124), 'y'))]
        boolean(ball, cut, 'DIFFERENCE', "ball_" + nm)
        register(ball, "P17", "Camera ball half " + nm.lower(), 3, True, "1", "Print rim-down; glue halves after fitting camera")
    cm = new_obj("E10_Camera_module_8x8", box(-4.3, 4.3, -12, -6, -128.3, -119.7), M["black"], SUB["A7_Electronics_Purchased"])
    register(cm, "E10", "Small camera module (8.5 mm spy-cam size)", 4, False, "1", "", stl=False)
step("camera", build_camera)

# ======================= 8. scene =======================
def setup_scene():
    fl = new_obj("Floor", box(-3000, 3000, -3000, 3000, FLOOR_Z - 2, FLOOR_Z), M["floor"], SUB["A9_Scene"]); fl.hide_select = True
    for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT", "CYCLES"):
        try:
            scn.render.engine = e; break
        except Exception: pass
    scn.render.resolution_x, scn.render.resolution_y = 1600, 1000
    w = scn.world or bpy.data.worlds.new("W"); scn.world = w; w.use_nodes = True
    bg = w.node_tree.nodes.get("Background"); bg.inputs[0].default_value = (0.16, 0.18, 0.22, 1); bg.inputs[1].default_value = 1.0
    try: scn.view_settings.view_transform = 'AgX'
    except Exception: pass
    cam = bpy.data.cameras.new("Cam"); cam.clip_end = 20000; cam.lens = 55
    co = bpy.data.objects.new("Camera", cam); SUB["A9_Scene"].objects.link(co); scn.camera = co
    tg = bpy.data.objects.new("CamTarget", None); SUB["A9_Scene"].objects.link(tg)
    tr = co.constraints.new('TRACK_TO'); tr.target = tg; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
    for nm, rt, en in (("Key", (50, 0, 35), 3.5), ("Fill", (65, 0, -120), 1.2), ("Rim", (40, 0, 170), 2.0)):
        l = bpy.data.lights.new(nm, 'SUN'); l.energy = en; l.angle = math.radians(8)
        lo = bpy.data.objects.new(nm, l); SUB["A9_Scene"].objects.link(lo); lo.rotation_euler = [math.radians(v) for v in rt]
step("scene", setup_scene)

# ======================= 9. origins + exploded layout + labels =======================
def centre_origin(ob):
    lo, hi = bbox(ob); c = (lo + hi) / 2
    ob.data.transform(Matrix.Translation(-c)); ob.location = c
def layout():
    for c in list(CX.objects): bpy.data.objects.remove(c, do_unlink=True)
    for ob in CA.all_objects:
        if ob.type == 'MESH' and ob.name != "Floor": centre_origin(ob)
    reg = {p["obj"].name: p for p in PARTS}
    skip = ("E01_Eye", "E02_sensor_chip", "E04_J", "Floor")
    rows = {}
    order = ["A1_Shell_Locks", "A2_Frame_Decks_Arms", "A3b_Outer_Arms_Flight", "A5_Landing_Stands", "A5b_Prop_Guards", "A6_Camera_Pod", "A3_Props_Flight", "A7_Electronics_Purchased", "A8_Hardware"]
    for cname in order:
        for o in sorted(SUB[cname].objects, key=lambda o: o.name):
            if o.type != 'MESH' or o.name.startswith(skip): continue
            p = reg.get(o.name)
            if p: row = p["row"]
            elif o.name.startswith("P"): row = 0 if o.name.startswith(("P01", "P02", "P03", "P04")) else (1 if o.name.startswith(("P05", "P06", "P10", "P11")) else (2 if o.name.startswith(("P07", "P08", "P09", "P18")) else 3))
            elif o.name.startswith("H") or o.name.startswith("E08"): row = 5
            else: row = 4
            rows.setdefault(row, []).append(o)
    y = 0.0; X0 = 450.0
    for r in sorted(rows):
        items = rows[r]; depth = max(o.dimensions.y for o in items); x = X0
        for o in items:
            dims = o.dimensions
            e = o.copy(); CE.objects.link(e)
            e.location = Vector((x + dims.x / 2, y - depth / 2, FLOOR_Z + dims.z / 2))
            e["assembled_location_mm"] = list(o.location); e["part_id"] = o.name.split("_")[0]
            cu = bpy.data.curves.new("lbl_" + o.name, 'FONT'); cu.body = o.name.replace("_", " ")[:30]; cu.size = 5.0; cu.align_x = 'CENTER'
            t = bpy.data.objects.new("lbl_" + o.name, cu); cu.materials.append(M["label"]); CE.objects.link(t)
            t.location = (x + dims.x / 2, y - depth - 10, FLOOR_Z + 0.3)
            x += max(dims.x, 45) + 35
        y -= depth + 70
    log("layout rows", {k: len(v) for k, v in rows.items()})
step("layout", layout)

# ======================= 9b. viewport + view cameras (so the whole exploded layout is visible on open) =======================
def setup_views():
    objs = [o for o in CE.objects if o.type == 'MESH']
    lo = Vector((min(min(o.location.x - o.dimensions.x / 2 for o in objs), -260), min(min(o.location.y - o.dimensions.y / 2 for o in objs), -260), FLOOR_Z))
    hi = Vector((max(o.location.x + o.dimensions.x / 2 for o in objs), max(max(o.location.y + o.dimensions.y / 2 for o in objs), 260), 120))
    ctr = (lo + hi) / 2; size = max(hi.x - lo.x, hi.y - lo.y)
    VC = coll("C_View_Cameras")
    def vcam(name, loc, target, lens=None, ortho=None):
        cd = bpy.data.cameras.new(name); cd.clip_start = 1; cd.clip_end = 100000
        if ortho: cd.type = 'ORTHO'; cd.ortho_scale = ortho
        else: cd.lens = lens or 50
        co = bpy.data.objects.new(name, cd); VC.objects.link(co); co.location = loc
        co.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    vcam("VIEW_01_Assembled_front", (420, -700, 160), (0, 0, -40), 55)
    vcam("VIEW_02_Assembled_folded_side", (700, 0, 60), (0, 0, -30), 55)
    vcam("VIEW_03_Hinge_closeup_arm1", (150, 33, 45), (58.7, -58.7, 18), 60)
    vcam("VIEW_04_Exploded_top", (ctr.x, ctr.y, 4000), (ctr.x, ctr.y + 1, FLOOR_Z), ortho=size * 1.08)
    vcam("VIEW_05_Exploded_angle", (ctr.x, ctr.y - size * 0.8, size * 0.55), (ctr.x, ctr.y, FLOOR_Z), 30)
    rows = sorted(set(round(o.location.y) for o in objs if o.location.x > 300), reverse=True)
    for k, ry in enumerate(rows):
        ro = [o for o in objs if abs(o.location.y - ry) < 1]
        x0 = min(o.location.x - o.dimensions.x / 2 for o in ro); x1 = max(o.location.x + o.dimensions.x / 2 for o in ro)
        xc = (x0 + x1) / 2; w = x1 - x0 + 120
        vcam("VIEW_%02d_Exploded_row_%d" % (6 + k, k), (xc, ry - w * 0.75, w * 0.5 + FLOOR_Z), (xc, ry, FLOOR_Z), 35)

    for scr in bpy.data.screens:
        for area in scr.areas:
            if area.type != 'VIEW_3D': continue
            for sp in area.spaces:
                if sp.type != 'VIEW_3D': continue
                sp.clip_start = 0.5; sp.clip_end = 1000000.0
                try: sp.shading.color_type = 'MATERIAL'
                except Exception: pass
                r = sp.region_3d
                if r is None: continue
                r.view_perspective = 'PERSP'; r.view_location = ctr; r.view_distance = size * 0.8
                r.view_rotation = Quaternion((0.82, 0.42, 0.18, 0.35)).normalized()
    for v in ("Layout",):
        ws = bpy.data.workspaces.get(v)
        try:
            if ws: bpy.context.window.workspace = ws
        except Exception: pass
    log("views: centre", tuple(round(c) for c in ctr), "size", round(size))

# ======================= 10. print checks + STL export =======================
def write_stl(ob, path):
    me = ob.data; me.calc_loop_triangles(); mw = ob.matrix_world
    with open(path, "wb") as f:
        f.write(b"AI helper drone v2 - units mm".ljust(80, b" ")); f.write(struct.pack("<I", len(me.loop_triangles)))
        for t in me.loop_triangles:
            vs = [mw @ me.vertices[i].co for i in t.vertices]; n = (vs[1] - vs[0]).cross(vs[2] - vs[0]).normalized()
            f.write(struct.pack("<3f", *n))
            for v in vs: f.write(struct.pack("<3f", *v))
            f.write(b"\x00\x00")
def checks():
    rep = []
    for p in PARTS:
        if not p["printed"]: continue
        ob = p["obj"]; bm = bmesh.new(); bm.from_mesh(ob.data)
        nm = sum(1 for e in bm.edges if not e.is_manifold); vol = bm.calc_volume(signed=False); bm.free()
        d = ob.dimensions
        rep.append(dict(part=ob.name, id=p["pid"], name=p["name"], qty=p["qty"], size_mm=[round(d.x, 1), round(d.y, 1), round(d.z, 1)],
                        solid_volume_cm3=round(vol / 1000, 1), non_manifold_edges=nm, note=p["note"]))
        if p["stl"]:
            fn = "%s_%s_x%s.stl" % (p["pid"], p["name"].split(" (")[0].replace(" ", "_").replace("/", "-"), p["qty"])
            write_stl(ob, os.path.join(STL_DIR, fn))
    json.dump(rep, open(os.path.join(OUT, "print_parts_report.json"), "w"), indent=1)
    for r in rep: log("PART %-34s size %-22s vol %6.1f cm3  non-manifold edges %d" % (r["part"], r["size_mm"], r["solid_volume_cm3"], r["non_manifold_edges"]))
    MASS = {"E07": 32, "E05": 125, "E06": 11, "E03": 12, "E04_PCB": 42, "E02_VL53": 2.5, "E01_Display": 15, "E09": 9, "E10": 3,
            "E08": 3, "H07": 1.3, "H01": 0.6, "H04": 2, "H05": 1.5, "H06": 1, "H02": 0.05, "H03": 0.07, "P12": 2}
    tot = 0.0; mom = Vector((0, 0, 0)); printed = 0.0
    for o in CA.all_objects:
        if o.type != 'MESH' or o.name == "Floor" or o.users_collection[0] == SUB["A4_Props_Folded"]: continue
        if o.name.startswith("P"):
            bm = bmesh.new(); bm.from_mesh(o.data); v = bm.calc_volume(signed=False) / 1000; bm.free()
            m = v * 1.24 * (0.9 if o.name.startswith(("P01", "P02")) else 0.6); printed += m
        else:
            m = next((g for k, g in MASS.items() if o.name.startswith(k)), 0.0)
        tot += m; mom += Vector(o.location) * m
    tot += 40; cg = mom / tot   # + ~40 g wiring at the centre
    log("MASS printed %.0f g, total estimate %.0f g, centre of gravity (x, y, z) = (%.1f, %.1f, %.1f) mm" % (printed, tot, cg.x, cg.y, cg.z))
    hw = [dict(id=p["pid"], name=p["name"], qty=p["qty"], note=p["note"]) for p in PARTS if not p["printed"]]
    json.dump(hw, open(os.path.join(OUT, "purchased_parts.json"), "w"), indent=1)
step("checks_stl", checks)
SUB["A4_Props_Folded"].hide_render = True; SUB["A4_Props_Folded"].hide_viewport = True
CX.hide_render = True
step("viewports", setup_views)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "AI_Helper_Drone_v2_print.blend"))
log("saved blend; BUILD FINISHED")
