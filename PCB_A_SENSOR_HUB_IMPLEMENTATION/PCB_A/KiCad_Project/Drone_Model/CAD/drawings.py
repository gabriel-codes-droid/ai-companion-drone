# Dimensioned 2D drawings for the AI helper drone v2 (A3 sheets, mm). Values mirror build_drone.py.
import math, datetime
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Polygon, Circle, Rectangle, Arc
import numpy as np

W, H = 420.0, 297.0
LW = {"vis": 0.7, "hid": 0.4, "cen": 0.3, "thin": 0.35, "dim": 0.3, "border": 1.0}
DATE = "2026-12-03"
N_SHEETS = 11

class Sheet:
    def __init__(self, pdf, no, title, part, material="", qty="", scale="", notes=None):
        self.pdf = pdf; self.no = no
        self.fig = plt.figure(figsize=(W / 25.4, H / 25.4))
        self.ax = self.fig.add_axes([0, 0, 1, 1]); ax = self.ax
        ax.set_xlim(0, W); ax.set_ylim(0, H); ax.set_aspect("equal"); ax.axis("off")
        ax.add_patch(Rectangle((10, 10), W - 20, H - 20, fill=False, lw=LW["border"]))
        # title block
        x0, y0, bw, bh = 250, 10, 160, 38
        ax.add_patch(Rectangle((x0, y0), bw, bh, fill=False, lw=0.8))
        for yy in (y0 + 12, y0 + 22, y0 + 30): ax.plot([x0, x0 + bw], [yy, yy], "k", lw=0.4)
        ax.plot([x0 + 80, x0 + 80], [y0, y0 + 22], "k", lw=0.4)
        self.t(x0 + 3, y0 + 33, "AI HELPER DRONE v2", 9, bold=True)
        self.t(x0 + 3, y0 + 24.5, title, 8.5, bold=True)
        self.t(x0 + 3, y0 + 15, "Part: " + part, 7)
        self.t(x0 + 83, y0 + 15, "Material: " + material + ("   Qty: " + qty if qty else ""), 7)
        self.t(x0 + 3, y0 + 4, "Scale " + scale + "   Units mm   Third-angle projection", 6.5)
        self.t(x0 + 83, y0 + 4, "Sheet %d of %d   %s" % (no, N_SHEETS, DATE), 6.5)
        gen = ["General: dimensions in mm, as modelled in build_drone.py.",
               "Untoleranced dims +/-0.2. FDM holes print ~0.1-0.2 undersize: ream to size.",
               "Fit clearances are built into the model (see guide)."]
        for i, s in enumerate((notes or []) + gen):
            self.t(14, 14 + 4.2 * (len((notes or []) + gen) - 1 - i), s, 6.5)
    def t(self, x, y, s, size=7, ha="left", va="bottom", rot=0, bold=False, color="k"):
        self.ax.text(x, y, s, fontsize=size, ha=ha, va=va, rotation=rot, fontweight="bold" if bold else "normal", color=color, family="DejaVu Sans")
    def save(self):
        self.pdf.savefig(self.fig); self.fig.savefig("/tmp/drone/cad/preview_%02d.png" % self.no, dpi=60); plt.close(self.fig)

class View:
    def __init__(self, sh, ox, oy, s, label=None, lx=None, ly=None):
        self.sh, self.ax, self.ox, self.oy, self.s = sh, sh.ax, ox, oy, s
        if label: sh.t(lx if lx is not None else ox, ly if ly is not None else oy, label, 7.5, ha="center", bold=True)
    def P(self, u, v): return (self.ox + u * self.s, self.oy + v * self.s)
    def style(self, st):
        return dict(color="k", lw=LW[st], ls={"vis": "-", "hid": (0, (3, 1.5)), "cen": (0, (8, 2, 1.5, 2)), "thin": "-", "dim": "-"}[st])
    def line(self, pts, st="vis"):
        q = [self.P(*p) for p in pts]; self.ax.plot([a for a, b in q], [b for a, b in q], **self.style(st))
    def poly(self, pts, st="vis", fill=None, hatch=None):
        q = [self.P(*p) for p in pts]
        self.ax.add_patch(Polygon(q, closed=True, fill=fill is not None or hatch is not None, facecolor=fill or "none",
                                  edgecolor="k", lw=LW[st], ls=self.style(st)["ls"], hatch=hatch))
    def rect(self, u0, v0, u1, v1, st="vis", **kw):
        self.poly([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], st, **kw)
    def circle(self, cu, cv, r, st="vis", fill=None):
        x, y = self.P(cu, cv)
        self.ax.add_patch(Circle((x, y), r * self.s, fill=fill is not None, facecolor=fill or "none", edgecolor="k", lw=LW[st], ls=self.style(st)["ls"]))
    def arc(self, cu, cv, r, a0, a1, st="vis"):
        x, y = self.P(cu, cv)
        self.ax.add_patch(Arc((x, y), 2 * r * self.s, 2 * r * self.s, theta1=a0, theta2=a1, lw=LW[st], ls=self.style(st)["ls"]))
    def cross(self, cu, cv, r):
        self.line([(cu - r, cv), (cu + r, cv)], "cen"); self.line([(cu, cv - r), (cu, cv + r)], "cen")
    def _arrow(self, a, b):
        self.ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="<|-|>", lw=0.35, color="k", mutation_scale=5, shrinkA=0, shrinkB=0))
    def dh(self, u0, u1, v, off, text=None, vref0=None, vref1=None, size=6.5):
        """Horizontal dimension between u0 and u1; feature points at height v (or vref0/vref1); dim line offset in sheet mm."""
        a0 = self.P(u0, vref0 if vref0 is not None else v); a1 = self.P(u1, vref1 if vref1 is not None else v)
        y = self.P(0, v)[1] + off
        for a in (a0, a1): self.ax.plot([a[0], a[0]], [a[1] + (1 if off > 0 else -1), y + (1.5 if off > 0 else -1.5)], "k", lw=0.25)
        self._arrow((a0[0], y), (a1[0], y))
        txt = text if text is not None else fmt(abs(u1 - u0))
        self.sh.t((a0[0] + a1[0]) / 2, y + 0.6, txt, size, ha="center")
    def dv(self, v0, v1, u, off, text=None, uref0=None, uref1=None, size=6.5):
        a0 = self.P(uref0 if uref0 is not None else u, v0); a1 = self.P(uref1 if uref1 is not None else u, v1)
        x = self.P(u, 0)[0] + off
        for a in (a0, a1): self.ax.plot([a[0] + (1 if off > 0 else -1), x + (1.5 if off > 0 else -1.5)], [a[1], a[1]], "k", lw=0.25)
        self._arrow((x, a0[1]), (x, a1[1]))
        txt = text if text is not None else fmt(abs(v1 - v0))
        self.sh.t(x - 0.8, (a0[1] + a1[1]) / 2, txt, size, ha="center", va="bottom" if True else "center", rot=90)
    def lead(self, u, v, dx, dy, text, size=6.5):
        a = self.P(u, v); b = (a[0] + dx, a[1] + dy)
        self.ax.annotate("", xy=a, xytext=b, arrowprops=dict(arrowstyle="-|>", lw=0.3, color="k", mutation_scale=5, shrinkA=0, shrinkB=0))
        self.ax.plot([b[0], b[0] + (12 if dx >= 0 else -12)], [b[1], b[1]], "k", lw=0.3)
        self.sh.t(b[0] + (0.5 if dx >= 0 else -0.5), b[1] + 0.5, text, size, ha="left" if dx >= 0 else "right")

    def lead_to(self, u, v, x, y, text, size=6.5, right=True):
        a = self.P(u, v)
        self.ax.annotate("", xy=a, xytext=(x, y), arrowprops=dict(arrowstyle="-|>", lw=0.3, color="k", mutation_scale=5, shrinkA=0, shrinkB=0))
        self.ax.plot([x, x + (3 if right else -3)], [y, y], "k", lw=0.3)
        self.sh.t(x + (3.5 if right else -3.5), y - 1.2, text, size, ha="left" if right else "right")

