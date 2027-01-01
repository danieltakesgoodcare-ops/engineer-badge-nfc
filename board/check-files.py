"""Tests the finished factory files themselves, without KiCad: draws the copper from the Gerber files, drills the holes and follows every connection.
Run with a Python that has numpy, scipy and Pillow:  python check-files.py <folder or zip with the Gerber and drill files> [folder with parts list and positions]
What should be joined comes from the list in check-circuit.py, which was written from the data sheets."""
import ast, collections, csv, math, operator, pathlib, re, sys, zipfile
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}
def _safe_math(expr):
    def _ev(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)): return float(node.value)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)): return +_ev(node.operand) if isinstance(node.op, ast.UAdd) else -_ev(node.operand)
        if isinstance(node, ast.BinOp) and type(node.op) in _OPS: return _OPS[type(node.op)](_ev(node.left), _ev(node.right))
        raise ValueError(f"Unsupported Gerber macro expression: {expr!r}")
    return _ev(ast.parse(expr.strip(), mode="eval").body)
S, X0, Y0, W, H = 50, 49, 49, 96, 62   # pixels per mm; window in the files' own millimetres (y down)
src = pathlib.Path(sys.argv[1]); bad = []
if src.suffix == ".zip": z = zipfile.ZipFile(src); F = {pathlib.PurePath(n).name: z.read(n).decode().replace("\r\n", "\n") for n in z.namelist() if not n.endswith("/")}
else: F = {p.name: p.read_text(encoding="utf8") for p in src.iterdir() if p.is_file()}
def ok(good, text): print("ok  " if good else "BAD ", text); bad.extend([] if good else [text])
def file(end): return next(t for n, t in F.items() if n.endswith(end))
px = lambda x, y: ((x-X0)*S, (y-Y0)*S)

