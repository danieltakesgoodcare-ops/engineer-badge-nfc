"""Second look at the finished board, for things KiCad's own rules check can't know. Run: cad run check-board.py"""
import itertools, math, re, pathlib
from cad import kicad_pcb, kicad_sch
bad = 0
def ok(good, text):
    global bad; bad += not good; print("ok  " if good else "BAD ", text)
def dist(p, a, b):
    dx, dy = b[0]-a[0], b[1]-a[1]; L = dx*dx+dy*dy; t = 0 if not L else max(0, min(1, ((p[0]-a[0])*dx+(p[1]-a[1])*dy)/L)); return math.dist(p, (a[0]+t*dx, a[1]+t*dy))
def gap(s, z):                                                   # tracks at right angles or parallel, that don't cross
    return min(dist(s[0], *z), dist(s[1], *z), dist(z[0], *s), dist(z[1], *s))
t = pathlib.Path("parts.pretty/NFC_antenna_21x53mm.kicad_mod").read_text(encoding="utf8")
S = [((float(a), float(b)), (float(c), float(d))) for a, b, c, d in re.findall(r'\(fp_line \(start (\S+) (\S+)\) \(end (\S+) (\S+)\) \(stroke \(width 0\.4\)', t)]
P = [((float(a), float(b)), float(c)) for a, b, c in re.findall(r'\(pad "\d" \w+ circle \(at (\S+) (\S+)\) \(size (\S+)', t)]
g = min(gap(a, b)-.4 for (i, a), (j, b) in itertools.combinations(enumerate(S), 2) if j-i > 1)
ok(len(S) == 25 and g > .39, f"antenna: {len(S)} pieces, turns never closer than {g:.2f} mm")
g = [min(dist(P[k][0], *s)-.2-P[k][1]/2 for s in (S[1:] if k == 0 else S[:-1])) for k in (0, 1)]
ok(min(g) > .2, f"antenna: its two ends stay {g[0]:.2f} and {g[1]:.2f} mm away from the other turns")
b = kicad_pcb.read("badge.kicad_pcb"); s = kicad_sch.read("badge.kicad_sch")
want = {(p.ref, p.number): p.net for p in s.pins if not p.ref.startswith("#")}; have = {}
for p in b.pads: have.setdefault((p.part, p.number), set()).add(p.net)
wrong = {k: (n, have.get(k)) for k, n in want.items() if have.get(k) != {n} and not (have.get(k) and all((x or "").startswith("unconnected") or not x for x in have[k]) and (not n or n.startswith("unconnected")))}
ok(want and not wrong, f"{len(want)} pins: the board joins what the circuit asks for {wrong or ''}")
# solder paste under the Pico: on its 40 edge pads and nowhere else (Raspberry Pi's own stencil, Pico data sheet, figure 6)
t = pathlib.Path("badge.kicad_pcb").read_text(encoding="utf8"); i = t.rfind("(footprint", 0, t.index('"Reference" "U1"')); j, depth = i, 0
while True:
    depth += (t[j] == "(") - (t[j] == ")"); j += 1
    if not depth: break
paste = [re.search(r"\(size ([\d. ]+)\)", p)[1] for p in re.split(r"(?=\(pad )", t[i:j])[1:] if '"F.Paste"' in re.search(r"\(layers ([^)]*)\)", p)[1]]
ok(len(paste) == 40 and set(paste) == {"3.8 2.2"}, f"Pico: solder paste on {len(paste)} places, sizes {sorted(set(paste))}")
raise SystemExit(bool(bad))