def fmt(x):
    s = ("%.2f" % x).rstrip("0").rstrip("."); return s

def rot(p, a):
    c, s = math.cos(a), math.sin(a); return (p[0] * c - p[1] * s, p[0] * s + p[1] * c)
def azd(az):
    a = math.radians(az); return (math.sin(a), -math.cos(a))   # front = az 0 = -y

pdf = PdfPages("/tmp/drone/cad/AI_Helper_Drone_v2_Drawings.pdf")

# =============== Sheet 1: general arrangement ===============
sh = Sheet(pdf, 1, "General arrangement", "Assembly (flight and folded)", "-", "", "1:3.33",
           ["Front = az 0 (toward -Y). Arms on the diagonals (45/135/225/315 deg).",
            "Prop guard rings, landing stands and props shown in flight. Folded view: guards and stands removed."])
s = 0.3
top = View(sh, 110, 200, s, "TOP VIEW (flight)", 110, 273)
top.circle(0, 0, 100)
for az in (45, 135, 225, 315):
    d = azd(az); n = (-d[1], d[0])
    def ap(r, t): return (d[0] * r + n[0] * t, d[1] * r + n[1] * t)
    top.poly([ap(70, -7), ap(160, -7), ap(160, 7), ap(70, 7)])
    top.poly([ap(40, -7), ap(70, -7), ap(70, 7), ap(40, 7)], "hid")
    m = ap(160, 0); top.circle(*m, 14); top.circle(*m, 63.5, "hid"); top.circle(*m, 70.2); top.circle(*m, 68.0, "thin")
    top.poly([ap(72, -8.9), ap(94, -8.9), ap(94, 8.9), ap(72, 8.9)], "thin")
for sx in (-100, 100): top.rect(sx - 4.5, -114, sx + 4.5, 114, "thin")
top.cross(0, 0, 110)
top.dh(-113.14, 113.14, -113.14, -12, "226.3 motor to motor")
top.dh(-183.3, 183.3, 0, -0.0 + 0, None) if False else None
top.dv(-113.14, 113.14, 113.14, 20, "226.3")
front = View(sh, 110, 92, s, "FRONT VIEW (flight)", 110, 126)
front.circle(0, 0, 100); front.line([(-100, 0), (100, 0)], "thin")
for sx in (-1, 1):
    front.rect(sx * 50, 15, sx * 120, 27); front.rect(sx * 113.1 - 14, 27, sx * 113.1 + 14, 46)
    front.line([(sx * 113.1 - 63.5, 52.5), (sx * 113.1 + 63.5, 52.5)], "thin")
    front.rect(sx * 113.1 - 70.2, 47, sx * 113.1 + 70.2, 55, "thin")
    front.line([(sx * 83.4, 14), (sx * 100, -146)]); front.circle(sx * 100, -146, 4.5)
front.rect(-29, 42.3 - 21.7, 29, 42.3 + 21.7, "vis"); front.circle(0, -124, 16); front.rect(-21.5, -108, 21.5, -105)
front.line([(-200, -150.5), (200, -150.5)], "thin")
front.dh(-100, 100, -150.5, -5, "Ø200 shell", vref0=0, vref1=0)
front.dh(-183.3, 183.3, 55, 12, "366.6 over prop guards")
front.dv(-150.5, 100, -183, -6, "250.5 floor to top", uref0=-100, uref1=0)
front.dv(15, 27, 120, 10, "12")
front.dv(0, 15, 120, 18, "15")
fold = View(sh, 310, 190, s, "FRONT VIEW (folded / stowed)", 310, 230)
fold.circle(0, 0, 100); fold.line([(-100, 0), (100, 0)], "thin")
for sx in (-1, 1):
    k = 0.7071
    fold.rect(sx * 50, 15, sx * 77.5 * k, 27)
    fold.rect(sx * 77.5 * k, -56.5, sx * 89.5 * k, 26)
    fold.rect(sx * 89.5 * k, -70.5, sx * 108.5 * k, -42.5)
    fold.line([(sx * 115 * k, 7), (sx * 115 * k, -66.5)], "thin")
