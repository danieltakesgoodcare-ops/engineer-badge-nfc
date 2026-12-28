"""Draws the badge's circuit (badge.kicad_sch) and its symbol library. Run: python make-circuit.py
All connections come from the makers' data sheets (screen, NFC chip, charger, Pico)."""
import re, uuid, pathlib
HERE = pathlib.Path(__file__).parent
uid = lambda s: str(uuid.uuid5(uuid.UUID("6f1b2c1e-0f5e-4b1e-9d3a-2a5c6f7b8c9d"), s))
ROOT = uid("root")

# ---------- symbols: KiCad's own ones, plus the NFC chip, which KiCad doesn't have ----------
def block(text, start):
    d, q = 0, False
    for i in range(start, len(text)):
        c = text[i]
        if c == '"' and text[i-1] != "\\": q = not q
        elif not q and c == "(": d += 1
        elif not q and c == ")":
            d -= 1
            if not d: return text[start:i+1]
LIB = {}
for f in sorted((HERE/"symbols").glob("*.kicad_sym")):
    t = f.read_text(encoding="utf8"); i = t.index("(symbol \""); b = block(t, i); LIB[re.match(r'\(symbol "([^"]+)"', b)[1]] = b
n = LIB.pop("Q_NMOS").replace('"Q_NMOS', '"Q_NMOS_GSD')               # SOT-323 of the Si1308EDL: 1 gate, 2 source, 3 drain
for a, z in (("G", "1"), ("S", "2"), ("D", "3")): n = re.sub(r'\(number "%s"' % a, '(number "%s"' % z, n)
LIB["Q_NMOS_GSD"] = n
p = LIB["RaspberryPi_Pico"]                                            # AGND joins GND on this board, so it may not count as a second supply
i = p.index('(name "AGND"'); j = p.rindex("(pin power_out", 0, i); LIB["RaspberryPi_Pico"] = p[:j] + "(pin passive" + p[j+14:]
def pin(kind, x, y, a, name, num): return f'(pin {kind} line (at {x} {y} {a}) (length 2.54) (name "{name}" (effects (font (size 1.27 1.27)))) (number "{num}" (effects (font (size 1.27 1.27)))))'
LIB["NT3H2x11"] = ('(symbol "NT3H2x11" (exclude_from_sim no) (in_bom yes) (on_board yes)'
  + "".join(f'(property "{k}" "{v}" (at 0 {y} 0) {"(hide yes)" if h else ""} (effects (font (size 1.27 1.27))))' for k, v, y, h in
            (("Reference","U",13.97,0),("Value","NT3H2x11",11.43,0),("Footprint","",0,1),("Datasheet","https://www.nxp.com/docs/en/data-sheet/NT3H2111_2211.pdf",0,1),("Description","NFC tag chip with I2C, NXP NTAG I2C plus",0,1)))
  + '(symbol "NT3H2x11_0_1" (rectangle (start -7.62 7.62) (end 7.62 -7.62) (stroke (width 0.254) (type default)) (fill (type background))))(symbol "NT3H2x11_1_1"'
  + pin("passive",10.16,5.08,180,"LA",1)+pin("power_in",0,-10.16,90,"VSS",2)+pin("input",-10.16,2.54,0,"SCL",3)+pin("open_collector",-10.16,-5.08,0,"FD",4)
  + pin("bidirectional",-10.16,5.08,0,"SDA",5)+pin("power_in",0,10.16,270,"VCC",6)+pin("passive",10.16,-5.08,180,"VOUT",7)+pin("passive",10.16,0,180,"LB",8)+"))")
(HERE/"parts.kicad_sym").write_text('(kicad_symbol_lib (version 20251024) (generator "make-circuit") (generator_version "10.0")\n' + "\n".join(LIB.values()) + "\n)\n", encoding="utf8")
PINS = {}
for name, b in LIB.items():
    PINS[name] = {m[4]: (float(m[1]), float(m[2])) for m in re.finditer(r'\(pin\s+\w+\s+\w+\s+\(at\s+(\S+)\s+(\S+)\s+(\S+)\s*\).*?\(number\s+"([^"]*)"', b, re.S)}

