# CAD-style views of the whole drone (white background, black outlines, orthographic). Uses the saved model as loaded.
import bpy, os, math
from mathutils import Vector
BASE = r"C:\Users\HP\Downloads\A1.1_REPAIRED_r5\A1.1_REPAIRED\PCB_A_SENSOR_HUB_IMPLEMENTATION\PCB_A\KiCad_Project\Drone_Model"
OUT = os.path.join(BASE, "screenshots", "CAD_views"); os.makedirs(OUT, exist_ok=True)
scn = bpy.context.scene
try:
    scn.render.engine = 'BLENDER_WORKBENCH'
    sh = scn.display.shading
    sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'
    sh.show_object_outline = True; sh.object_outline_color = (0, 0, 0)
    sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.cavity_ridge_factor = 1.0; sh.cavity_valley_factor = 1.0
    sh.show_shadows = False; sh.show_specular_highlight = True
    scn.display.render_aa = '8'
    if scn.world is None: scn.world = bpy.data.worlds.new("World")
    scn.world.color = (1, 1, 1)
    scn.render.film_transparent = False
    scn.render.resolution_x, scn.render.resolution_y = 1920, 1200; scn.render.resolution_percentage = 100
    scn.view_settings.view_transform = 'Standard'
    cam = scn.camera; tgt = bpy.data.objects.get("CamTarget"); cam.data.clip_start = 1; cam.data.clip_end = 100000
    fl = bpy.data.objects.get("Floor")
    if fl: fl.hide_render = True
    C = bpy.data.collections
    ASM = [c.name for c in C["A_Assembled_Drone"].children if c.name != "A9_Scene"]
    def show(n, v):
        if n in C: C[n].hide_render = not v
    def state(folded=False, stands=True, guards=True, exploded=False, shell=True):
        for n in ASM: show(n, not exploded)
        show("B_Exploded_Print_Layout", exploded)
        if exploded: return
        show("A3_Props_Flight", not folded); show("A3b_Outer_Arms_Flight", not folded); show("A4_Props_Folded", folded)
        show("A5_Landing_Stands", stands); show("A5b_Prop_Guards", guards); show("A1_Shell_Locks", shell)
    def shot(name, d, target, ortho, xray=False):
        sh.show_xray = xray
        if xray: sh.xray_alpha = 0.35
        t = Vector(target); dd = Vector(d).normalized()
        cam.location = t + dd * 1500; tgt.location = t
        cam.data.type = 'ORTHO'; cam.data.ortho_scale = ortho
        scn.render.filepath = os.path.join(OUT, name + ".png"); bpy.ops.render.render(write_still=True)
    c0 = (0, 0, -25)
    state()
    shot("01_flight_isometric_front_right", (1, -1, 0.8), c0, 720)
    shot("02_flight_isometric_rear_left", (-1, 1, 0.8), c0, 720)
    shot("03_flight_front", (0, -1, 0.0001), c0, 540)
    shot("04_flight_rear", (0, 1, 0.0001), c0, 540)
    shot("05_flight_right", (1, 0, 0.0001), c0, 540)
    shot("06_flight_left", (-1, 0, 0.0001), c0, 540)
    shot("07_flight_top", (0, -0.0001, 1), (0, 0, 0), 660)
    shot("08_flight_bottom", (0, 0.0001, -1), (0, 0, 0), 660)
    shot("09_flight_xray_internals", (1, -1, 0.8), c0, 720, xray=True)
    state(folded=True, stands=False, guards=False)
    shot("10_folded_isometric", (1, -1, 0.8), (0, 0, -10), 500)
    shot("11_folded_front", (0, -1, 0.0001), (0, 0, -15), 460)
    shot("12_folded_top", (0, -0.0001, 1), (0, 0, 0), 420)
    state()
    up = [o for o in C["A_Assembled_Drone"].all_objects if o.name.startswith(("P01", "P03", "P10", "P11_ToF_Retainer_ToF3", "P11_ToF_Retainer_ToF4", "P11_ToF_Retainer_ToF5", "P11_ToF_Retainer_ToF6", "E01", "H01_Magnet_6x2_receiver"))]
    for o in up: o.hide_render = True
    show("A3_Props_Flight", False)
    shot("13_cutaway_upper_hatch_removed", (1, -1, 1.1), c0, 720)
    for o in up: o.hide_render = False
    state(exploded=True); scn.render.resolution_x, scn.render.resolution_y = 3840, 2400
    objs = [o for o in C["B_Exploded_Print_Layout"].objects if o.type == 'MESH']
    xs = [o.location.x for o in objs]; ys = [o.location.y for o in objs]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2; span = max(max(xs) - min(xs), (max(ys) - min(ys)) * 1.6) + 300
    shot("14_exploded_all_parts_top", (0, -0.0001, 1), (cx, cy, -150), span)
    shot("15_exploded_all_parts_isometric", (1, -1, 0.9), (cx, cy, -150), span * 1.05)
    scn.render.resolution_x, scn.render.resolution_y = 1920, 1200
    rows = sorted(set(round(o.location.y) for o in objs), reverse=True)
    for k, ry in enumerate(rows):
        ro = [o for o in objs if abs(o.location.y - ry) < 1]
        x0 = min(o.location.x - o.dimensions.x / 2 for o in ro); x1 = max(o.location.x + o.dimensions.x / 2 for o in ro)
        allb = list(C["B_Exploded_Print_Layout"].all_objects)
        for o in allb: o.hide_render = o not in ro
        shot("16_exploded_row_%d" % k, (0.25, -1, 0.8), ((x0 + x1) / 2, ry, -140), (x1 - x0) + 80)
        for o in allb: o.hide_render = False
    state(); sh.show_xray = False; scn.render.resolution_x, scn.render.resolution_y = 1920, 1200
    if fl: fl.hide_render = False
    open(os.path.join(OUT, "cad_views_done.txt"), "w").write("done")
except Exception:
    import traceback; open(os.path.join(OUT, "cad_views_error.txt"), "w").write(traceback.format_exc())