fold.circle(0, -124, 16)
fold.dv(-71.5, 100, 100, 10, "171.5 (+ camera)")
sh.t(255, 120, "Folded arm package sits in the side pocket:", 7, bold=True)
for i, s_ in enumerate(["outer arm swings 90 deg down about the M3 hinge bolt",
                         "motor + folded blades stand ~25 mm proud of the shell",
                         "folded footprint fits inside a Ø230 circle (top view)",
                         "hinge 83 mm from centre, 20.5 mm above the seam"]):
    sh.t(257, 114 - 5 * i, "- " + s_, 6.5)
sh.save()

# =============== Sheet 2: inner arm ===============
sh = Sheet(pdf, 2, "Arm inner (fixed, hinge fork)", "P07A", "PETG / PLA+", "4", "2:1",
           ["Print on its side (fork cheeks vertical). 6 perimeters, 40% infill.", "Long edges R1."])
s = 2.0
t2 = View(sh, 60, 200, s, "TOP VIEW", 110, 240)
t2.rect(0, -7, 37.2, 7)
for sy in (1, -1):
    y0, y1 = sorted((sy * 3.6, sy * 7)); t2.rect(37.0, y0, 48.5, y1)
t2.line([(37.2, -3.6), (37.2, 3.6)])
for u in (8, 20): t2.circle(u, 0, 1.7); t2.cross(u, 0, 3)
t2.line([(43, -9), (43, 9)], "cen"); t2.line([(41.4, -7), (41.4, 7)], "hid"); t2.line([(44.6, -7), (44.6, 7)], "hid")
t2.line([(-3, 0), (52, 0)], "cen")
t2.dh(0, 48.5, 7, 14, "48.5"); t2.dh(0, 8, 7, 6); t2.dh(0, 20, 7, 10); t2.dh(0, 43, -7, -10, "43 to pivot")
t2.dv(-7, 7, 0, -10, "14"); t2.dv(-3.6, 3.6, 48.5, 12, "7.2 slot"); t2.dv(3.6, 7, 48.5, 22, "3.4")
t2.lead(8, 0, -8, 14, "2x Ø3.4 thru (M3 to Deck 1)")
s2 = View(sh, 60, 110, s, "SIDE VIEW", 110, 150)
s2.rect(0, 0, 37.2, 12)
s2.poly([(37.0, 0), (43, 0)] + [(43 + 5.5 * math.cos(math.radians(a)), 5.5 + 5.5 * math.sin(math.radians(a))) for a in range(-90, 1, 10)] + [(48.5, 12), (37.0, 12)])
s2.circle(43, 5.5, 1.6); s2.cross(43, 5.5, 7)
for u in (8, 20): s2.line([(u - 1.7, 0), (u - 1.7, 12)], "hid"); s2.line([(u + 1.7, 0), (u + 1.7, 12)], "hid")
s2.line([(37.2, 0), (37.2, 12)], "hid")
s2.dv(0, 12, 0, -10, "12"); s2.dv(0, 5.5, 48.5, 10, "5.5"); s2.dh(43, 48.5, 0, -10, "R5.5")
s2.lead(43, 5.5, 22, 16, "Ø3.2 pivot (M3 x 18 bolt + nyloc)")
s2.lead(37.2, 9, 14, 26, "fork slot end = hinge STOP face")
e2 = View(sh, 300, 200, s * 1.5, "END VIEW (fork)", 300, 252)
e2.rect(-7, 0, -3.6, 12); e2.rect(3.6, 0, 7, 12); e2.rect(-3.6, 0, 3.6, 12, "hid")
e2.dh(-7, 7, 12, 6, "14"); e2.dh(-3.6, 3.6, 0, -6, "7.2"); e2.dv(0, 12, 7, 8, "12")
sh.save()

# =============== Sheet 3: outer arm ===============
sh = Sheet(pdf, 3, "Arm outer (folding, motor mount)", "P07B", "PETG / PLA+", "4", "1.5:1",
           ["Print bottom-down. 6 perimeters, 40% infill. Long edges R1.",
            "Datum u = 0 at the hinge pivot. Slide sleeve P18 on from the hinge end BEFORE bolting."])
s = 1.5
t3 = View(sh, 95, 205, s, "TOP VIEW", 165, 255)
t3.poly([(-5.6, -3.4), (6.3, -3.4), (6.3, -7), (77, -7), (77, 7), (6.3, 7), (6.3, 3.4), (-5.6, 3.4)])
t3.circle(77, 0, 15); t3.circle(77, 0, 4.25)
for a in (-8, 8):
    for b in (-8, 8): t3.circle(77 + a, b, 1.6)
