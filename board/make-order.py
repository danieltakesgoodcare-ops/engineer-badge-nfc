"""Makes the files for PCBWay from the finished board and tests exactly those files. Run: python make-order.py"""
import csv, pathlib, re, shutil, subprocess, sys, zipfile
import pymupdf
CAD, NUMPY = "cad", "python"   # CAD: a small wrapper around KiCad on the PC this was made on. With KiCad itself: kicad-cli pcb export gerbers / drill / pos. NUMPY: a Python with numpy, scipy and Pillow
T, O, K = pathlib.Path("tmp/order"), pathlib.Path("../1 - order it (PCBWay)"), pathlib.Path("../board for KiCad 10")
def cad(*a):
    r = subprocess.run([CAD, *map(str, a)], capture_output=True, text=True, encoding="utf8", errors="replace")
    if r.returncode: raise SystemExit(f"{a}\n{r.stdout[-900:]}\n{r.stderr[-900:]}")
shutil.rmtree(T, ignore_errors=True); T.mkdir(parents=True); O.mkdir(exist_ok=True)

# 1 the boards: copper, solder mask, solder paste, print, outline and holes
cad("kicad_pcb", "export", "badge.kicad_pcb", "--to", "gerbers", "-o", T); cad("kicad_pcb", "export", "badge.kicad_pcb", "--to", "drill", "-o", T)
with zipfile.ZipFile(O/"1 - boards (Gerber files).zip", "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(T.glob("badge*")): z.write(f, f.name)

# 2 the parts, one row per kind, columns as PCBWay asks for them
F = "Reference,Value,Footprint,Manufacturer,MPN,LCSC,Note"; cad("run", "kicad-cli", "sch", "export", "bom", "--fields", F, "--labels", F, "--exclude-dnp", "-o", T/"all.csv", "badge.kicad_sch")
rows = {}
for p in csv.DictReader(open(T/"all.csv", encoding="utf8")): rows.setdefault(p["MPN"], []).append(p)
size = lambda f: re.sub(r"^(C|R|LED|L|D|SW_SPDT)_|_\d{4}Metric|_P0\.65mm|_1x02-1MP_P2\.00mm_Horizontal|_SC-70|_SMD", "", f.split(":")[1]).replace("_", " ")
KIND = {"C": "capacitor", "R": "resistor", "D": "diode", "L": "inductor", "Q": "transistor", "J": "connector", "SW": "switch", "U": ""}
def what(p): k = re.match("[A-Z]+", p["Reference"])[0]; return ("LED" if "LED" in p["Footprint"] else KIND[k])+" "+p["Value"]+(" ohm" if k == "R" else "")
with open(O/"2 - parts list.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f); w.writerow(["Item #", "Designator", "Qty", "Manufacturer", "Mfg Part #", "Description / Value", "Package/Footprint", "Type", "LCSC part #", "Notes"])
    for i, (mpn, ps) in enumerate(rows.items(), 1):
        w.writerow([i, ", ".join(p["Reference"] for p in ps), len(ps), ps[0]["Manufacturer"], mpn, " / ".join(dict.fromkeys(what(p).strip() for p in ps)), size(ps[0]["Footprint"]), "SMD", ps[0]["LCSC"], " ".join(f'{p["Reference"]}: {p["Note"]}.' for p in ps if p["Note"])])

# 3 where each part goes, same zero point as the Gerber files. The antenna and the camera marks are copper, not parts
cad("run", "kicad-cli", "pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both", "--exclude-dnp", "-o", T/"pos.csv", "badge.kicad_pcb")
with open(O/"3 - positions.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f); w.writerow(["Designator", "Mid X (mm)", "Mid Y (mm)", "Rotation", "Layer", "Value", "Package"])
    for p in csv.DictReader(open(T/"pos.csv", encoding="utf8")):
        if not re.match("AE|FID", p["Ref"]): w.writerow([p["Ref"], *(f"{float(p[k]):.3f}" for k in ("PosX", "PosY")), f"{float(p['Rot'])%360:g}", p["Side"].capitalize(), p["Val"], size("x:"+p["Package"])])

# 4 the drawing for the people who solder it
cad("run", "kicad-cli", "pcb", "export", "pdf", "--layers", "F.Fab,Edge.Cuts", "--scale", "0", "--hdnp", "--black-and-white", "--mode-single", "-o", T/"drawing.pdf", "badge.kicad_pcb")
d = pymupdf.open(T/"drawing.pdf"); p = d[0]; p.wrap_contents()
p.insert_text((40, 34), "Engineer badge v1, assembly drawing", fontsize=15, fontname="hebo"); p.insert_text((40, 50), "View onto the parts side (top layer). All parts are on this side, nothing is soldered on the other side.", fontsize=9.5)
for i, s in enumerate((
    "1. SW1, SW2, the knob of SW3 and the USB socket of U1 reach over the edge of the board. Please leave room there: no break-off rail or tab at these places.",
    "2. U1 is the ready-made module Raspberry Pi Pico (SC0915) without pins. It lies flat on the board and is soldered at its 40 edge pads.",
    "3. Do not fit: the row of 8 holes (J3) and C16 beside the antenna stay empty. The antenna AE1 on the right is copper only, please keep parts, labels and stickers off it.",
    "4. Polarity: bar in the symbol of D1 to D3 = cathode, cut corner of D4 = cathode, triangle at J2 = pin 1 = battery plus.",
    "5. The screen (plugs into J1) and the battery (plugs into J2) are added by the customer later. Please do not buy them.")): p.insert_text((40, 531+i*12), s, fontsize=8.6)
d.save(O/"4 - assembly drawing.pdf", garbage=4, deflate=True, no_new_id=True)

# a copy that the normal KiCad 10 can open
shutil.rmtree(K, ignore_errors=True); cad("run", "kicad-cli", "project", "downgrade", "--target", "10.0", "-o", K, "badge.kicad_pro"); shutil.rmtree(K/"tmp", ignore_errors=True)
sys.exit(subprocess.run([NUMPY, "-s", "check-files.py", O/"1 - boards (Gerber files).zip", O]).returncode)
