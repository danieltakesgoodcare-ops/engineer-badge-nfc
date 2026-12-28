"""How the finished badge will look: KiCad's picture of the bare board, with the screen, the parts and the battery drawn on it.
Run with ComfyUI's Python: make-picture.py <front.png> <back.png> <pages.png from test-program.py> <out.png>
Sizes in mm on the parts side (0/0 = top left), from the data sheets and "3 - positions.csv"."""
import csv, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from scipy import ndimage

HERE, Z = Path(__file__).parent, 13.34
def board(path):
    im = Image.open(path).convert("RGB"); a = np.array(im); lit = a.max(2)
    ys, xs = np.where(lit > 12); pad = 120
    n, _ = ndimage.label(lit <= 12); big = np.bincount(n.ravel()) > 5000; big[0] = False
    a[lit <= 12] = 24; a[big[n]] = 255                          # white: around the board and in the slot, small holes stay dark
    im = Image.fromarray(a).crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    out = Image.new("RGB", (im.width + 2 * pad, im.height + 2 * pad), "white"); out.paste(im, (pad, pad))
    return out, pad
def font(s): return ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", s)

front, pad = board(sys.argv[1]); back, _ = board(sys.argv[2])
def box(d, x0, y0, x1, y1, fill, r=0, line=None, mirror=False):
    if mirror: x0, x1 = 94 - x1, 94 - x0
    d.rounded_rectangle([pad + x0 * Z, pad + y0 * Z, pad + x1 * Z, pad + y1 * Z], r * Z, fill, line, 2 if line else 0)

# ---- front (x counts from the left of the front here)
d = ImageDraw.Draw(front)
for x in (32, 62): box(d, x - 1.3, -.95, x + 1.3, .1, "#c9c9c4", .2)                    # buttons, knob and USB socket reach over the edge
box(d, 35.6, 59.9, 37.0, 61.4, "#2b2b2b", .2); box(d, 93.9, 43.9, 95.3, 51.9, "#c4c6c8", .3)
box(d, 88.1, 15.6, 91.9, 29.95, "#c98a1b"); box(d, 90.2, 16.05, 91.95, 28.55, "#a86f12")   # the ribbon goes round to the back
box(d, 29.0, 7.5, 88.2, 36.7, "#e9ebe6", .3, "#b9bbb6"); box(d, 29.45, 8.0, 86.3, 36.2, "#dfe2dc", .2)
box(d, 82.2, 17.3, 83.6, 27.2, "#c9ccc6", .2)
page = Image.open(sys.argv[3]).convert("L").crop((24, 24, 1024, 512)).resize((round(48.55 * Z), round(23.70 * Z)), Image.LANCZOS)
ink = np.array(page)[..., None] / 255
front.paste(Image.fromarray((ink * np.array([226, 228, 221]) + (1 - ink) * np.array([38, 38, 42])).astype("uint8")), (round(pad + 31.7 * Z), round(pad + 10.25 * Z)))

# ---- back
d = ImageDraw.Draw(back)
def part(x, y, w, h, rot, body, ends=None, r=.1):
    if rot % 180: w, h = h, w
    box(d, x - w / 2, y - h / 2, x + w / 2, y + h / 2, body, r)
    if ends:
        e = .32
        for a in ((x - w / 2, y - h / 2, x - w / 2 + e, y + h / 2), (x + w / 2 - e, y - h / 2, x + w / 2, y + h / 2)) if w > h else ((x - w / 2, y - h / 2, x + w / 2, y - h / 2 + e), (x - w / 2, y + h / 2 - e, x + w / 2, y + h / 2)):
            box(d, *a, ends)