t3.circle(63, 0, 2.5); t3.circle(8, 0, 1.8); t3.circle(8, 0, 0.9, "thin"); t3.circle(32, 0, 1.8); t3.circle(32, 0, 0.9, "thin")
t3.line([(0, -9), (0, 9)], "cen"); t3.line([(-8, 0), (96, 0)], "cen"); t3.cross(77, 0, 18)
t3.dh(-5.6, 92, 15, 10, "97.6 overall"); t3.dh(0, 77, -7, -8, "77 pivot to motor"); t3.dh(0, 8, 7, 4, "8"); t3.dh(8, 32, 7, 4, "24 travel")
t3.dv(-8, 8, 85, 30, "16 x 16 M3"); t3.dv(-3.4, 3.4, -5.6, -8, "6.8 tongue"); t3.dv(-7, 7, 20, 14, "14")
t3.lead(77, 4.25, 20, 22, "Ø8.5 motor shaft clearance")
t3.lead(85, 8, 12, 10, "4x Ø3.2 motor screws")
t3.lead(63, 0, 6, -24, "Ø5 zip-tie hole")
t3.lead(32, 0, 8, -32, "2x detent dimple Ø3.6 > Ø1.8 x 1 deep (locked u=8 / parked u=32)")
s3 = View(sh, 95, 105, s, "SIDE VIEW", 165, 155)
prof = [(-5.6, 12), (-5.6, 5.5)] + [(5.5 * math.cos(math.radians(a)), 5.5 + 5.5 * math.sin(math.radians(a))) for a in range(180, 271, 10)] + [(77 - 7, 0), (77 + 7, 0), (77 + 15, 8), (77 + 15, 12)]
s3.poly(prof)
s3.circle(0, 5.5, 1.65); s3.cross(0, 5.5, 7)
s3.rect(77 - 14, 12, 77 + 14, 31, "thin"); sh.t(*s3.P(77, 20), "motor (ref)", 6, ha="center")
s3.line([(9, 3), (67, 3)], "hid")
s3.dv(0, 12, -5.6, -10, "12"); s3.dv(0, 5.5, -5.6, -18, "5.5"); s3.dv(5.5, 12, 0, -6, "6.5")
s3.dh(-5.6, 0, 12, 6, "5.6 stop")
s3.lead(-5.6, 9, -20, 22, "stop block: 0.2 gap to fork slot end")
s3.lead(30, 3, 6, -18, "wire groove 8 wide x 3 deep, underside")
s3.lead(77 + 15, 10, 8, 10, "pad Ø30 x 4, cone Ø14 > Ø30")
s3.lead(0, 5.5, 14, 22, "Ø3.3 pivot (turns on bolt)")
sh.save()

# =============== Sheet 4: lock sleeve ===============
sh = Sheet(pdf, 4, "Arm lock sleeve (snap detent)", "P18", "PETG", "4", "3:1",
           ["Print standing on its end (bore vertical), 100% infill.",
            "Bore fits the 14 x 12 arm with 0.3 mm clearance. Snap tab flexes ~0.4 mm."])
s = 3.0
e4 = View(sh, 75, 185, s, "END VIEW (from hinge end)", 75, 262)
e4.rect(-8.9, 0, 8.9, 18.3); e4.rect(-7.3, 4.1, 7.3, 16.7); e4.rect(-3.6, 1.6, 3.6, 4.1)
e4.rect(-8.9, 6.7, -7.3, 13.1, "thin"); e4.rect(7.3, 6.7, 8.9, 13.1, "thin")
e4.dh(-8.9, 8.9, 18.3, 8, "17.8"); e4.dh(-7.3, 7.3, 16.7, 3, "14.6 bore"); e4.dh(-3.6, 3.6, 0, -6, "7.2 wire channel")
e4.dv(0, 18.3, -8.9, -10, "18.3"); e4.dv(4.1, 16.7, 8.9, 8, "12.6 bore"); e4.dv(1.6, 4.1, 8.9, 18, "2.5"); e4.dv(16.7, 18.3, -8.9, -18, "1.6")
e4.dv(6.7, 13.1, 8.9, 28, "6.4 side slot")
sd4 = View(sh, 190, 185, s, "SIDE VIEW", 223, 262)
sd4.rect(0, 0, 22, 18.3)
sd4.poly([(0, 6.7), (11, 6.7)] + [(11 + 3.2 * math.cos(math.radians(a)), 9.9 + 3.2 * math.sin(math.radians(a))) for a in range(-90, 91, 15)] + [(11, 13.1), (0, 13.1)], "vis")
sd4.line([(0, 4.1), (22, 4.1)], "hid"); sd4.line([(0, 16.7), (22, 16.7)], "hid")
sd4.dh(0, 22, 18.3, 8, "22"); sd4.dh(0, 11, 6.7, -8, "11 to bolt centre"); sd4.dv(6.7, 13.1, 22, 8, "6.4")
sd4.lead(14.2, 9.9, 14, 18, "slot end R3.2 locates on bolt head / nut")
tp4 = View(sh, 190, 95, s, "TOP VIEW (snap tab)", 223, 160)
tp4.rect(0, -8.9, 22, 8.9)
tp4.poly([(12, 3), (20, 3), (20, -3), (12, -3)], "thin")
tp4.poly([(12, 3), (20.8, 3), (20.8, 3.8), (12, 3.8)], "vis", fill="#cccccc"); tp4.poly([(12, -3.8), (20.8, -3.8), (20.8, -3), (12, -3)], "vis", fill="#cccccc")
tp4.poly([(20, -3.8), (20.8, -3.8), (20.8, 3.8), (20, 3.8)], "vis", fill="#cccccc")
tp4.circle(19, 0, 1.5, "hid")
tp4.dh(12, 20, 8.9, 6, "8 tab"); tp4.dv(-3, 3, 22, 8, "6"); tp4.dh(0, 12, -8.9, -6, "12")
tp4.lead(20.4, 3.4, 10, 14, "U-slot 0.8 wide (cut through)")
tp4.lead(19, 0, -16, -18, "bump under tab: Ø3 > Ø1.4, 0.7 high")
sh.t(30, 120, "Positions on the arm (u from pivot):", 7.5, bold=True)
for i, s_ in enumerate(["LOCKED: sleeve centred on the pivot, spans -11 .. +11; bump in dimple at u = 8",
                         "PARKED: slid 24 mm toward the motor, spans +13 .. +35; bump in dimple at u = 32",
                         "Slide on from the hinge end before fitting the bolt (cannot pass the motor pad)",
                         "Motor wires run through the 7.2 x 2.5 channel in the bottom wall"]):
    sh.t(32, 113 - 6 * i, "- " + s_, 6.8)
sh.save()

# =============== Sheet 5: hinge detail ===============
sh = Sheet(pdf, 5, "Arm hinge detail (flight and folded)", "P07A + P07B + P18 + H07", "-", "4 sets", "1.6:1",
           ["Fold is one-way: only DOWN. Thrust and landing loads push the outer arm UP into the stop.",
            "H07 = M3 x 18 bolt + M3 nylon-lock nut. Tighten to light friction, no side play."])
