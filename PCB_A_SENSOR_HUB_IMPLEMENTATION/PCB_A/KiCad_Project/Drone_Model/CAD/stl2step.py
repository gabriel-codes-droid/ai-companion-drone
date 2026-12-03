"""Convert binary STL files to STEP AP214 (faceted B-rep: one planar face per triangle, millimetres).
Usage: python3 stl2step.py <stl_dir> <out_dir>"""
import os, struct, sys, math, datetime

def read_stl(path):
    data = open(path, "rb").read()
    n = struct.unpack_from("<I", data, 80)[0]
    if 84 + n * 50 != len(data):
        raise ValueError("not a binary STL: " + path)
    tris = []
    for i in range(n):
        v = struct.unpack_from("<12f", data, 84 + i * 50)
        tris.append((v[3:6], v[6:9], v[9:12]))
    return tris

def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def norm(a):
    l = math.sqrt(a[0] ** 2 + a[1] ** 2 + a[2] ** 2)
    return None if l < 1e-12 else (a[0] / l, a[1] / l, a[2] / l)
def num(x):
    s = ("%.6f" % x).rstrip("0")
    if s.endswith("."): s += "0"
    if s in ("-0.0",): s = "0.0"
    return s

def write_step(tris, out, pid, name):
    L = []; k = [0]
    def ent(s):
        k[0] += 1; L.append("#%d=%s;" % (k[0], s)); return k[0]
    ctx = ent("APPLICATION_CONTEXT('automotive design')")
    ent("APPLICATION_PROTOCOL_DEFINITION('international standard','automotive_design',2000,#%d)" % ctx)
    pc = ent("PRODUCT_CONTEXT('',#%d,'mechanical')" % ctx)
    pr = ent("PRODUCT('%s','%s','',(#%d))" % (pid, name, pc))
    pf = ent("PRODUCT_DEFINITION_FORMATION('','',#%d)" % pr)
    pdc = ent("PRODUCT_DEFINITION_CONTEXT('part definition',#%d,'design')" % ctx)
    pd = ent("PRODUCT_DEFINITION('design','',#%d,#%d)" % (pf, pdc))
    pds = ent("PRODUCT_DEFINITION_SHAPE('','',#%d)" % pd)
    ent("PRODUCT_RELATED_PRODUCT_CATEGORY('part',$,(#%d))" % pr)
    lu = ent("(LENGTH_UNIT()NAMED_UNIT(*)SI_UNIT(.MILLI.,.METRE.))")
    au = ent("(NAMED_UNIT(*)PLANE_ANGLE_UNIT()SI_UNIT($,.RADIAN.))")
    su = ent("(NAMED_UNIT(*)SI_UNIT($,.STERADIAN.)SOLID_ANGLE_UNIT())")
    um = ent("UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(1.E-04),#%d,'distance_accuracy_value','confusion accuracy')" % lu)
    gc = ent("(GEOMETRIC_REPRESENTATION_CONTEXT(3)GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT((#%d))GLOBAL_UNIT_ASSIGNED_CONTEXT((#%d,#%d,#%d))REPRESENTATION_CONTEXT('Context3D','3D context, mm'))" % (um, lu, au, su))
    o = ent("CARTESIAN_POINT('',(0.0,0.0,0.0))"); dz = ent("DIRECTION('',(0.0,0.0,1.0))"); dx = ent("DIRECTION('',(1.0,0.0,0.0))")
    ax0 = ent("AXIS2_PLACEMENT_3D('',#%d,#%d,#%d)" % (o, dz, dx))
    vid = {}
    def vert(p):
        key = (round(p[0], 4), round(p[1], 4), round(p[2], 4))
        if key not in vid:
            vid[key] = ent("CARTESIAN_POINT('',(%s,%s,%s))" % (num(key[0]), num(key[1]), num(key[2])))
        return vid[key], key
    faces = []; skipped = 0
    for (a, b, c) in tris:
        ia, ka = vert(a); ib, kb = vert(b); ic, kc = vert(c)
        if len({ka, kb, kc}) < 3: skipped += 1; continue
        n = norm(cross(sub(kb, ka), sub(kc, ka))); r = norm(sub(kb, ka))
        if n is None or r is None: skipped += 1; continue
        dn = ent("DIRECTION('',(%s,%s,%s))" % (num(n[0]), num(n[1]), num(n[2])))
        dr = ent("DIRECTION('',(%s,%s,%s))" % (num(r[0]), num(r[1]), num(r[2])))
        ap = ent("AXIS2_PLACEMENT_3D('',#%d,#%d,#%d)" % (ia, dn, dr))
        pl = ent("PLANE('',#%d)" % ap)
        lp = ent("POLY_LOOP('',(#%d,#%d,#%d))" % (ia, ib, ic))
        fb = ent("FACE_OUTER_BOUND('',#%d,.T.)" % lp)
        faces.append(ent("FACE_SURFACE('',(#%d),#%d,.T.)" % (fb, pl)))
    sh = ent("CLOSED_SHELL('',(%s))" % ",".join("#%d" % x for x in faces))
    fbrep = ent("FACETED_BREP('%s',#%d)" % (pid, sh))
    rep = ent("FACETED_BREP_SHAPE_REPRESENTATION('%s',(#%d,#%d),#%d)" % (name, ax0, fbrep, gc))
    ent("SHAPE_DEFINITION_REPRESENTATION(#%d,#%d)" % (pds, rep))
    now = datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    head = ["ISO-10303-21;", "HEADER;",
            "FILE_DESCRIPTION(('AI helper drone v2 - %s (faceted from STL, mm, assembled position)'),'2;1');" % name,
            "FILE_NAME('%s','%s',('Claude'),(''),'stl2step.py','','');" % (os.path.basename(out), now),
            "FILE_SCHEMA(('AUTOMOTIVE_DESIGN { 1 0 10303 214 1 1 1 1 }'));", "ENDSEC;", "DATA;"]
    with open(out, "w", newline="\n") as fo:
        fo.write("\n".join(head + L + ["ENDSEC;", "END-ISO-10303-21;"]) + "\n")
    return len(faces), skipped

if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]; os.makedirs(dst, exist_ok=True)
    for fn in sorted(os.listdir(src)):
        if not fn.lower().endswith(".stl"): continue
        pid = fn.split("_")[0]; name = fn[:-4].replace("'", "")
        nf, sk = write_step(read_stl(os.path.join(src, fn)), os.path.join(dst, fn[:-4] + ".step"), pid, name)
        print("%-40s faces %6d  skipped %d" % (fn, nf, sk))