SIZE = {"0603": (1.6, .8), "0805": (2.0, 1.25), "SOD-123": (2.7, 1.6), "SOT-23": (1.3, 2.9), "SOT-323": (1.25, 2.0), "SOT-23-5": (1.6, 2.9), "TSSOP-8 3x3mm": (3.0, 3.0), "Bourns-SRN4018": (4.0, 4.0)}
for p in csv.DictReader(open(HERE.parent / "1 - order it (PCBWay)" / "3 - positions.csv", encoding="utf-8-sig")):
    x, y, rot, n, k = float(p["Mid X (mm)"]) - 50, -float(p["Mid Y (mm)"]) - 50, int(p["Rotation"]), p["Designator"], p["Package"]
    if k in SIZE:
        body = "#e8dcc0" if n == "D4" else "#b08d57" if n[0] == "C" else "#1c1c1e"
        part(x, y, *SIZE[k], rot, body, "#c9cbce" if k[0] == "0" else None)
        if n == "D4": part(x, y, .7, .7, 0, "#e0392b")
    elif n == "U1":                                             # Pico: 51 x 21 mm, its USB socket at the left edge
        box(d, x - 25.5, y - 10.5, x + 25.5, y + 10.5, "#1d7a43", .8)
        for i in range(20):
            for s in (-1, 1): gx, gy = x - 24.13 + i * 2.54, y + s * 9.6; box(d, gx - .75, gy - .9, gx + .75, gy + .9, "#d9b44a", .3); box(d, gx - .4, gy - .4, gx + .4, gy + .4, "#f3f0e6", .4)
        box(d, x - 26.8, y - 4, x - 21.0, y + 4, "#c4c6c8", .3); box(d, x - 4.0, y - 3.5, x + 3.0, y + 3.5, "#17181a", .2)
        box(d, x - 14.5, y + 2.6, x - 10.5, y + 5.9, "#e9e9e6", .2); box(d, x - 13.5, y - 5.5, x - 9.8, y - 2.5, "#17181a", .1); box(d, x + 7, y - 1.6, x + 10.2, y + 1.6, "#c4c6c8", .2)
        d.text((pad + (x + 12) * Z, pad + (y - 1.4) * Z), "Raspberry Pi Pico", font=font(24), fill="white", anchor="lm")
    elif n == "J1": box(d, x - 2.0, y - 7.6, x + 2.2, y + 7.6, "#efe9da", .2); box(d, x + .9, y - 7.2, x + 2.5, y + 7.2, "#2a2a2a", .2)
    elif n == "J2": box(d, x - 4.0, y - 4.0, x + 4.0, y + 3.6, "#f1efe6", .3); box(d, x - 3, y - 4.6, x + 3, y + 1.2, "#dcd8c8", .2)
    elif n in ("SW1", "SW2"): box(d, x - 2.35, y - 2.0, x + 2.35, y + 1.6, "#1c1c1e", .2); box(d, x - 1.3, y - 3.2, x + 1.3, y - 1.8, "#c9c9c4", .2)
    elif n == "SW3": box(d, x - 3.4, y - 1.4, x + 3.4, y + 1.3, "#c4c6c8", .2); box(d, x + .1, y + 1.2, x + 1.5, y + 3.3, "#2b2b2b", .2)
box(d, 2.1, 16.05, 6.6, 28.55, "#c98a1b", .1); box(d, 2.1, 15.6, 3.2, 29.95, "#c98a1b", .1)     # ribbon
box(d, 31.2, 8.4, 63.7, 31.6, "#c9ccd2", 1.2, "#8d9096"); box(d, 31.9, 9.0, 59.6, 31.0, "#d8dbe0", 1); box(d, 60.2, 8.7, 63.4, 31.3, "#d7a23c", .8)
d.text((pad + 45.8 * Z, pad + 20 * Z), "LiPo battery\n3.7 V  350 mAh", font=font(40), fill="#33363c", anchor="mm", align="center")
for dx, c in ((60.3, "#c62828"), (62.3, "#1b1b1b")):
    d.line([(pad + 63.2 * Z, pad + (24 + (dx - 60)) * Z), (pad + 66.6 * Z, pad + (26 + (dx - 60)) * Z), (pad + 67.4 * Z, pad + 32 * Z), (pad + (122.6 - dx + (3.4 if dx < 61 else -.6) * 0) * Z, pad + 35 * Z), (pad + (122.6 - dx) * Z, pad + 37.4 * Z)], fill=c, width=13, joint="curve")

W = front.width; out = Image.new("RGB", (W, 2 * front.height - 60), "white")
for i, (t, im) in enumerate((("Front", front), ("Back", back))):
    y = i * (front.height - 70); out.paste(im.crop((0, 90 * i, W, im.height)), (0, y + 90 * i)); ImageDraw.Draw(out).text((pad, y + 34), t, font=font(44), fill="#222")
out.save(sys.argv[4]); print(out.size)