s = 1.6
def hinge_view(v, ang, sleeve_off, title):
    sh.t(v.ox - 60, v.oy + 45, title, 7.5, bold=True)
    v.rect(-43, 0, -5.8, 12); v.poly([(-5.8, 0), (0, 0)] + [(5.5 * math.cos(math.radians(a)), 5.5 + 5.5 * math.sin(math.radians(a))) for a in range(-90, 1, 10)] + [(5.5, 12), (-5.8, 12)], "hid")
    a = math.radians(-ang)
    def R(p):
        x, y = p[0], p[1] - 5.5; c, s_ = math.cos(a), math.sin(a); return (x * c - y * s_, x * s_ + y * c + 5.5)
    prof = [(-5.6, 12), (-5.6, 5.5)] + [(5.5 * math.cos(math.radians(t)), 5.5 + 5.5 * math.sin(math.radians(t))) for t in range(180, 271, 10)] + [(45, 0), (45, 12)]
    v.poly([R(p) for p in prof], "vis", fill="#e8e8e8")
    so = sleeve_off
    v.poly([R(p) for p in [(-11 + so, -4.1), (11 + so, -4.1), (11 + so, 14.2), (-11 + so, 14.2)]], "vis", fill=None)
    v.circle(0, 5.5, 1.6, fill="#888888"); v.cross(0, 5.5, 8)
hv1 = View(sh, 90, 215, s); hinge_view(hv1, 0, 0, "FLIGHT - LOCKED (sleeve over joint)")
hv1.lead(-5.7, 10, -6, 22, "stop face, 0.2 gap"); hv1.lead(30, 12, 10, 18, "thrust pushes arm UP into stop")
hv1.dh(-11, 11, 14.2, 6, "sleeve 22"); hv1.dh(-43, 0, 0, -8, "inner arm (fixed to Deck 1)")
hv2 = View(sh, 300, 215, s); hinge_view(hv2, 0, 24, "UNLOCKED (sleeve slid 24 out)")
hv2.dh(0, 24, 14.2, 6, "24")
hv3 = View(sh, 90, 125, s); hinge_view(hv3, 45, 24, "FOLDING 45 deg")
hv4 = View(sh, 300, 140, s); hinge_view(hv4, 90, 24, "FOLDED 90 deg (stowed in pocket)")
sh.save()

# =============== Sheet 6: deck 1 ===============
def deck_outline(R, notch_r, half):
    pts = []
    rr = math.sqrt(R * R - half * half); da = math.degrees(math.atan2(half, rr))
    for k, az in enumerate((45, 135, 225, 315)):
        nxt = (45, 135, 225, 315)[(k + 1) % 4] + (360 if k == 3 else 0)
        for a in np.linspace(az + da, nxt - da, 40):
            d = azd(a); pts.append((d[0] * R, d[1] * R))
        d = azd(nxt); n = (-d[1], d[0])
        for (r, t) in ((rr, -half), (notch_r, -half), (notch_r, half), (rr, half)):
            pts.append((d[0] * r + n[0] * t, d[1] * r + n[1] * t))
    return pts
def pol(rho, az): d = azd(az); return (d[0] * rho, d[1] * rho)
sh = Sheet(pdf, 6, "Deck 1 - flight deck", "P05", "PLA+", "1", "1:1",
           ["Thickness 3. Print flat, 4 perimeters, 30% infill.",
            "Front (az 0) toward the bottom of the sheet. Notches on the diagonals clear the arm pockets."])
v6 = View(sh, 120, 160, 1.0, "TOP VIEW", 120, 262)
v6.poly(deck_outline(78, 66, 24.5)); v6.cross(0, 0, 85)
for sx in (-15.25, 15.25):
    for sy in (-15.25, 15.25): v6.circle(sx, sy, 1.7)
for az in (0, 90, 180, 270):
    for rho in (59.4, 70): v6.circle(*pol(rho, az), 1.7)
    v6.circle(*pol(40, az), 5)
for az in (45, 135, 225, 315):
    for rho in (48, 60): v6.circle(*pol(rho, az), 1.7)
    d = azd(az); v6.line([(d[0] * 30, d[1] * 30), (d[0] * 85, d[1] * 85)], "cen")
for k in range(8): v6.circle(*pol(38, 22.5 + 45 * k), 8)
for a in [90 * k + s_ for k in range(4) for s_ in (-15, 15)]:
    for rho in (69.5, 74.5):
        d = azd(a); n = (-d[1], d[0]); c = pol(rho, a)
        v6.poly([(c[0] + d[0] * dr + n[0] * dt, c[1] + d[1] * dr + n[1] * dt) for dr, dt in ((-1, -2), (1, -2), (1, 2), (-1, 2))], "thin")
v6.dh(-78, 78, 0, 82, "Ø156"); v6.dh(-15.25, 15.25, -15.25, -12, "30.5 FC stack")
v6.lead_to(15.25, 15.25, 240, 240, "4x Ø3.4 on 30.5 square (FC/ESC stack)")
v6.lead_to(*pol(59.4, 90), 240, 228, "4x Ø3.4 at R59.4 (hub-board standoffs)")
v6.lead_to(*pol(70, 90), 240, 216, "4x Ø3.4 at R70 (deck standoffs)")
v6.lead_to(*pol(60, 135), 240, 204, "8x Ø3.4 at R48 / R60 on diagonals (inner arms)")
v6.lead_to(*pol(38, 112.5), 240, 192, "8x Ø16 at R38 (lightening)")
v6.lead_to(*pol(40, 90), 240, 180, "4x Ø10 at R40 (cable pass)")
v6.lead_to(*pol(74.5, 105), 240, 168, "16x 2 x 4 zip-tie slots, R69.5 / R74.5")
v6.lead_to(*pol(66, 135), 240, 156, "4x notch 49 wide, from R66 (arm pockets)")
sh.save()

