# Rebuilds the v2 printable drone (build_drone.py), then renders review images. Run from Blender's Text Editor (Alt+P).
import bpy, os, math
exec(open(r"C:\Users\HP\Downloads\A1.1_REPAIRED_r5\A1.1_REPAIRED\PCB_A_SENSOR_HUB_IMPLEMENTATION\PCB_A\KiCad_Project\build_drone.py").read())
import bpy, os, math
OUT = r"C:\Users\HP\Downloads\A1.1_REPAIRED_r5\A1.1_REPAIRED\PCB_A_SENSOR_HUB_IMPLEMENTATION\PCB_A\KiCad_Project\Drone_Model\renders_v2"
os.makedirs(OUT, exist_ok=True)
scn = bpy.context.scene
try: scn.eevee.taa_render_samples = 32
except Exception: pass
cam = scn.camera; tgt = bpy.data.objects.get("CamTarget")
def C(n): return bpy.data.collections.get(n)
def show(n, v): C(n).hide_render = not v
def shot(name, loc, t, lens=55, ortho=None):
    cam.location = loc; tgt.location = t
    if ortho: cam.data.type = 'ORTHO'; cam.data.ortho_scale = ortho
    else: cam.data.type = 'PERSP'; cam.data.lens = lens
    scn.render.filepath = os.path.join(OUT, name + ".png"); bpy.ops.render.render(write_still=True)
