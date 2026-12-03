# Rebuilds the drone (build_drone.py: folding arms + lock sleeves), then renders journal screenshots to Drone_Model\screenshots.
# Run from Blender's Text Editor (Alt+P). The saved .blend opens on the full exploded layout.
import bpy, os, math
exec(open(r"C:\Users\HP\Downloads\A1.1_REPAIRED_r5\A1.1_REPAIRED\PCB_A_SENSOR_HUB_IMPLEMENTATION\PCB_A\KiCad_Project\build_drone.py").read())
import bpy, os, math
from mathutils import Vector, Matrix
SHOT = os.path.join(OUT, "screenshots"); os.makedirs(SHOT, exist_ok=True)
for _f in os.listdir(SHOT):
    if _f.endswith((".png", ".txt")): os.remove(os.path.join(SHOT, _f))
scn = bpy.context.scene
try: scn.eevee.taa_render_samples = 32
except Exception: pass
scn.render.resolution_x, scn.render.resolution_y = 1920, 1200
cam = scn.camera; tgt = bpy.data.objects.get("CamTarget"); cam.data.clip_end = 100000
def C(n): return bpy.data.collections.get(n)
def show(n, v): C(n).hide_render = not v
ASM = [c.name for c in C("A_Assembled_Drone").children if c.name != "A9_Scene"]
def state(folded=False, stands=True, guards=True, shell=True, exploded=False):
    for n in ASM: show(n, not exploded)
    show("B_Exploded_Print_Layout", exploded)
    if exploded: return
    show("A3_Props_Flight", not folded); show("A3b_Outer_Arms_Flight", not folded); show("A4_Props_Folded", folded)
    show("A5_Landing_Stands", stands); show("A5b_Prop_Guards", guards); show("A1_Shell_Locks", shell)
def shot(name, loc, t, lens=55, ortho=None):
    cam.location = loc; tgt.location = t
    if ortho: cam.data.type = 'ORTHO'; cam.data.ortho_scale = ortho
    else: cam.data.type = 'PERSP'; cam.data.lens = lens
    scn.render.filepath = os.path.join(SHOT, name + ".png"); bpy.ops.render.render(write_still=True)
def xform(names, M):
    for nm in names:
        o = bpy.data.objects[nm]; o.matrix_world = M @ o.matrix_world