# =============== Sheet 7: deck 2 ===============
sh = Sheet(pdf, 7, "Deck 2 - power deck", "P06", "PLA+", "1", "1:1",
           ["Thickness 3. Print flat, 4 perimeters, 30% infill.", "Battery strapped through the four 22 x 3 slots."])
v7 = View(sh, 120, 155, 1.0, "TOP VIEW", 120, 262)
v7.poly(deck_outline(90, 66, 24.5)); v7.cross(0, 0, 95)
for az in (0, 90, 180, 270):
    for rho in (85, 70): v7.circle(*pol(rho, az), 1.7)
for sx in (-18, 18):
    for sy in (-20.5, 20.5): v7.rect(sx - 11, sy - 1.5, sx + 11, sy + 1.5)
for sx in (-29, 29):
    for sy in (-53.5, -30.5): v7.circle(sx, sy, 1.35)
for (x, y, r) in ((-46, -12, 6), (52, -30, 9), (25, -70, 6), (-55, 35, 8), (55, 35, 8)): v7.circle(x, y, r)
v7.rect(-36, -17.5, 36, 17.5, "hid"); sh.t(*v7.P(0, 0), "battery 72 x 35 (ref)", 6, ha="center")
for a in [90 * k + s_ for k in range(4) for s_ in (-15, 15)]:
    for rho in (77.5, 82.5):
        d = azd(a); n = (-d[1], d[0]); c = pol(rho, a)
        v7.poly([(c[0] + d[0] * dr + n[0] * dt, c[1] + d[1] * dr + n[1] * dt) for dr, dt in ((-1, -2), (1, -2), (1, 2), (-1, 2))], "thin")
v7.dh(-90, 90, 0, 95, "Ø180"); v7.dh(-29, 29, -53.5, -14, "58"); v7.dv(-53.5, -30.5, 29, 14, "23")
v7.dh(-29, -7, 20.5, 22, "22 slot"); v7.dv(-20.5, 20.5, -29, -14, "41")
v7.lead_to(29, -30.5, 245, 150, "4x Ø2.7 (M2.5, compute board 58 x 23)")
v7.lead_to(*pol(85, 90), 245, 230, "4x Ø3.4 at R85 (to ledge inserts)")
v7.lead_to(*pol(70, 90), 245, 218, "4x Ø3.4 at R70 (standoffs to Deck 1)")
v7.lead_to(52, -30, 245, 138, "Ø18 / Ø12 / Ø16 cable pass-throughs")
sh.save()

# =============== Sheet 8: hatches ===============
sh = Sheet(pdf, 8, "Upper and lower hatches", "P01 / P02", "PLA+", "1 + 1", "1:1.25",
           ["Hollow hemispheres R100, wall 1.8. Print rim-down. Upper: 4 walls, 15% gyroid.",
            "Feature positions as azimuth (0 = front, clockwise from above) and elevation above the seam."])
s = 0.8
v8 = View(sh, 120, 150, s, "SECTION THROUGH ARM POCKETS (az 45 - 225)", 120, 262)
zb_o = -math.sqrt(100 ** 2 - 70 ** 2); zb_i = -math.sqrt(98.2 ** 2 - 68.2 ** 2)
for sx in (1, -1):
    o = [(100 * math.cos(math.radians(a)), 100 * math.sin(math.radians(a))) for a in np.linspace(-90, math.degrees(math.asin(zb_o / 100)), 30)]
    o += [(70, zb_o), (70, 54)] + [(100 * math.cos(math.radians(a)), 100 * math.sin(math.radians(a))) for a in np.linspace(math.degrees(math.asin(0.54)), 90, 30)]
    i_ = [(98.2 * math.cos(math.radians(a)), 98.2 * math.sin(math.radians(a))) for a in np.linspace(-90, math.degrees(math.asin(zb_i / 98.2)), 30)]
    i_ += [(68.2, zb_i), (68.2, 55.8)] + [(98.2 * math.cos(math.radians(a)), 98.2 * math.sin(math.radians(a))) for a in np.linspace(math.degrees(math.asin(55.8 / 98.2)), 90, 30)]
    v8.poly([(sx * x, y) for x, y in o] + [(sx * x, y) for x, y in reversed(i_)], "vis", fill="#d9d9d9")
    v8.rect(sx * 40, 15, sx * 70, 27, "hid"); v8.rect(sx * 70, 15, sx * 112, 27, "vis")
    v8.circle(sx * 83, 20.5, 1.6)
v8.line([(-115, 0), (115, 0)], "cen"); v8.line([(0, -110), (0, 110)], "cen")
v8.dh(0, 70, zb_o, -20, "R70 pocket floor", vref0=-100)
v8.dv(zb_o, 54, 70, 42, "pocket z -71.4 .. +54 (125.4)")
v8.dh(-100, 100, 100, 6, "Ø200 outer, wall 1.8")
v8.lead(83, 20.5, -30, 70, "arm hinge pivot R83, 20.5 above seam")
sh.t(225, 245, "Feature table", 8, bold=True)
rows = [("Feature", "Half", "Az / El (deg)", "Size"),
        ("Screen window / pocket", "P01", "0 / 25", "40 x 30 flared 45; pocket 50.8 x 40.8 x 3.5"),
        ("ToF windows (x4)", "P01", "-90, 90, 180 / 16; top 90", "14 x 9 flared; pocket 23.6 x 13.4 x 1.6"),
        ("ToF windows (x2)", "P02", "-18, 18 / -8", "same as above"),
        ("Arm pockets (x4)", "both", "45, 135, 225, 315", "42 wide, floor R70, z -71..54"),
        ("Arm slots (x4)", "P01", "diagonals", "15 wide, open bottom, R7.5 top"),
        ("Dowels Ø3.5 x 4 / holes Ø3.8", "P02 / P01", "75, 195, 285 at R94.3", "0.3 clearance, 45 deg chamfer"),
        ("Lock A pad / knuckles", "P01 / P02", "0, 180", "pad 13 x 8; pin Ø1.85 at 14 below seam"),
        ("Lock B catch / knuckles", "P01 / P02", "90, 270", "catch 16 wide; pin at 9 below seam"),
        ("Exhaust vents (16)", "P01", "11.25 + 22.5k / 60", "3.2 x 12 slots"),
        ("Intake vents (16)", "P02", "11.25 + 22.5k / -52", "3.2 x 12 slots"),
        ("Camera hole", "P02", "bottom", "Ø40, 4x Ø2.9 on PCD 54"),
        ("USB-C panel", "P02", "0 / -28", "13 x 7, 2x Ø1.8 at 20 c/c"),
        ("Power switch", "P02", "200 / -10", "Ø12.2"),
        ("XT60 socket", "P02", "160 / -10", "16.6 x 8.6, 2x Ø3.2 at 25 c/c"),
        ("Deck ledges (x4)", "P02", "0, 90, 180, 270", "14 wide, M3 insert Ø4.2")]