# ---------- drawing helpers ----------
out, wires, pins_at, used, npwr = [], [], [], {}, 0
F = lambda v: f"{round(v, 3):g}"
FX = lambda just="", hide=False, s=1.27: f'(effects (font (size {s} {s})){f" (justify {just})" if just else ""})'
def offs(px, py, rot, mir):
    x, y = px, -py
    if mir: x = -x
    for _ in range(int(rot)//90): x, y = y, -x
    return x, y
def part(lib, ref, value, x, y, rot=0, mir=False, fp="", mpn="", maker="", lcsc="", tr=None, tv=None, just="left", dnp=False, bom=True, note=""):
    P = {n: (round(x+offs(a, b, rot, mir)[0], 3), round(y+offs(a, b, rot, mir)[1], 3)) for n, (a, b) in PINS[lib].items()}
    pwr = ref.startswith("#"); tr = tr or (x+2.54, y-1.27); tv = tv or (x+2.54, y+1.27)
    props = [("Reference", ref, tr, pwr), ("Value", value, tv, lib == "PWR_FLAG"), ("Footprint", "parts:"+fp if fp else "", (x, y), True), ("Datasheet", "", (x, y), True), ("Description", "", (x, y), True)]
    props += [(k, v, (x, y), True) for k, v in (("MPN", mpn), ("Manufacturer", maker), ("LCSC", lcsc), ("Note", note)) if v]
    s = f'(symbol (lib_id "parts:{lib}") (at {F(x)} {F(y)} {rot}) {"(mirror y) " if mir else ""}(unit 1) (exclude_from_sim no) (in_bom {"yes" if bom and not pwr else "no"}) (on_board yes) (dnp {"yes" if dnp else "no"}) (uuid "{uid(ref)}")'
    for k, v, (tx, ty), hide in props:
        s += f'(property "{k}" "{v}" (at {F(tx)} {F(ty)} {rot % 180}) {"(hide yes) " if hide else ""}{FX("" if pwr else just)})'
    s += "".join(f'(pin "{n}" (uuid "{uid(ref+"."+n)}"))' for n in P)
    out.append(s + f'(instances (project "badge" (path "/{ROOT}" (reference "{ref}") (unit 1)))))'); used[lib] = 1; pins_at.extend(set(P.values()))
    return P
def power(lib, x, y, rot=0, show=True):
    global npwr; npwr += 1
    dx, dy = {0: (0, 5.08 if lib == "GND" else -5.08), 90: (-5.08, 0), 180: (0, 5.08), 270: (5.08, 0)}[rot]
    if lib == "GND" and rot in (90, 270): dx = -dx
    part(lib, f"#PWR{npwr:03d}" if lib != "PWR_FLAG" else f"#FLG{npwr:03d}", lib, x, y, rot, tr=(x, y), tv=(x+dx*.75, y+dy*.75))
def wire(*pts):
    for a, b in zip(pts, pts[1:]):
        if a != b: wires.append((a, b))
def label(net, x, y, left=False, up=False):
    a = 90 if up else 180 if left else 0
    out.append(f'(label "{net}" (at {F(x)} {F(y)} {a}) {FX("right bottom" if left else "left bottom")} (uuid "{uid(f"l{net}{x}{y}")}"))')
def nc(p): out.append(f'(no_connect (at {F(p[0])} {F(p[1])}) (uuid "{uid(f"nc{p}")}"))')
def text(s, x, y, size=1.5): out.append(f'(text "{s}" (exclude_from_sim no) (at {F(x)} {F(y)} 0) {FX("left bottom", s=size)} (uuid "{uid(f"t{s}{x}{y}")}"))')
def box(x0, y0, x1, y1, title):
    out.append(f'(rectangle (start {F(x0)} {F(y0)}) (end {F(x1)} {F(y1)}) (stroke (width 0.15) (type dash)) (fill (type none)) (uuid "{uid("b"+title)}"))'); text(title, x0+2, y0+5, 2.5)
CAP = dict(lib="C"); C06, C08, R06 = "C_0603_1608Metric", "C_0805_2012Metric", "R_0603_1608Metric"
SAM, YAG = "Samsung Electro-Mechanics", "Yageo"
def cap(ref, value, x, y, top, fp, mpn, lcsc="", bottom="GND", note=""):
    c = part("C", ref, value, x, y, fp=fp, mpn=mpn, maker=SAM, lcsc=lcsc, note=note)
    for q, net, d in ((c["1"], top, -1), (c["2"], bottom, 1)): end(q, net, d)
    return c
def end(q, net, d):                                                    # a short wire up (-1) or down (1) to a supply symbol or a name
    z = (q[0], round(q[1]+d*2.54, 3)); wire(q, z)
    if net == "GND": power("GND", *z)
    elif net in ("+3V3", "VBUS"): power(net, *z)
    else: label(net, *z)
def res(ref, value, x, y, top, bottom, mpn, lcsc="", note=""):
    r = part("R", ref, value, x, y, fp=R06, mpn=mpn, maker=YAG, lcsc=lcsc, note=note); end(r["1"], top, -1); end(r["2"], bottom, 1)
def side(q, net, d, n=5.08):                                           # the same, but to the left (-1) or right (1)
    z = (round(q[0]+d*n, 3), q[1]); wire(q, z)
    if net == "GND": power("GND", *z, 270 if d < 0 else 90)
    elif net in ("+3V3", "VBUS"): power(net, *z, 90 if d < 0 else 270)
    else: label(net, *z, left=d < 0)

# ---------- 1. battery, switch and charger ----------
box(20.32, 20.32, 147.32, 96.52, "1  Battery and charger")
J2 = part("Conn_01x02_MountingPin", "J2", "Battery 3.7 V", 33.02, 45.72, mir=True, fp="JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal", mpn="S2B-PH-SM4-TB(LF)(SN)", maker="JST", lcsc="C295747", tr=(38.1, 38.1), tv=(38.1, 40.64), note="Pin 1 = battery plus, like Adafruit and SparkFun batteries")
wire(J2["2"], (40.64, 48.26), (40.64, 53.34)); power("GND", 40.64, 53.34); wire(J2["MP"], (33.02, 55.88)); power("GND", 33.02, 55.88)
Q1 = part("Q_PMOS_GSD", "Q1", "DMG2305UX", 53.34, 48.26, 90, fp="SOT-23", mpn="DMG2305UX-7", maker="Diodes Incorporated", lcsc="C150470", tr=(60.96, 38.1), tv=(60.96, 40.64))
wire(J2["1"], Q1["3"]); label("BATT+", 40.64, 45.72); power("GND", *Q1["1"]); text("Stops a battery that is\\nplugged in the wrong way round", 24.13, 66.04)
Q4 = part("Q_PMOS_GSD", "Q4", "DMG2305UX", 81.28, 43.18, 270, fp="SOT-23", mpn="DMG2305UX-7", maker="Diodes Incorporated", lcsc="C150470", tr=(78.74, 49.53), tv=(78.74, 52.07))
SW = part("SW_SPDT", "SW3", "ON / OFF", 81.28, 33.02, 90, fp="SW_SPDT_Shouhan_MSK12C02", mpn="MSK12C02", maker="SHOU HAN", lcsc="C431540", tr=(70.5, 33.02), tv=(70.5, 35.56), note="PCM12SMTR from C&K fits too")
wire(Q1["2"], Q4["2"]); label("BAT", 63.5, 45.72); wire(SW["2"], (83.82, 38.1)); label("GATE", 83.82, 38.1); wire(SW["1"], (73.66, 27.94), (73.66, 30.48)); power("GND", 73.66, 30.48); side(SW["3"], "BAT", 1)
text("The switch only opens and closes Q4.\\nIt never carries the current", 90.17, 33.02)
Q2 = part("Q_PMOS_GSD", "Q2", "DMG2305UX", 111.76, 45.72, 90, fp="SOT-23", mpn="DMG2305UX-7", maker="Diodes Incorporated", lcsc="C150470", tr=(107.95, 35.56), tv=(107.95, 38.1))
wire(Q4["3"], (95.25, 45.72), (95.25, 43.18), Q2["3"]); label("VSW", 97.79, 43.18); wire(Q2["2"], (129.54, 43.18)); label("VSYS", 121.92, 43.18); power("PWR_FLAG", 129.54, 43.18)
wire(Q2["1"], (111.76, 53.34)); wire((104.14, 53.34), (111.76, 53.34), (121.92, 53.34)); power("VBUS", 104.14, 53.34)
r = part("R", "R1", "100k", 121.92, 60.96, fp=R06, mpn="RC0603FR-07100KL", maker=YAG, lcsc="C14675"); wire((121.92, 53.34), r["1"]); power("GND", *r["2"])
text("With USB plugged in, the badge runs\\nfrom USB and Q2 cuts off the battery", 73.66, 64.77)
U2 = part("MCP73831-2-OT", "U2", "MCP73831 (4.2 V)", 66.04, 81.28, fp="SOT-23-5", mpn="MCP73831T-2ACI/OT", maker="Microchip", lcsc="C424093", tr=(68.58, 71.12), tv=(68.58, 73.66))
power("VBUS", *U2["4"]); power("GND", *U2["2"]); side(U2["3"], "BAT", 1); side(U2["1"], "CHG", 1); side(U2["5"], "PROG", -1, 2.54)
cap("C1", "4.7uF", 25.4, 78.74, "VBUS", C06, "CL10A475KO8NNNC", "C19666"); cap("C2", "4.7uF", 91.44, 82.55, "BAT", C06, "CL10A475KO8NNNC", "C19666")
res("R2", "10k", 40.64, 82.55, "PROG", "GND", "RC0603FR-0710KL", "C98220", "Sets the charging current to 100 mA")
d = part("LED", "D4", "red, lit while charging", 124.46, 88.9, fp="LED_0603_1608Metric", mpn="LTST-C191KRKT", maker="Lite-On", lcsc="C125099", tr=(114.3, 83.82), tv=(114.3, 93.98)); side(d["1"], "CHG", -1)
r3 = part("R", "R3", "1k", 137.16, 85.09, fp=R06, mpn="RC0603FR-071KL", maker=YAG, lcsc="C22548"); wire(d["2"], (137.16, 88.9)); wire(r3["1"], (137.16, 78.74)); power("VBUS", 137.16, 78.74)

# ---------- 2. Raspberry Pi Pico ----------
box(20.32, 104.14, 147.32, 200.66, "2  Raspberry Pi Pico, wired like the badge in the reel")
U1 = part("RaspberryPi_Pico", "U1", "Raspberry Pi Pico", 83.82, 157.48, fp="RaspberryPi_Pico_SMD", mpn="SC0915", maker="Raspberry Pi", tr=(106.68, 121.92), tv=(106.68, 124.46), note="The version without pin headers")
power("VBUS", *U1["40"]); power("+3V3", *U1["36"]); wire(U1["39"], (78.74, 116.84)); label("VSYS", 78.74, 116.84, left=True); power("GND", *U1["3"]); side(U1["33"], "GND", 1)
for n, net in {"16": "SDA", "17": "SCL", "19": "FD"}.items(): side(U1[n], net, -1)
for n, net in {"21": "CS", "22": "DC", "24": "CLK", "25": "DIN", "26": "RST", "27": "BUSY", "31": "BTN_A", "32": "BTN_B"}.items(): side(U1[n], net, 1)
gnd = {U1["3"]}
for n in "1 2 4 5 6 7 9 10 11 12 14 15 20 29 30 34 35 37".split(): nc(U1[n])

# ---------- 3. screen ----------
box(154.94, 20.32, 401.32, 200.66, "3  Bare 2.13 inch e-paper screen (Waveshare 12672) and the voltages it needs")
E = part("Conn_01x24_MountingPin", "J1", "Screen ribbon, 24 pins", 220.98, 63.5, fp="FH34SRJ-24S-0.5SH", mpn="FH34SRJ-24S-0.5SH(50)", maker="Hirose", lcsc="C324726", tr=(223.52, 60.96), tv=(223.52, 63.5), note="Contacts on both sides, so the ribbon can't face the wrong way")
RIB = {2: "GDR", 3: "RESE", 4: "EP4", 5: "VSH2", 8: "GND", 9: "BUSY", 10: "RST", 11: "DC", 12: "CS", 13: "CLK", 14: "DIN", 15: "+3V3", 16: "+3V3", 17: "GND", 18: "VDD", 19: "VPP", 20: "VSH1", 21: "VGH", 22: "VSL", 23: "VGL", 24: "VCOM"}
for i in range(1, 25):
    q = E[str(i)]; (side(q, RIB[i], -1, 10.16 if i in (8, 16, 17) else 5.08) if i in RIB and i != 15 else nc(q) if i != 15 else None)
wire(E["15"], (210.82, E["15"][1]), (210.82, E["16"][1])); power("GND", *E["MP"])
J3 = part("Conn_01x08", "J3", "Spare holes for the screen on its own board", 187.96, 157.48, mir=True, fp="PinHeader_1x08_P2.54mm_Vertical", tr=(213.36, 142.24), tv=(213.36, 144.78), dnp=True, bom=False, note="Stays empty. The cable of Waveshare's 2.13 inch HAT has eight single plugs, so any order works")
for i, net in enumerate(("+3V3", "BUSY", "RST", "DIN", "CLK", "GND", "DC", "CS"), 1): side(J3[str(i)], net, 1)
U1u = ("CL10A105KB8NNNC", "C15849")
for k, (ref, val, net, m) in enumerate((("C5", "100nF", "+3V3", ("CL10B104KB8NNNC", "C1591")), ("C6", "1uF 50V", "VDD", U1u), ("C7", "1uF 50V", "VPP", U1u), ("C8", "1uF 50V", "VSH1", U1u), ("C10", "1uF 50V", "VSL", U1u), ("C12", "1uF 50V", "VCOM", U1u), ("C13", "1uF 50V", "VSH2", U1u), ("C14", "1uF 50V", "EP4", U1u))):
    cap(ref, val, 251.46+17.78*k, 43.18, net, C06, *m)
text("Every one of these pins needs its own capacitor (maker's circuit)", 247.65, 58.42)
# the pump that makes about +20 V and -20 V, drawn like the maker's circuit
y = 101.6
L1 = part("L", "L1", "68uH", 279.4, y, 90, fp="L_Bourns-SRN4018", mpn="SRN4018-680M", maker="Bourns", lcsc="C2041717", tr=(275.59, y-5.08), tv=(275.59, y-2.54))
wire(L1["2"] if L1["2"][0] < L1["1"][0] else L1["1"], (261.62, y)); power("+3V3", 261.62, y)
c3 = part("C", "C3", "4.7uF 50V", 266.7, y+7.62, fp=C08, mpn="CL21A475KBQNNNE", maker=SAM, lcsc="C98192"); wire((266.7, y), c3["1"]); power("GND", *c3["2"])
rL = max(L1.values()); wire(rL, (297.18, y), (330.2, y))
D1 = part("D_Schottky", "D1", "MBR0530", 334.01, y, 180, fp="D_SOD-123", mpn="MBR0530T1G", maker="onsemi", lcsc="C82046", tr=(330.2, y-5.08), tv=(330.2, y-2.54))
Q3 = part("Q_NMOS_GSD", "Q3", "Si1308EDL", 294.64, y+12.7, fp="SOT-323_SC-70", mpn="SI1308EDL-T1-GE3", maker="Vishay", lcsc="C469327", tr=(299.72, y+11.43), tv=(299.72, y+13.97))
wire(Q3["3"], (297.18, y)); wire((284.48, Q3["1"][1]), Q3["1"]); label("GDR", 284.48, Q3["1"][1])
r6 = part("R", "R6", "10k", 284.48, y+20.32, fp=R06, mpn="RC0603FR-0710KL", maker=YAG, lcsc="C98220"); wire((284.48, Q3["1"][1]), r6["1"]); power("GND", *r6["2"])
r7 = part("R", "R7", "3", 297.18, y+27.94, fp=R06, mpn="RC0603FR-073RL", maker=YAG, lcsc="C137724", note="3 ohm, measures the pump current"); wire(Q3["2"], r7["1"]); power("GND", *r7["2"]); wire((297.18, y+20.32), (302.26, y+20.32)); label("RESE", 302.26, y+20.32)
wire(max(D1.values()), (350.52, y)); label("VGH", 350.52, y); c9 = part("C", "C9", "1uF 50V", 345.44, y+7.62, fp=C06, mpn=U1u[0], maker=SAM, lcsc=U1u[1]); wire((345.44, y), c9["1"]); power("GND", *c9["2"])
c4 = part("C", "C4", "4.7uF 50V", 320.04, y+22.86, fp=C08, mpn="CL21A475KBQNNNE", maker=SAM, lcsc="C98192"); wire((320.04, y), c4["1"]); label("PSW", 309.88, y)
yp = y+33.02; wire(c4["2"], (320.04, yp)); label("PUMP", 320.04, yp-1.27)
D2 = part("D_Schottky", "D2", "MBR0530", 320.04, yp+7.62, 90, fp="D_SOD-123", mpn="MBR0530T1G", maker="onsemi", lcsc="C82046", tr=(304.8, yp+6.35), tv=(304.8, yp+8.89)); wire((320.04, yp), D2["2"]); power("GND", *D2["1"])
D3 = part("D_Schottky", "D3", "MBR0530", 334.01, yp, 0, fp="D_SOD-123", mpn="MBR0530T1G", maker="onsemi", lcsc="C82046", tr=(330.2, yp-5.08), tv=(330.2, yp-2.54))
wire(D3["1"], (320.04, yp)); wire(D3["2"], (350.52, yp)); label("VGL", 350.52, yp); c11 = part("C", "C11", "1uF 50V", 345.44, yp+7.62, fp=C06, mpn=U1u[0], maker=SAM, lcsc=U1u[1]); wire((345.44, yp), c11["1"]); power("GND", *c11["2"])
text("The pump: the screen's own chip switches Q3. L1 and D1 make about +20 V (VGH),\\nC4 with D2 and D3 turns that into about -20 V (VGL).", 251.46, 190.5)

# ---------- 4. NFC and buttons ----------
box(20.32, 208.28, 231.14, 279.4, "4  NFC: the phone reads the link from this chip, also with the badge switched off")
U3 = part("NT3H2x11", "U3", "NT3H2211 (or NT3H2111)", 96.52, 243.84, fp="TSSOP-8_3x3mm_P0.65mm", mpn="NT3H2211W0FTTJ", maker="NXP", lcsc="C2654822", tr=(105.41, 230.51), tv=(105.41, 233.05), note="NT3H2111W0FTTJ works too")
power("+3V3", *U3["6"]); power("GND", *U3["2"]); side(U3["5"], "SDA", -1); side(U3["3"], "SCL", -1); side(U3["4"], "FD", -1); nc(U3["7"])
res("R4", "4.7k", 45.72, 238.76, "+3V3", "SDA", "RC0603FR-074K7L", "C99782"); res("R5", "4.7k", 60.96, 238.76, "+3V3", "SCL", "RC0603FR-074K7L", "C99782"); cap("C15", "100nF", 30.48, 238.76, "+3V3", C06, "CL10B104KB8NNNC", "C1591")
c16 = part("C", "C16", "4.7pF", 134.62, 242.57, fp=C06, mpn="CL10C4R7BB8NNNC", maker=SAM, lcsc="C307509", dnp=True, note="Stays empty. The copper of the antenna tunes it to about 14 MHz by itself. Room for up to 10 pF, to tune by hand")
wire(U3["1"], (152.4, 238.76)); wire(U3["8"], (121.92, 243.84), (121.92, 246.38), (152.4, 246.38)); label("LA", 109.22, 238.76); label("LB", 109.22, 243.84)
AE = part("L", "AE1", "Antenna: 6 turns of copper on the board, 2.3 uH", 152.4, 242.57, fp="NFC_antenna_21x53mm", tr=(157.48, 241.3), tv=(157.48, 243.84), bom=False)
box(238.76, 208.28, 350.52, 251.46, "5  Buttons (the Pico has the pull-up resistors inside)")
for ref, net, x, name in (("SW1", "BTN_A", 266.7, "previous page"), ("SW2", "BTN_B", 317.5, "next page")):
    s = part("SW_Push", ref, name, x, 236.22, fp="Panasonic_EVQPUL_EVQPUC", mpn="EVQPUL02K", maker="Panasonic", lcsc="C79175", tr=(x-5.08, 227.33), tv=(x-5.08, 229.87)); side(s["1"], net, -1); wire(s["2"], (x+7.62, 236.22), (x+7.62, 241.3)); power("GND", x+7.62, 241.3)
for i in (1, 2, 3): part("Fiducial", f"FID{i}", "Camera mark", 370.84, 165.1+7.62*i, fp="Fiducial_1mm_Mask2mm", bom=False)

# ---------- write the file ----------
ends = [p for w in wires for p in w]
def inside(p, a, b): return (a[0] == b[0] == p[0] and min(a[1], b[1]) < p[1] < max(a[1], b[1])) or (a[1] == b[1] == p[1] and min(a[0], b[0]) < p[0] < max(a[0], b[0]))
for q in sorted(set(ends + pins_at)):
    mid = sum(inside(q, a, b) for a, b in wires)
    if mid and (q in ends or q in pins_at) or ends.count(q) + pins_at.count(q) >= 3 and ends.count(q):
        out.append(f'(junction (at {F(q[0])} {F(q[1])}) (diameter 0) (color 0 0 0 0) (uuid "{uid(f"j{q}")}"))')
for a, b in wires: out.append(f'(wire (pts (xy {F(a[0])} {F(a[1])}) (xy {F(b[0])} {F(b[1])})) (stroke (width 0) (type default)) (uuid "{uid(f"w{a}{b}")}"))')
libs = "\n".join(LIB[k].replace(f'(symbol "{k}"', f'(symbol "parts:{k}"', 1) for k in used)
(HERE/"badge.kicad_sch").write_text(f'(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0") (uuid "{ROOT}") (paper "A3")\n(title_block (title "Engineer badge with NFC") (date "2026-12-25") (rev "1") (comment 1 "E-paper, NFC, Raspberry Pi Pico") (comment 2 "Designed by Claude"))\n(lib_symbols\n{libs}\n)\n' + "\n".join(out) + '\n(sheet_instances (path "/" (page "1")))\n(embedded_fonts no))\n', encoding="utf8")
for f, k in (("sym-lib-table", "sym"), ("fp-lib-table", "fp")):
    (HERE/f).write_text(f'({k}_lib_table\n  (version 7)\n  (lib (name "parts")(type "KiCad")(uri "${{KIPRJMOD}}/parts.{"kicad_sym" if k == "sym" else "pretty"}")(options "")(descr ""))\n)\n', encoding="utf8")
print(len(out), "items,", len([o for o in out if o.startswith("(symbol")]), "symbols")