def draw(text):
    """The layer as a picture, and every named pad on it: [(part, pin, x, y)]"""
    im = Image.new("1", (W*S, H*S)); d = ImageDraw.Draw(im); mac, ap, pads = {}, {}, []; cur = (0, 0); tool = None; region = None; pin = None; ink = 1; mode = 1
    for name, body in re.findall(r"%AM(\w+)\*\n(.*?)%", text, re.S): mac[name] = [q.replace("\n", "") for q in body.split("*") if q.strip() and not q.strip().startswith("0 ")]
    for n, kind, par in re.findall(r"%ADD(\d+)(\w+),?([^*]*)\*%", text): ap[int(n)] = (kind, [float(v) for v in par.split("X") if v])
    def blob(x, y, r): a, b = px(x, y); d.ellipse((a-r*S, b-r*S, a+r*S, b+r*S), fill=ink)
    def poly(pts): d.polygon([px(*q) for q in pts], fill=ink, outline=ink)
    def stroke(a, b, w):
        l = math.dist(a, b); blob(*a, w/2); blob(*b, w/2)
        if l: nx, ny = (a[1]-b[1])/l*w/2, (b[0]-a[0])/l*w/2; poly([(a[0]+nx, a[1]+ny), (b[0]+nx, b[1]+ny), (b[0]-nx, b[1]-ny), (a[0]-nx, a[1]-ny)])
    def flash(x, y):
        k, p = ap[tool]
        if k == "C": return blob(x, y, p[0]/2)
        if k == "R": return poly([(x+i*p[0]/2, y+j*p[1]/2) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        if k == "O": w, h = p[:2]; r = min(w, h); return stroke((x-(w-r)/2, y-(h-r)/2), (x+(w-r)/2, y+(h-r)/2), r)
        for q in mac[k]:   # shapes made of parts; the file has y up, this picture y down
            v = [_safe_math(re.sub(r"\$(\d+)", lambda m: repr(p[int(m[1])-1]), e).replace("x", "*")) for e in q.split(",")]
            t = math.radians(v[-1] if v[0] in (4, 20) else 0); turn = lambda a, b: (x+a*math.cos(t)-b*math.sin(t), y-(a*math.sin(t)+b*math.cos(t)))
            if v[0] == 4: poly([turn(v[3+2*i], v[4+2*i]) for i in range(int(v[2]))])
            elif v[0] == 1: blob(*turn(v[3], v[4]), v[2]/2)
            elif v[0] == 20: stroke(turn(v[3], v[4]), turn(v[5], v[6]), v[2])
            else: raise SystemExit(f"unknown shape {q}")
    for cmd in re.findall(r"%[^%]*%|[^*%\n]+\*", text):
        if m := re.match(r"%TO\.P,([^,*]+),([^,*]+)", cmd): pin = (m[1], m[2])
        elif cmd.startswith("%TD"): pin = None
        elif cmd.startswith("%LP"): ink = int(cmd[3] == "D")
        elif cmd == "G36*": region = []
        elif cmd == "G37*": region = poly(region) if len(region or []) > 2 else None
        elif m := re.fullmatch(r"D(\d+)\*", cmd): tool = int(m[1])
        elif m := re.fullmatch(r"G0([123])\*", cmd): mode = int(m[1])
        elif m := re.fullmatch(r"(?:X(-?\d+))?(?:Y(-?\d+))?(?:I(-?\d+))?(?:J(-?\d+))?D0([123])\*", cmd):
            to = (int(m[1])/1e6 if m[1] else cur[0], -int(m[2])/1e6 if m[2] else cur[1])
            if m[5] == "3":
                flash(*to)
                if pin: pads.append((*pin, *to))
            elif m[5] == "2":
                if region is not None and len(region) > 2: poly(region)
                if region is not None: region = [to]
            else:
                way = [cur, to]
                if mode > 1:
                    c = (cur[0]+int(m[3] or 0)/1e6, cur[1]-int(m[4] or 0)/1e6); r = math.dist(c, cur); a0, a1 = (math.atan2(q[1]-c[1], q[0]-c[0]) for q in (cur, to))
                    if mode == 2 and a1 <= a0: a1 += 2*math.pi   # y points down here, so the file's clockwise grows
                    if mode == 3 and a1 >= a0: a1 -= 2*math.pi
                    way = [cur]+[(c[0]+r*math.cos(a0+(a1-a0)*i/24), c[1]+r*math.sin(a0+(a1-a0)*i/24)) for i in range(1, 24)]+[to]
                if region is not None: region += way[1:]
                else: [stroke(a, b, ap[tool][1][0]) for a, b in zip(way, way[1:])]
            cur = to
    return np.array(im), pads

fcu, pads = draw(file("F_Cu.gbr")); bcu, _ = draw(file("B_Cu.gbr")); fm, _ = draw(file("F_Mask.gbr")); bm, _ = draw(file("B_Mask.gbr")); paste, _ = draw(file("F_Paste.gbr")); fs, _ = draw(file("F_Silkscreen.gbr")); bs, _ = draw(file("B_Silkscreen.gbr")); edge, _ = draw(file("Edge_Cuts.gbr"))
at = lambda x, y: (int((y-Y0)*S), int((x-X0)*S))
# holes
drl = file(".drl"); tools, plated, holes, t = {}, {}, [], None; kind = True
for l in drl.splitlines():
    if "AperFunction" in l: kind = "NonPlated" not in l
    elif m := re.match(r"T(\d+)C([\d.]+)", l): tools[m[1]] = float(m[2]); plated[m[1]] = kind
    elif m := re.fullmatch(r"T(\d+)", l): t = m[1]
    elif m := re.match(r"X([\d.-]+)Y([\d.-]+)", l): holes.append((float(m[1]), -float(m[2]), tools[t], plated[t]))
# the board's body: what the outline closes in, without the slot
area, n = nd.label(~edge); outside = area[0, 0]; sizes = nd.sum(np.ones_like(area), area, range(1, n+1))/S/S; body = area == 1+int(np.argmax(np.where(np.arange(1, n+1) == outside, 0, sizes)))
ok(n == 3 and 5300 < sizes.max() < 5600, f"outline: closed, one board of {np.ptp(np.where(body)[1])/S:.1f} x {np.ptp(np.where(body)[0])/S:.1f} mm with one slot")
# the screen's ribbon folds round the edge inside the notch. Its shoulder near the glass reaches from 15.60 to 29.93 mm (Waveshare's drawing: 6.77 and 21.10 mm from the glass's edge, glass from 7.5 to 36.7 mm)
line = body[:, at(50+2.0, 0)[1]]; free = np.flatnonzero(~line[at(0, 60)[0]:at(0, 90)[0]])/S+10; ok(free[0] < 15.3 and free[-1] > 30.2, f"notch for the ribbon: open from {free[0]:.1f} to {free[-1]:.1f} mm, the ribbon needs 15.6 to 29.9")
# copper as electricity sees it: both layers, joined at the plated holes
lf, nf = nd.label(fcu); lb, nb = nd.label(bcu); up = list(range(nf+nb+1))
def root(i):
    while up[i] != i: up[i] = up[up[i]]; i = up[i]
    return i
ring = []
for x, y, dia, pl in holes:
    around = [at(x+(dia/2+.05)*math.cos(a), y+(dia/2+.05)*math.sin(a)) for a in np.linspace(0, 2*math.pi, 16, endpoint=False)]
    f, b = {int(lf[q]) for q in around}, {int(lb[q]) for q in around}
    if pl: ring.append(len(f) == 1 and 0 not in f and (len(b) == 1 and 0 not in b)); [up.__setitem__(root(i+nf), root(j)) for i in b-{0} for j in f-{0}]
    else: ok(f == {0} and b == {0}, f"bare hole of {dia} mm at {x-50:.2f}, {y-50:.2f}: no copper around it") if f != {0} or b != {0} else None
ok(all(ring), f"{len(ring)} plated holes with copper all around on both sides, {len(holes)-len(ring)} bare holes")
have = collections.defaultdict(set); where = collections.defaultdict(list)
for part, num, x, y in pads: have[f"{part}.{num}"].add(root(int(lf[at(x, y)]))); where[f"{part}.{num}"].append((x, y))
want = [w.split() for w in re.search(r'WANT = .*?"""\n(.*?)\n"""', pathlib.Path(__file__).with_name("check-circuit.py").read_text(encoding="utf8"), re.S)[1].splitlines()]
want = [w for w in want]; groups = {}; wrong = []
for w in want:
    pins = [q for q in w if "*" not in q]; g = set().union(*(have[q] for q in pins))
    if len(g) != 1 or 0 in g or any(q not in have for q in pins): wrong.append(("not joined", w[:4], g)); continue
    g = g.pop(); stars = [q[:-2] for q in w if "*" in q]
    if any(not any(g in v for k, v in have.items() if k.startswith(s+".")) for s in stars): wrong.append(("not joined", stars))
    if g in groups and {w[0], groups[g]} != {"U3.1", "U3.8"}: wrong.append(("short", w[0], groups[g]))
    groups[g] = w[0]
known = {q for w in want for q in w} | {k for w in want for q in w if "*" in q for k in have if k.startswith(q[:-1])}; free = [k for k in have if k not in known]
wrong += [("should be free", k) for k in free if have[k] & set(groups)] + [("shorted", a, b) for i, a in enumerate(free) for b in free[i+1:] if have[a] & have[b]]
ok(len(want) == 37 and not wrong, f"copper: {len(want)} connections joined, none touches another, {len(free)} pads stay free {wrong or ''}")
# the smallest gap between two different pieces of copper, and from copper to the edge
def gap(lab):
    dist, ind = nd.distance_transform_edt(lab == 0, return_indices=True); near = lab[tuple(ind)]; best = 99
    for ax in (0, 1):
        a, b = (near[:-1], near[1:]) if ax == 0 else (near[:, :-1], near[:, 1:]); da, db = (dist[:-1], dist[1:]) if ax == 0 else (dist[:, :-1], dist[:, 1:]); m = a != b
        if m.any() and (da+db)[m].min() < best: best = (da+db)[m].min(); spot[0] = [float(v)/S+(49-50) for v in np.argwhere(m & (da+db == best))[0][::-1]]
    return (best-1)/S
spot = [0]; g = (gap(lf), gap(lb)); ok(min(g) > .12, f"smallest gap between two pieces of copper: {g[0]:.2f} mm on the back of the badge, {g[1]:.2f} mm on the front (PCBWay can do 0.10)")
off = nd.distance_transform_edt(body)/S; e = min(off[fcu].min(), off[bcu].min()); ok(e > .25, f"copper stays {e:.2f} mm away from the edge (PCBWay wants 0.25)")
# solder mask: every window shows one connection only, and every pad that gets soldered has its window and its paste
lm, nm = nd.label(fm); multi = [k for k, s in enumerate(nd.find_objects(lm), 1) if len(np.unique(lf[s][(lm[s] == k) & (lf[s] > 0)])) > 1]
ok(nm > 100 and not multi, f"solder mask: {nm} windows, each shows one piece of copper only")
gm = gap(lm); ok(gm > .11, f"solder mask: thinnest bar between two windows {gm:.2f} mm (PCBWay wants 0.11 for black)")
fitted = [k for k in have if not re.match(r"(J3|C16|AE1|FID\d)\.|U1\.(TP|D)", k)]; nowin = [k for k in fitted for x, y in where[k] if not fm[at(x, y)]]
nopaste = [k for k in fitted for x, y in where[k] if not paste[at(x, y)] and not k.startswith("U1.")]; pico = nd.label(paste[at(0, 50+37)[0]:, :at(50+51, 0)[1]])[1]
ok(not nowin and not nopaste and pico == 40, f"{len(fitted)} pads to solder: window on each, paste on each, Pico {pico} pads {nowin[:5]} {nopaste[:5]}")
ink = (fs & fm).sum()/S/S, (bs & bm).sum()/S/S; ok(max(ink) < .3, f"white print on solder pads: {ink[0]:.2f} and {ink[1]:.2f} mm2")
# the antenna: count its turns along a line through the middle
row = fcu[at(0, 50+30)[0], at(50+68, 0)[1]:at(50+93.5, 0)[1]]; runs = np.diff(np.flatnonzero(np.diff(np.r_[0, row.astype(int), 0])))/S
ok(len(runs) == 23 and all(abs(r-.4) < .05 for i, r in enumerate(runs) if i != 11) and runs[11] > 5, f"antenna: {(len(runs)+1)//2} copper lines across its middle, 6 left and 6 right, all lines and gaps 0.4 mm, {runs[len(runs)//2]:.1f} mm free inside")
# parts list and positions: do they speak of the same parts, and do the positions meet the solder pads?
if len(sys.argv) > 2:
    read = lambda n: list(csv.DictReader(open(pathlib.Path(sys.argv[2])/n, encoding="utf-8-sig"))); parts, pos = read("2 - parts list.csv"), read("3 - positions.csv"); names = [n for p in parts for n in p["Designator"].split(", ")]
    onboard = {k.split(".")[0] for k in fitted}; ok(sorted(names) == sorted(p["Designator"] for p in pos) == sorted(onboard) and len(set(names)) == len(names), f"{len(names)} parts: the same names in the parts list, in the positions and on the board {onboard ^ set(names) or ''}")
    ok(all(p["Mfg Part #"] and p["Manufacturer"] and int(p["Qty"]) == len(p["Designator"].split(", ")) for p in parts), f"{len(parts)} kinds of parts, each with maker, maker's number and the right count")
    far = {}
    for p in pos:
        q = [xy for k in fitted if k.startswith(p["Designator"]+".") for xy in where[k]]; mid = [(min(v)+max(v))/2 for v in zip(*q)]; far[p["Designator"]] = math.dist(mid, (float(p["Mid X (mm)"]), -float(p["Mid Y (mm)"])))
    two = [v for k, v in far.items() if re.match("[CRDL]", k)]; ok(max(two) < .01 and max(far.values()) < 3.2, f"positions: {len(two)} small parts exactly in the middle of their pads, the others at most {max(far.values()):.1f} mm off ({max(far, key=far.get)})")
print("ALL GOOD" if not bad else f"{len(bad)} PROBLEMS"); sys.exit(bool(bad))
