"""Makes the two solder shapes KiCad doesn't have: the ribbon plug (Hirose FH34SRJ, from its data sheet) and the NFC antenna. Run: python make-shapes.py"""
import pathlib, re, uuid
P = pathlib.Path(__file__).parent/"parts.pretty"; n = 0
def u():
    global n; n += 1; return str(uuid.uuid5(uuid.NAMESPACE_URL, f"badge-shape-{n}"))
f = lambda v: f"{round(v, 4):g}"
def line(x0, y0, x1, y1, layer, w): return f'(fp_line (start {f(x0)} {f(y0)}) (end {f(x1)} {f(y1)}) (stroke (width {w}) (type solid)) (layer "{layer}") (uuid "{u()}"))'
def rect(x0, y0, x1, y1, layer, w): return "".join(line(*a, layer, w) for a in ((x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)))
def prop(k, v, y, layer, hide=False): return f'(property "{k}" "{v}" (at 0 {f(y)} 0) (layer "{layer}") {"(hide yes) " if hide else ""}(uuid "{u()}") (effects (font (size 0.8 0.8) (thickness 0.12))))'
def pad(num, kind, x, y, w, h, layers, extra=""): return f'(pad "{num}" {kind} (at {f(x)} {f(y)}) (size {w} {h}) {extra}(layers {" ".join(chr(34)+l+chr(34) for l in layers)}) (uuid "{u()}"))'
def shape(name, descr, ref_y, attr, body): (P/f"{name}.kicad_mod").write_text(f'(footprint "{name}" (version 20241229) (generator "make-shapes") (generator_version "9.0") (layer "F.Cu") (descr "{descr}")\n{prop("Reference", "REF**", ref_y, "F.SilkS")}{prop("Value", name, -ref_y, "F.Fab")}{prop("Datasheet", "", 0, "F.Fab", True)}{prop("Description", "", 0, "F.Fab", True)}\n{attr}\n' + "\n".join(body) + "\n(embedded_fonts no)\n)\n", encoding="utf8")

# ribbon plug: opening towards +y, contact 1 on the right (numbers from the maker's drawing, row "24 positions")
b = []
for i in range(1, 25):
    x = 5.75-(i-1)*.5
    b += [pad(i, "smd rect", x, -1.25, .3, .8, ("F.Cu", "F.Mask")), pad("", "smd rect", x, -1.325, .25, .65, ("F.Paste",))]
b += [pad("MP", "smd rect", s*6.75, 1.25, .4, .8, ("F.Cu", "F.Mask", "F.Paste")) for s in (-1, 1)]
b += [f'(fp_text user "${{REFERENCE}}" (at 0 0 0) (layer "F.Fab") (uuid "{u()}") (effects (font (size 1 1) (thickness 0.15))))', rect(-7, -2.03, 7, 1.77, "F.Fab", .1), rect(-7.45, -2.4, 7.45, 2.1, "F.CrtYd", .05), line(-6.1, -2.13, -7.1, -2.13, "F.SilkS", .12), line(-7.1, -2.13, -7.1, .6, "F.SilkS", .12), line(6.1, -2.13, 7.1, -2.13, "F.SilkS", .12), line(7.1, -2.13, 7.1, .6, "F.SilkS", .12), line(-6.2, 1.87, 6.2, 1.87, "F.SilkS", .12), line(5.75, -2.6, 5.75, -2.2, "F.SilkS", .2)]
shape("FH34SRJ-24S-0.5SH", "Hirose FH34SRJ-24S-0.5SH(50), 24 contacts, 0.5 mm, contacts on both sides, https://www.hirose.com/product/series/FH34SRJ", -3.4, "(attr smd)", b)

# antenna: 6 turns, 0.4 mm copper, 0.4 mm gap, 21 x 53 mm, centre = origin. Pad 1 = outer end, pad 2 = inner end (goes through the board)
N, W, G, A, H = 6, .4, .4, 21, 53
YA, YB = 18.45, 21.3                                                    # height of the two ends below the centre
p, l, t = W+G, -A/2+W/2, -H/2+W/2; r, q = -l, -t
pts = [(l, YA)]
for i in range(N): pts += [(l+i*p, t+i*p), (r-i*p, t+i*p), (r-i*p, q-i*p), (l+(i+1)*p, q-i*p)]
pts.append((l+N*p, YB))
if __name__ == "__main__":
    b = [line(*a, *z, "F.Cu", W) for a, z in zip(pts, pts[1:])]
    b += [pad(1, "smd circle", l, YA, W, W, ("F.Cu",)), pad(2, "thru_hole circle", l+N*p, YB, .7, .7, ("*.Cu",), "(drill 0.3) (remove_unused_layers no) "), rect(-A/2-.5, -H/2-.5, A/2+.5, H/2+.5, "F.CrtYd", .05)]
    shape("NFC_antenna_21x53mm", "NFC loop antenna, 6 turns, 0.4 mm copper, 0.4 mm gap", -H/2-1.5, '(attr smd exclude_from_pos_files exclude_from_bom allow_missing_courtyard)\n(net_tie_pad_groups "1, 2")', b)
    # Raspberry Pi's stencil (Pico data sheet, figure 6) has paste on the 40 edge pads only. KiCad's shape also has some on the test points, the debug pads and under the USB socket
    f = pathlib.Path("parts.pretty/RaspberryPi_Pico_SMD.kicad_mod"); head, *pads = re.split(r"(?m)^(?=\t\(pad )", f.read_text(encoding="utf8")); keep = []
    for q in pads:
        body, end, tail = q.partition("\n\t)\n"); body += end
        if '"F.Paste"' in body and "(size 3.8 2.2)" not in body: body = re.sub(r'\s*"F\.Paste"', "", body); body = "" if '"F.Cu"' not in body else body
        keep.append(body + tail)
    f.write_text(head + "".join(keep), encoding="utf8", newline="\n")
    # the diodes' names beside the part instead of above it, where two of them ran into each other on the assembly drawing
    f = pathlib.Path("parts.pretty/D_SOD-123.kicad_mod"); f.write_text(f.read_text(encoding="utf8").replace('"${REFERENCE}"\n\t\t(at 0 -2 0)', '"${REFERENCE}"\n\t\t(at 2.7 0 0)'), encoding="utf8", newline="\n")
    print("shapes written")