cw = [52, 18, 45, 70]; y = 238
for r_i, r in enumerate(rows):
    x = 225
    for c, w in zip(r, cw):
        sh.t(x + 1, y, c, 6.3 if r_i else 6.5, bold=(r_i == 0)); x += w
    sh.ax.plot([225, 225 + sum(cw)], [y - 1.5, y - 1.5], "k", lw=0.2); y -= 7.5
sh.save()

# =============== Sheet 9: locks ===============
sh = Sheet(pdf, 9, "Lock A magnetic tab and Lock B flip-clip lever", "P03 / P04", "PETG", "2 + 2", "4:1",
           ["Both parts are curved to the sphere (inner face R101.75 / R102.4). Views show them flattened.",
            "Pins: 1.75 mm filament, 13 mm (A) and 17.4 mm (B). Snap fingers on P01 hold both shut."])
s = 4.0
a9 = View(sh, 90, 140, s, "P03 LOCK A TAB - FRONT", 90, 250)
a9.rect(-6.5, -10.6, 6.5, 7); a9.rect(-3.15, -14, 3.15, -10.6); a9.rect(-3.15, -16.8, 3.15, -11.2, "hid")
a9.circle(0, 3.5, 3.2, "hid"); a9.rect(-6.5, 5, 6.5, 7, "thin"); a9.cross(0, -14, 5)
a9.dh(-6.5, 6.5, 7, 8, "13"); a9.dv(-10.6, 7, 6.5, 8, "17.6"); a9.dv(-14, 3.5, -6.5, -10, "17.5 pivot to magnet")
a9.dh(-3.15, 3.15, -16.8, -6, "6.3 knuckle")
a9.lead(0, 3.5, 22, 10, "magnet pocket Ø6.4 x 2.5 (6 x 2 magnet)")
a9.lead(0, -14, 22, -10, "pivot Ø2.1 (filament pin Ø1.75)")
a9.lead(4, 6, 16, 22, "finger lip 13 x 2, 1.2 proud")
sd9 = View(sh, 170, 140, s, "SIDE", 170, 250)
sd9.rect(0, -10.6, 3, 7); sd9.rect(0.4, -14, 2.6, -10.6); sd9.circle(1.5, -14, 2.8); sd9.circle(1.5, -14, 1.05); sd9.rect(3, 5, 4, 7)
sd9.dh(0, 3, -10.6, -10, "3")
b9 = View(sh, 285, 140, s, "P04 LOCK B LEVER - FRONT", 285, 250)
b9.rect(-7.5, -5.5, 7.5, 13.4); b9.rect(-4.5, -9, 4.5, -5.3); b9.rect(-4.5, -12, 4.5, -6, "hid"); b9.cross(0, -9, 6)
b9.rect(-7.5, 10.9, 7.5, 13.4, "thin")
b9.dh(-7.5, 7.5, 13.4, 8, "15"); b9.dv(-5.5, 13.4, 7.5, 8, "18.9"); b9.dv(-9, 13.4, -7.5, -10, "22.4 pivot to hook top")
b9.dh(-4.5, 4.5, -12, -6, "9 knuckle")
b9.lead(0, -9, 24, -6, "pivot Ø2.1, knuckle Ø6 x 9")
b9.lead(5, 12, 18, 12, "hook 2.5 tall, reaches 2.05 inward")
sd9b = View(sh, 370, 140, s, "SIDE", 370, 250)
sd9b.rect(0, -5.5, 2.8, 13.4); sd9b.rect(-2.05, 10.9, 0.3, 13.4); sd9b.rect(2.6, 11.4, 4.8, 13.4); sd9b.circle(1.4, -9, 3); sd9b.circle(1.4, -9, 1.05)
sd9b.dh(0, 2.8, -5.5, -12, "2.8")
sh.save()

# =============== Sheet 10: small parts ===============
sh = Sheet(pdf, 10, "Holders, retainers and camera parts", "P10, P11, P13-P16", "PLA+ / PETG", "", "1:1",
           ["Retainers fix with M2 x 6 self-tapping screws. Camera clamp uses M2.5 screws + nuts."])
