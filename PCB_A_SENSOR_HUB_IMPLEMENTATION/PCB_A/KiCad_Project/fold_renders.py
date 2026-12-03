# Renders close-ups of one prop folding (uses the drone already built in this Blender session).
import bpy, os
OUT = r"C:\Users\HP\Downloads\A1.1_REPAIRED_r5\A1.1_REPAIRED\PCB_A_SENSOR_HUB_IMPLEMENTATION\PCB_A\KiCad_Project\Drone_Model\renders_v2"
scn = bpy.context.scene; cam = scn.camera; tgt = bpy.data.objects["CamTarget"]
C = bpy.data.collections
def show(n, v): C[n].hide_render = not v
def shot(name, loc, t, lens):
    cam.data.type = 'PERSP'; cam.data.lens = lens; cam.location = loc; tgt.location = t
    scn.render.filepath = os.path.join(OUT, name + ".png"); bpy.ops.render.render(write_still=True)
show("B_Exploded_Print_Layout", False); show("A_Assembled_Drone", True)
for o in list(C["A3_Props_Flight"].objects):      # hubs stay on the motors in both states
    if o.name.startswith("P12") and o.name not in C["A2_Frame_Decks_Arms"].objects:
        C["A2_Frame_Decks_Arms"].objects.link(o)
for n, fl, fo in (("flight", True, False), ("folded", False, True)):
    show("A3_Props_Flight", fl); show("A4_Props_Folded", fo)
    shot("25_fold_top_%s" % n, (113.1, -113.6, 330), (113.1, -113.1, 50), 42)
    shot("26_fold_angle_%s" % n, (250, -230, 150), (105, -105, 45), 55)
show("A3_Props_Flight", True); show("A4_Props_Folded", False)
open(os.path.join(OUT, "fold_done.txt"), "w").write("done")