try:
    state()
    shot("01_assembled_flight_front", (420, -700, 160), (0, 0, -40))
    shot("02_assembled_flight_rear", (-450, 650, 220), (0, 0, -30))
    shot("03_assembled_top", (0, -1, 950), (0, 0, 0), 45)
    shot("04_assembled_side", (760, 0, 20), (0, 0, -35), 50)
    state(folded=True, stands=False, guards=False)
    shot("05_folded_compact_front", (420, -700, 160), (0, 0, -30))
    shot("06_folded_compact_side", (520, -520, 40), (0, 0, -25), 55)
    shot("07_folded_compact_top", (0, -1, 900), (0, 0, 0), 50)
    d = Vector((0.7071, -0.7071, 0)); t = Vector((0.7071, 0.7071, 0)); h = d * HX + Vector((0, 0, PZ))
    side = h + d * 30 + t * 200 + Vector((0, 0, 35)); look = h + d * 30 + Vector((0, 0, -8))
    ARM1 = ["P07B_Arm_Outer_1", "E07_Motor_2207_1", "P12_Prop_Hub_1", "E08_Blade_1a", "E08_Blade_1b"]
    SLV1 = ["P18_Arm_Lock_Sleeve_1"]
    state(stands=False, guards=False, shell=False)
    shot("08_hinge_1_locked_sleeve_on", side, look, 36)
    shot("08a_hinge_closeup_sleeve_and_bolt", h + t * 120 + Vector((0, 0, 20)), h, 70)
    shot("08b_hinge_1_locked_from_above", h + d * 40 + t * 70 + Vector((0, 0, 110)), h + d * 10, 70)
    park = Matrix.Translation(d * SLV_TRAVEL)
    xform(SLV1, park)
    shot("09_hinge_2_sleeve_slid_out_unlocked", side, look, 36)
    F45 = fold_matrix(45, 45.0)
    xform(ARM1 + SLV1, F45)
    shot("10_hinge_3_folding_45deg", side, h + d * 25 + Vector((0, 0, -22)), 34)
    xform(ARM1 + SLV1, F45.inverted()); xform(SLV1, park.inverted())
    state(folded=True, stands=False, guards=False, shell=False)
    shot("11_hinge_4_folded_90deg", side, h + d * 15 + Vector((0, 0, -30)), 34)
    state(folded=True, stands=False, guards=False)
    shot("12_folded_arm_in_pocket_closeup", h + d * 230 + t * 60 + Vector((0, 0, 60)), d * 85 + Vector((0, 0, -15)), 55)
    state()
    shot("13_hinge_in_pocket_flight", h + d * 200 + t * 90 + Vector((0, 0, 110)), h + d * 5, 60)
    up = [o for o in C("A_Assembled_Drone").all_objects if o.name.startswith(("P01", "P03", "P10", "P11_ToF_Retainer_ToF3", "P11_ToF_Retainer_ToF4", "P11_ToF_Retainer_ToF5", "P11_ToF_Retainer_ToF6", "E01", "H01_Magnet_6x2_receiver"))]
    for o in up: o.hide_render = True
    show("A3_Props_Flight", False)
    shot("14_cutaway_interior", (330, -500, 420), (0, 0, -10))
    for o in up: o.hide_render = False
    state()
    shot("15_lockA_magnet_tab", (60, -260, 20), (0, -100, 0), 70)
    shot("16_lockB_flip_clip", (260, -60, 20), (100, 0, 0), 70)
    shot("17_screen_front", (40, -360, 90), (0, -90, 40), 60)
    shot("18_rear_ports", (0, 330, -40), (0, 95, -20), 60)
    state(exploded=True)
    objs = [o for o in C("B_Exploded_Print_Layout").objects if o.type == 'MESH']
    xs = [o.location.x for o in objs]; ys = [o.location.y for o in objs]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2; span = max(max(xs) - min(xs), (max(ys) - min(ys)) * 1.6) + 300
    shot("20_exploded_all_parts_top", (cx, cy - 1, 3000), (cx, cy, -150), ortho=span)
    shot("21_exploded_all_parts_angle", (cx, cy - span * 0.75, span * 0.45), (cx, cy, -150), 35)
    rows = sorted(set(round(o.location.y) for o in objs), reverse=True)
    for k, ry in enumerate(rows):
        ro = [o for o in objs if abs(o.location.y - ry) < 1]
        x0 = min(o.location.x for o in ro); x1 = max(o.location.x for o in ro)
        w = min(x1 - x0 + 250, 900); xc = x0 + w / 2 - 120
        shot("22_exploded_row_%d" % k, (xc, ry - w * 0.9, w * 0.55 - 150), (xc, ry, -140), 45)
        if x1 - x0 + 250 > 900:                                  # long row: second half
            xc2 = x1 - w / 2 + 120
            shot("22_exploded_row_%d_b" % k, (xc2, ry - w * 0.9, w * 0.55 - 150), (xc2, ry, -140), 45)
    E = {o.name: o for o in objs}
    for key, nm in (("P07A_Arm_Inner_1", "23_part_arm_inner_fork"), ("P07B_Arm_Outer_1", "24_part_arm_outer_tongue"), ("P18_Arm_Lock_Sleeve_1", "25_part_lock_sleeve")):
        o = next(v for kk, v in E.items() if kk.startswith(key))
        shot(nm, o.location + Vector((60, -110, 80)), o.location, 70)
    lo = next(v for kk, v in E.items() if kk.startswith("P02_Lower_Hatch"))
    shot("26_lower_hatch_inside", (lo.location.x + 200, lo.location.y - 330, lo.location.z + 420), lo.location, 50)
    upo = next(v for kk, v in E.items() if kk.startswith("P01_Upper_Hatch"))
    shot("27_upper_hatch_exploded", (upo.location.x + 200, upo.location.y - 330, upo.location.z + 420), upo.location, 50)
    state()
    open(os.path.join(SHOT, "shots_done.txt"), "w").write("done")
except Exception:
    import traceback; open(os.path.join(SHOT, "shots_error.txt"), "w").write(traceback.format_exc())