try:
    show("B_Exploded_Print_Layout", False)
    shot("01_assembled_front34", (420, -700, 160), (0, 0, -40))
    shot("02_lockA_magnet_tab_front", (60, -260, 20), (0, -100, 0), lens=70)
    shot("03_lockB_flip_clip_right", (260, -60, 20), (100, 0, 0), lens=70)
    from mathutils import Matrix, Vector
    def swing(names, piv, axis, deg):
        for nm in names:
            o = bpy.data.objects[nm]; p = Vector(piv)
            o.matrix_world = Matrix.Translation(p) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-p) @ o.matrix_world
    A = ["P03_LockA_Magnet_Tab_Front", "H01_Magnet_6x2_tab_Front"]; B = ["P04_LockB_Flip_Lever_Right"]
    shot("12_lockA_side_closed", (170, -150, 0), (0, -101, -2), lens=90)
    swing(A, (0, -103.25, -14), 'X', 70)
    shot("13_lockA_open", (90, -230, 20), (0, -103, -4), lens=80)
    shot("13b_lockA_open_side", (170, -150, 0), (0, -104, -4), lens=90)
    swing(A, (0, -103.25, -14), 'X', -70)
    shot("14_lockB_closeup_closed", (230, -90, 25), (102, 0, 1), lens=85)
    shot("15_lockB_side_closed", (110, -170, 2), (103, 0, 0), lens=90)
    swing(B, (103.8, 0, -9), 'Y', 60)
    shot("16_lockB_open", (230, -90, 25), (104, 0, 1), lens=85)
    swing(B, (103.8, 0, -9), 'Y', -60)
    shot("17_lockB_snap_fingers", (175, -70, -20), (104, 0, 2), lens=110)
    shot("18_lockA_snap_fingers", (60, -175, -20), (0, -104, 2), lens=110)
    swing(B, (103.8, 0, -9), 'Y', 25)
    shot("19_lockB_snap_half_open", (175, -70, -20), (104, 0, 2), lens=110)
    swing(B, (103.8, 0, -9), 'Y', -25)
    shot("20_rear_ports_charge_switch", (0, 330, -40), (0, 95, -20), lens=60)
    shot("21_front_low_usb_and_intake_vents", (90, -320, -125), (0, -40, -60), lens=50)
    shot("22_top_exhaust_vents", (150, -220, 330), (0, 0, 60), lens=55)
    shot("23_prop_guard_closeup", (330, -360, 140), (113, -113, 35), lens=55)
    show("A3_Props_Flight", False); show("A4_Props_Folded", True)
    shot("24_deck_zip_tie_anchors", (250, -260, 260), (0, 0, 10), lens=50) if False else None
    show("A3_Props_Flight", True); show("A4_Props_Folded", False)
    shot("11_screen_front_closeup", (40, -360, 90), (0, -90, 40), lens=60)
    up = [o for o in bpy.data.collections["A_Assembled_Drone"].all_objects if o.name.startswith(("P01", "P03", "P10", "P11_ToF_Retainer_ToF3", "P11_ToF_Retainer_ToF4", "P11_ToF_Retainer_ToF5", "P11_ToF_Retainer_ToF6", "E01", "H01_Magnet_6x2_receiver"))]
    for o in up: o.hide_render = True
    show("A3_Props_Flight", False)
    shot("04_cutaway_interior", (330, -500, 420), (0, 0, -10))
    for o in up: o.hide_render = False
    show("A3_Props_Flight", True)
    show("A3_Props_Flight", False); show("A4_Props_Folded", True); show("A5_Landing_Stands", False)
    shot("05_stowed_props_folded_no_stands", (420, -700, 160), (0, 0, -40))
    show("A3_Props_Flight", True); show("A4_Props_Folded", False); show("A5_Landing_Stands", True)
    # exploded layout (keep floor + lights from A9_Scene visible)
    asm = [c.name for c in C("A_Assembled_Drone").children if c.name != "A9_Scene"]
    for n in asm: show(n, False)
    show("B_Exploded_Print_Layout", True)
    objs = [o for o in C("B_Exploded_Print_Layout").objects if o.type == 'MESH']
    xs = [o.location.x for o in objs]; ys = [o.location.y for o in objs]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2; span = max(max(xs) - min(xs), (max(ys) - min(ys)) * 1.6) + 300
    shot("06_exploded_layout_top", (cx, cy - 1, 3000), (cx, cy, -150), ortho=span)
    shot("07_exploded_layout_angle", (cx, cy - span * 0.75, span * 0.45), (cx, cy, -150), lens=35)
    E = {o.name: o for o in objs}
    # close-ups of each row
    rows = sorted(set(round(o.location.y) for o in objs), reverse=True)
    for k, ry in enumerate(rows):
        ro = [o for o in objs if abs(o.location.y - ry) < 1]
        x0 = min(o.location.x for o in ro); x1 = max(o.location.x for o in ro)
        w = min(x1 - x0 + 250, 900); xc = x0 + w / 2 - 120
        shot("10_layout_row_%d" % k, (xc, ry - w * 0.9, w * 0.55 - 150), (xc, ry, -140), lens=45)
    lo = next(v for kk, v in E.items() if kk.startswith("P02_Lower_Hatch"))
    shot("09_lower_hatch_inside", (lo.location.x + 200, lo.location.y - 330, lo.location.z + 420), lo.location, lens=50)
    show("B_Exploded_Print_Layout", False)
    for n in asm: show(n, False)
    up = [o for o in C("A1_Shell_Locks").objects if o.name.startswith(("P01", "P10", "P11_ToF_Retainer_ToF3", "P11_ToF_Retainer_ToF4", "P11_ToF_Retainer_ToF5", "P11_ToF_Retainer_ToF6"))]
    show("A1_Shell_Locks", True)
    hid = [o for o in C("A1_Shell_Locks").objects if o not in up]
    for o in hid: o.hide_render = True
    fl = bpy.data.objects.get("Floor"); fl.hide_render = True
    shot("08_upper_hatch_inside_from_below", (120, -260, -220), (0, 0, 40), lens=40)
    for o in hid: o.hide_render = False
    fl.hide_render = False
    for n in asm: show(n, True)
    show("A4_Props_Folded", False)
    open(os.path.join(OUT, "render_done.txt"), "w").write("done")
except Exception:
    import traceback; open(os.path.join(OUT, "render_error.txt"), "w").write(traceback.format_exc())