v = View(sh, 60, 225, 1.0, "P10 SCREEN RETAINER (2 thick)", 60, 266)
v.rect(-31, -26, 31, 26); v.circle(-27.9, 0, 1.2); v.circle(27.9, 0, 1.2); v.rect(-10, -24, 10, -20)
v.dh(-31, 31, 26, 4, "62"); v.dv(-26, 26, 31, 6, "52"); v.dh(-27.9, 27.9, 0, -32, "55.8 (2x Ø2.4)")
v = View(sh, 170, 240, 1.5, "P11 ToF RETAINER (1.6 thick, x6)", 170, 262)
v.rect(-17.5, -6, 17.5, 6); v.circle(-14.8, 0, 1.2); v.circle(14.8, 0, 1.2); v.rect(-5, -2, 5, 2)
v.dh(-17.5, 17.5, 6, 4, "35"); v.dv(-6, 6, 17.5, 6, "12"); v.dh(-14.8, 14.8, -6, -6, "29.6 (2x Ø2.4)"); v.lead(0, 2, 18, 10, "cable slot 10 x 4")
v = View(sh, 300, 240, 1.2, "P15 YAW SERVO BRACKET (2.5 thick)", 300, 262)
v.rect(-31, -8, 31, 8); v.rect(-11.7, -6.3, 11.7, 6.3); v.circle(-13.75, 0, 1.0); v.circle(13.75, 0, 1.0); v.circle(-27, 0, 1.45); v.circle(27, 0, 1.45)
v.dh(-31, 31, 8, 4, "62"); v.dv(-8, 8, 31, 6, "16"); v.dh(-11.7, 11.7, -8, -6, "23.4 servo cut-out"); v.dh(-27, 27, -8, -14, "54 (2x Ø2.9)")
v = View(sh, 80, 135, 1.0, "P13 / P14 CAMERA FLANGE + RING", 80, 180)
v.circle(0, 0, 34); v.circle(0, 0, 20.4)
for a in (0, 90, 180, 270): v.circle(27 * math.cos(math.radians(a)), 27 * math.sin(math.radians(a)), 1.45)
v.cross(0, 0, 38); v.circle(0, 0, 27, "cen")
v.dh(-34, 34, 0, 38, "Ø68"); v.dh(-20.4, 20.4, 0, -40, "Ø40.8"); v.lead(27, 0, 18, 12, "4x Ø2.9 on PCD 54")
sh.t(40, 90, "Both curved to the shell: flange 4 thick outside, ring 4 thick inside.", 6.5)
v = View(sh, 230, 120, 1.5, "P16 CAMERA YOKE - FRONT", 230, 165)
v.rect(-21.5, -3, 21.5, 0); v.rect(-21, -27, -18, -3); v.rect(18, -27, 21, -3); v.rect(-10, 0, 10, 1.5, "thin")
v.circle(-19.5, -19, 1.1); v.circle(19.5, -19, 1.1); v.line([(-25, -19), (25, -19)], "cen")
v.dh(-21.5, 21.5, 0, 12, "43"); v.dv(-27, 0, 21.5, 8, "27"); v.dv(-19, 0, -21.5, -8, "19 to ball axis")
v.lead(-19.5, -19, -18, -12, "Ø2.2 ball pivot (M2)"); v.lead(0, 1.5, 22, 18, "hub Ø20, Ø7 horn hole")
sh.save()

# =============== Sheet 11: hardware and fits ===============
sh = Sheet(pdf, 11, "Hardware, holes and fits", "All", "-", "", "-", [])
rows = [("Item", "Qty", "Hole in model", "Where"),
        ("M3 x 18 bolt + M3 nylon-lock nut", "4", "Ø3.2 fork / Ø3.3 tongue", "Arm hinges (P07A/P07B)"),
        ("M3 x 20 screw + nylon-lock nut", "8", "Ø3.4", "Inner arms to Deck 1"),
        ("M3 x 8 screw", "16", "Ø3.2", "Motors to outer-arm pads (16 x 16)"),
        ("M3 heat-set insert 4.2 OD x 5", "4", "Ø4.2", "Deck ledges in P02"),
        ("M3 x 8 screw", "4", "Ø3.4", "Deck 2 into ledge inserts"),
        ("M3 x 40 F-F standoff + 8x M3 x 6", "4", "Ø3.4", "Deck 2 to Deck 1 (R70)"),
        ("M3 x 25 M-F standoff + nut + screw", "4", "Ø3.4", "Deck 1 to PCB-A (R59.4)"),
        ("FC/ESC stack M3", "4", "Ø3.4 on 30.5 sq", "Deck 1 centre"),
        ("M2 x 6 self-tapping", "14", "Ø1.8", "Screen + ToF retainers"),
        ("M2.5 x 12 / x 16 + nuts", "2 + 2", "Ø2.9", "Camera flange, ring, servo bracket"),
        ("M2.5 standoffs", "4", "Ø2.7", "Compute board on Deck 2"),
        ("M2 x 8 + nylon-lock nut (optional)", "8", "Ø2.2", "Printed prop hubs only"),
        ("1.75 mm filament pin, 13 / 17.4 long", "2 / 2", "Ø1.85 knuckle / Ø2.1 part", "Lock A / Lock B hinges"),
        ("Magnet 6 x 2 N35", "4", "Ø6.4 x 2.5", "Lock A tab + receiver"),
        ("20 mm hook-and-loop strap", "2", "22 x 3 slots", "Battery on Deck 2")]
cw = [85, 18, 55, 80]; y = 265; x0 = 30
sh.t(x0, 275, "Hardware schedule", 9, bold=True)
for r_i, r in enumerate(rows):
    x = x0
    for c, w in zip(r, cw): sh.t(x + 1, y, c, 7, bold=(r_i == 0)); x += w
    sh.ax.plot([x0, x0 + sum(cw)], [y - 2, y - 2], "k", lw=0.2); y -= 8
fits = [("Fit", "Clearance"), ("Hatch dowels Ø3.5 in Ø3.8", "0.3 on dia"), ("Lock A tab in pad / knuckles", "0.35 each side"),
        ("Lock B lever to catch", "0.4"), ("Snap finger nub overlap", "0.4"), ("Sleeve bore on arm", "0.3 each side"),
        ("Tongue in fork", "0.2 each side"), ("Stop block to fork end", "0.2"), ("Outer body to fork cheeks", "0.3"),
        ("Arm in hatch slot", "0.5 each side"), ("Stand / guard clips on arm", "0.2"), ("Screen / ToF pockets", "0.4 / 0.35")]
y = 120; sh.t(x0, 128, "Designed fits", 9, bold=True)
for r_i, r in enumerate(fits):
    sh.t(x0 + 1, y, r[0], 7, bold=(r_i == 0)); sh.t(x0 + 86, y, r[1], 7, bold=(r_i == 0))
    sh.ax.plot([x0, x0 + 130], [y - 2, y - 2], "k", lw=0.2); y -= 7
sh.save()
pdf.close()
print("ok")
