"""The white print on both sides. Called by make-board.py. x and y as seen from the parts side; the front is mirrored, so front(x) turns it round."""
import math, uuid
g, n = [], 0
def uid():
    global n; n += 1; return f'(uuid "{uuid.uuid5(uuid.NAMESPACE_URL, f"badge-print-{n}")}")'
F = lambda v: f"{round(v+O, 4):g}"
front = lambda x: 94-x
def text(s, x, y, size, layer="F.SilkS", w=None, turn=0, just=""):
    j = " ".join(q for q in (just, "mirror" if layer[0] == "B" else "") if q)
    g.append(f'(gr_text "{s}" (at {F(x)} {F(y)} {turn}) (layer "{layer}") {uid()} (effects (font (size {size} {size}) (thickness {w or max(.15, round(size*.15, 3))})){f" (justify {j})" if j else ""}))')
def line(*p, layer="F.SilkS", w=.15):
    for a, b in zip(p, p[1:]): g.append(f'(gr_line (start {F(a[0])} {F(a[1])}) (end {F(b[0])} {F(b[1])}) (stroke (width {w}) (type solid)) (layer "{layer}") {uid()})')
def arc(cx, cy, r, a0, a1, layer="F.SilkS", w=.15):              # angles in degrees, 0 = right, 90 = down
    q = [(cx+r*math.cos(math.radians(a)), cy+r*math.sin(math.radians(a))) for a in (a0, (a0+a1)/2, a1)]
    g.append(f'(gr_arc (start {F(q[0][0])} {F(q[0][1])}) (mid {F(q[1][0])} {F(q[1][1])}) (end {F(q[2][0])} {F(q[2][1])}) (stroke (width {w}) (type solid)) (layer "{layer}") {uid()})')
def solid(*p, layer="F.SilkS"): g.append(f'(gr_poly (pts {" ".join(f"(xy {F(x)} {F(y)})" for x, y in p)}) (stroke (width 0) (type solid)) (fill yes) (layer "{layer}") {uid()})')
def frame(x0, y0, x1, y1, r, layer, w):
    line((x0+r, y0), (x1-r, y0), layer=layer, w=w); line((x1, y0+r), (x1, y1-r), layer=layer, w=w); line((x1-r, y1), (x0+r, y1), layer=layer, w=w); line((x0, y1-r), (x0, y0+r), layer=layer, w=w)
    for cx, cy, a in ((x1-r, y0+r, 270), (x1-r, y1-r, 0), (x0+r, y1-r, 90), (x0+r, y0+r, 180)): arc(cx, cy, r, a, a+90, layer, w)

# ---------- front ----------
B = "B.SilkS"
frame(5.3, 7.0, 65.5, 37.2, .6, B, .25)                          # the bare screen (59.2 x 29.2 mm) goes in here
text("ENGINEER", front(59.1), 45, 6.6, B, 1.15)
line((front(37.6), 50.6), (front(80.6), 50.6), layer=B, w=.3)
text("e-paper  +  NFC  +  Raspberry Pi Pico", front(59.1), 53, 1.5, B, .2)
for fx, d in ((32, 1), (62, -1)): solid((front(fx)+1.1*d, 5.3), (front(fx)-.9*d, 4.3), (front(fx)-.9*d, 6.3), layer=B)   # previous and next page
c = front(12)                                                    # a phone with waves: hold your phone here
frame(c-4.4, 21, c+4.4, 37.6, 1.3, B, .5); line((c-1.2, 35.6), (c+1.2, 35.6), layer=B, w=.45)
for r in (2.6, 4.6, 6.6): arc(c, 19.2, r, 222, 318, B, .55)
text("TAP YOUR", c, 42.2, 1.9, B, .3); text("PHONE HERE", c, 45.2, 1.9, B, .3)
text("OFF", front(31.9), 58, 1.3, B, .2); text("ON", front(42.6), 58, 1.3, B, .2)
text("USB", front(88.6), 47.9, 1.3, B, .2); solid((front(92.4), 47.9), (front(91), 47.1), (front(91), 48.7), layer=B)

# ---------- back ----------
text("PCBWay", 16.2, 2.6, 2.2, w=.35); text("Engineer badge v1, Dec 2026", 16.4, 5.4, .95); text("designed by Claude (AI)", 16.4, 7, .95)
frame(28.5, 7.2, 66.5, 32.5, 1, "F.SilkS", .2)                   # the battery goes in here
text("BATTERY 3.7 V LiPo, 350 mAh", 47.5, 12.5, 1.5, w=.22); text("1. push its plug in   2. tape it down here", 47.5, 15.6, 1.1)
text("screen: Waveshare 2.13 inch V4, bare", 47.5, 20, 1); text("NFC chip: NXP NTAG I2C plus", 47.5, 22, 1)
text("+", 66.9, 45.2, 1.8, w=.3); text("-", 57.4, 45.2, 1.8, w=.3)   # beside the battery plug
text("SCREEN", 4.3, 22.3, 1, turn=90); text("24", 7.5, 14.1, .85); text("1", 7.5, 30.35, .85)
text("ON", 52.5, 54, 1, w=.16); text("OFF", 63.6, 58.9, 1.1, w=.17)
text("prev", 67.2, 2.2, .85, just="left"); text("next", 26.6, 2.2, .85, just="right")
text("NFC antenna: keep metal and the battery away", 82.5, 30, 1.2, turn=90, w=.18)
for i, s in enumerate(("3V3", "BUSY", "RST", "DIN", "CLK", "GND", "DC", "CS")): text(s, 31.85+2.54*i, 30.6, .8, turn=90)
