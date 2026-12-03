# 2D DXF (R12) outlines of the flat printed parts, 1 unit = 1 mm, centred on the part's origin.
import math, os, numpy as np
def azd(az): a = math.radians(az); return (math.sin(a), -math.cos(a))
def pol(rho, az): d = azd(az); return (d[0] * rho, d[1] * rho)
class DXF:
    def __init__(s): s.e = []
    def line(s, a, b, layer="CUT"): s.e += ["0", "LINE", "8", layer, "10", "%.4f" % a[0], "20", "%.4f" % a[1], "30", "0", "11", "%.4f" % b[0], "21", "%.4f" % b[1], "31", "0"]
    def circle(s, c, r, layer="HOLES"): s.e += ["0", "CIRCLE", "8", layer, "10", "%.4f" % c[0], "20", "%.4f" % c[1], "30", "0", "40", "%.4f" % r]
    def poly(s, pts, layer="CUT"):
        for i in range(len(pts)): s.line(pts[i], pts[(i + 1) % len(pts)], layer)
    def rect(s, x0, y0, x1, y1, layer="CUT"): s.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], layer)
    def save(s, fn): open(fn, "w").write("\n".join(["0", "SECTION", "2", "ENTITIES"] + s.e + ["0", "ENDSEC", "0", "EOF"]) + "\n")
def deck_outline(R, notch_r, half):
    pts = []; rr = math.sqrt(R * R - half * half); da = math.degrees(math.atan2(half, rr)); A = (45, 135, 225, 315)
    for k, az in enumerate(A):
        nxt = A[(k + 1) % 4] + (360 if k == 3 else 0)
        for a in np.linspace(az + da, nxt - da, 60): d = azd(a); pts.append((d[0] * R, d[1] * R))
        d = azd(nxt); n = (-d[1], d[0])
        for (r, t) in ((rr, -half), (notch_r, -half), (notch_r, half), (rr, half)): pts.append((d[0] * r + n[0] * t, d[1] * r + n[1] * t))
    return pts
def slot(D, c, d, dr, dt):
    n = (-d[1], d[0]); D.poly([(c[0] + d[0] * a + n[0] * b, c[1] + d[1] * a + n[1] * b) for a, b in ((-dr, -dt), (dr, -dt), (dr, dt), (-dr, dt))], "SLOTS")
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "DXF_2D")
os.makedirs(out, exist_ok=True)
D = DXF(); D.poly(deck_outline(78, 66, 24.5))
for sx in (-15.25, 15.25):
    for sy in (-15.25, 15.25): D.circle((sx, sy), 1.7)
for az in (0, 90, 180, 270):
    for rho in (59.4, 70): D.circle(pol(rho, az), 1.7)
    D.circle(pol(40, az), 5)
for az in (45, 135, 225, 315):
    for rho in (48, 60): D.circle(pol(rho, az), 1.7)
for k in range(8): D.circle(pol(38, 22.5 + 45 * k), 8)
for a in [90 * k + s for k in range(4) for s in (-15, 15)]:
    for rho in (69.5, 74.5): slot(D, pol(rho, a), azd(a), 1, 2)
D.save(os.path.join(out, "P05_Deck_1_flight_deck_3mm.dxf"))
D = DXF(); D.poly(deck_outline(90, 66, 24.5))
for az in (0, 90, 180, 270):
    for rho in (85, 70): D.circle(pol(rho, az), 1.7)
for sx in (-18, 18):
    for sy in (-20.5, 20.5): D.rect(sx - 11, sy - 1.5, sx + 11, sy + 1.5, "SLOTS")
for sx in (-29, 29):
    for sy in (-53.5, -30.5): D.circle((sx, sy), 1.35)
for (x, y, r) in ((-46, -12, 6), (52, -30, 9), (25, -70, 6), (-55, 35, 8), (55, 35, 8)): D.circle((x, y), r)
for a in [90 * k + s for k in range(4) for s in (-15, 15)]:
    for rho in (77.5, 82.5): slot(D, pol(rho, a), azd(a), 1, 2)
D.save(os.path.join(out, "P06_Deck_2_power_deck_3mm.dxf"))
D = DXF(); D.rect(-31, -26, 31, 26); D.circle((-27.9, 0), 1.2); D.circle((27.9, 0), 1.2); D.rect(-10, -24, 10, -20, "SLOTS")
D.save(os.path.join(out, "P10_Screen_retainer_2mm.dxf"))
D = DXF(); D.rect(-17.5, -6, 17.5, 6); D.circle((-14.8, 0), 1.2); D.circle((14.8, 0), 1.2); D.rect(-5, -2, 5, 2, "SLOTS")
D.save(os.path.join(out, "P11_ToF_retainer_1.6mm.dxf"))
D = DXF(); D.rect(-31, -8, 31, 8); D.rect(-11.7, -6.3, 11.7, 6.3, "SLOTS")
for x, r in ((-13.75, 1.0), (13.75, 1.0), (-27, 1.45), (27, 1.45)): D.circle((x, 0), r)
D.save(os.path.join(out, "P15_Yaw_servo_bracket_2.5mm.dxf"))
D = DXF(); D.circle((0, 0), 34, "CUT"); D.circle((0, 0), 20.4, "CUT")
for a in (0, 90, 180, 270): D.circle((27 * math.cos(math.radians(a)), 27 * math.sin(math.radians(a))), 1.45)
D.save(os.path.join(out, "P13_P14_Camera_flange_ring_plan.dxf"))
print(sorted(os.listdir(out)))
