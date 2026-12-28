"""Builds the board badge.kicad_pcb from the circuit, from scratch each time. Run: cad run make-board.py   (first make-shapes.py and make-circuit.py)
Seen from the parts side = back of the badge. Millimetres, x right, y down, 0/0 = top left corner. Front view: x = 94 - x."""
import json, math, pathlib, uuid
from copy import deepcopy
from cad import kicad_pcb, kicad_sch
from cad.kicad import route
from kicode.board_types import Track, Via, Zone
from kicode.geometry import Angle, Vector2
from kicode.proto.board.board_types_pb2 import BoardLayer
from kicode.util.units import from_mm
O, W, H = 50, 94, 60                                            # O: where the board sits on KiCad's page
F = lambda v: f"{round(v+O, 4):g}"
n = 0
def uid():
    global n; n += 1; return f'(uuid "{uuid.uuid5(uuid.NAMESPACE_URL, f"badge-board-{n}")}")'
g = []
def seg(a, b, layer="Edge.Cuts", w=.1): g.append(f'(gr_line (start {F(a[0])} {F(a[1])}) (end {F(b[0])} {F(b[1])}) (stroke (width {w}) (type solid)) (layer "{layer}") {uid()})')
def arc(a, c, b, layer="Edge.Cuts", w=.1):                      # quarter (or less) circle from a to b round c
    m = ((a[0]+b[0])/2-c[0], (a[1]+b[1])/2-c[1]); r = math.dist(a, c)/math.hypot(*m); g.append(f'(gr_arc (start {F(a[0])} {F(a[1])}) (mid {F(c[0]+m[0]*r)} {F(c[1]+m[1]*r)}) (end {F(b[0])} {F(b[1])}) (stroke (width {w}) (type solid)) (layer "{layer}") {uid()})')
# outline with a notch on the left: the screen's ribbon (14.3 mm, its last 6 mm stiff) folds round the edge there and goes 1.6 mm into J1.
# Fold = 14.3-6-(glass edge 5.8 to end of the stiff part 1.7) = 4.2 mm, for 2.8 mm from front to back, so it stays inside the board's outline
seg((3,0),(91,0)); arc((91,0),(91,3),(94,3)); seg((94,3),(94,59)); arc((94,59),(93,59),(93,60)); seg((93,60),(1,60)); arc((1,60),(1,59),(0,59)); seg((0,59),(0,31.9))
arc((0,31.9),(1,31.9),(1,30.9)); seg((1,30.9),(1.4,30.9)); arc((1.4,30.9),(1.4,30.1),(2.2,30.1)); seg((2.2,30.1),(2.2,15.4)); arc((2.2,15.4),(1.4,15.4),(1.4,14.6)); seg((1.4,14.6),(1,14.6)); arc((1,14.6),(1,13.6),(0,13.6)); seg((0,13.6),(0,3)); arc((0,3),(3,3),(3,0))
# slot for the lanyard, 14 x 3 mm
seg((41.5,2.4),(52.5,2.4)); arc((52.5,2.4),(52.5,3.9),(54,3.9)); arc((54,3.9),(52.5,3.9),(52.5,5.4)); seg((52.5,5.4),(41.5,5.4)); arc((41.5,5.4),(41.5,3.9),(40,3.9)); arc((40,3.9),(41.5,3.9),(41.5,2.4))
zone = lambda layer: f'(zone (net 1) (net_name "GND") (layer "{layer}") {uid()} (name "GND {layer[0]}") (hatch edge 0.5) (connect_pads (clearance 0.25)) (min_thickness 0.25) (filled_areas_thickness no) (fill (thermal_gap 0.3) (thermal_bridge_width 0.45)) (polygon (pts {" ".join(f"(xy {F(x)} {F(y)})" for x, y in ((.3,.3),(67.5,.3),(67.5,59.7),(.3,59.7)))})))'
g += [zone("F.Cu"), zone("B.Cu")]
import runpy; g += runpy.run_path("print.py", {"O": O})["g"] if pathlib.Path("print.py").exists() else []
STACK = '(layer "F.SilkS" (type "Top Silk Screen") (color "White")) (layer "F.Paste" (type "Top Solder Paste")) (layer "F.Mask" (type "Top Solder Mask") (color "Black") (thickness 0.01)) (layer "F.Cu" (type "copper") (thickness 0.035)) (layer "dielectric 1" (type "core") (thickness 1.51) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02)) (layer "B.Cu" (type "copper") (thickness 0.035)) (layer "B.Mask" (type "Bottom Solder Mask") (color "Black") (thickness 0.01)) (layer "B.Paste" (type "Bottom Solder Paste")) (layer "B.SilkS" (type "Bottom Silk Screen") (color "White")) (copper_finish "HAL lead-free") (dielectric_constraints no)'
LAYERS = '(0 "F.Cu" signal) (2 "B.Cu" signal) (13 "F.Paste" user) (15 "B.Paste" user) (5 "F.SilkS" user "F.Silkscreen") (7 "B.SilkS" user "B.Silkscreen") (1 "F.Mask" user) (3 "B.Mask" user) (17 "Dwgs.User" user "User.Drawings") (19 "Cmts.User" user "User.Comments") (25 "Edge.Cuts" user) (27 "Margin" user) (31 "F.CrtYd" user "F.Courtyard") (29 "B.CrtYd" user "B.Courtyard") (35 "F.Fab" user) (33 "B.Fab" user)'
pathlib.Path("badge.kicad_pcb").write_text(f'(kicad_pcb (version 20241229) (generator "pcbnew") (generator_version "9.0") (general (thickness 1.6) (legacy_teardrops no)) (paper "A4")\n(title_block (title "Engineer badge with NFC") (date "2026-12-25") (rev "1"))\n(layers {LAYERS})\n(setup (stackup {STACK}) (pad_to_mask_clearance 0) (allow_soldermask_bridges_in_footprints no) (tenting front back) (aux_axis_origin {F(0)} {F(H)}) (grid_origin {F(0)} {F(0)}))\n(net 0 "") (net 1 "GND")\n' + "\n".join(g) + "\n)\n", encoding="utf8")
cls = lambda name, w, pr: {"name": name, "priority": pr, "clearance": .18, "track_width": w, "via_diameter": .6, "via_drill": .3, "microvia_diameter": .3, "microvia_drill": .1, "diff_pair_gap": .25, "diff_pair_width": .2, "diff_pair_via_gap": .25, "line_style": 0, "bus_width": 12, "wire_width": 6, "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)"}
POWER = ["+3V3", "VBUS", "/BAT", "/BATT+", "/VSW", "/VSYS"]
pathlib.Path("badge.kicad_pro").write_text(json.dumps({"meta": {"filename": "badge.kicad_pro", "version": 3}, "board": {"design_settings": {"rules": {"min_clearance": .15, "min_track_width": .2, "min_via_diameter": .5, "min_via_annular_width": .15, "min_through_hole_diameter": .3, "min_hole_to_hole": .25, "min_hole_clearance": .25, "min_copper_edge_clearance": .4, "min_text_height": .8, "min_text_thickness": .15, "solder_mask_to_copper_clearance": 0, "min_connection": .2}}},
    "net_settings": {"meta": {"version": 4}, "classes": [cls("Default", .2, 2147483647), cls("Power", .5, 0)], "netclass_patterns": [{"netclass": "Power", "pattern": p} for p in POWER]}}, indent=1))

PLACE = {  # part: x, y, turn
 "J1": (7.87,22.3,270), "U1": (25.5,47.9,90), "J2": (61.3,41.6,180), "SW3": (56.5,58.1,0), "SW1": (62,2.25,0), "SW2": (32,2.25,0), "J3": (31.85,34.4,90), "AE1": (82,30,0),
 "C5": (13.3,20.75,0), "C6": (13.3,19.1,0), "C7": (13.3,17.6,0), "C8": (13.3,16.1,0), "C10": (13.3,13.7,0), "C12": (13.3,11.3,0), "C13": (13.3,24.6,0), "C14": (13.3,26.1,0), "C9": (17,15.7,270), "C11": (17,11.7,90),
 "L1": (21.5,20,0), "C3": (17,20.2,270), "D1": (21.2,14.9,0), "D3": (21.2,12.4,180), "D2": (24,9.9,0), "C4": (25.6,13.65,90), "Q3": (22.6,25.2,90), "R7": (25.4,26.1,0), "R6": (18.6,28.9,270),
 "Q2": (2.8,34.25,90), "R1": (3.3,31.55,0), "U2": (9.6,33.1,180), "C1": (6.4,32.2,270), "R2": (6,35,180), "C2": (13.2,32.2,90), "R3": (11.9,35.6,0), "D4": (15.2,35.6,180),
 "Q1": (59.3,48.6,0), "Q4": (55.6,47.6,90), "U3": (64.8,50.6,270), "C16": (69,50.6,270), "C15": (64.2,55.2,0), "R4": (61.2,53.4,0), "R5": (60.9,51.3,0), "FID1": (3.5,6.5,0), "FID2": (69.5,5,0), "FID3": (69.5,57.3,0)}
T = [  # tracks drawn by hand: net, side, width, points
 # antenna and NFC chip
 ("/LA","F",.4,(65.775,48.45),(71.7,48.45)), ("/LA","F",.4,(69,48.45),(69,49.825)), ("/LB","F",.4,(65.775,52.75),(70.4,52.75)), ("/LB","F",.4,(69,52.75),(69,51.375)), ("/LB","B",.4,(70.4,52.75),(71.85,51.3),(76.5,51.3)),
 ("/SDA","F",.2,(63.825,52.75),(63.175,53.4),(61.975,53.4)), ("/SCL","F",.2,(64.475,48.45),(64.475,50.3),(63.475,51.3),(61.675,51.3)), ("/FD","F",.2,(63.825,48.45),(63.825,48.975),(62.9,49.9)),
 ("+3V3","F",.3,(64.475,52.75),(64.475,54.15),(63.425,55.2),(61.1,55.2),(60.425,54.525),(60.425,53.4),(60.125,53.1),(60.125,51.3)),
 # the screen's pump: short and wide
 ("/PSW","F",.6,(23.025,20),(23.025,15.075),(22.85,14.9),(25.6,14.9)), ("/PSW","F",.6,(23.025,21),(23.025,21.9),(22.6,22.325),(22.6,24.31)), ("/PUMP","F",.6,(22.85,12.4),(25.6,12.4),(25.6,9.9)),
 ("+3V3","F",.5,(17,19.25),(19.975,19.25)), ("+3V3","F",.5,(18.5,18),(18.5,19.25)),
 ("/RESE","F",.25,(9.12,27.05),(19.35,27.05),(21.2,25.2),(23.25,25.2),(23.25,26.0875),(24.575,26.0875)), ("/GDR","F",.2,(9.12,27.55),(18.05,27.55),(18.6,28.1),(20.4,28.1),(21.95,26.55),(21.95,26.0875)),
 # the screen's ribbon plug to its capacitors
 ("/VCOM","F",.2,(9.12,16.55),(9.5,16.55),(9.7,16.35),(9.7,11.5),(9.9,11.3),(12.525,11.3)), ("/VGL","F",.2,(9.12,17.05),(9.9,17.05),(10.1,16.85),(10.1,12.6),(10.225,12.475),(17,12.475),(19.475,12.475),(19.55,12.4)),
 ("/VSL","F",.2,(9.12,17.55),(10.3,17.55),(10.5,17.35),(10.5,13.9),(10.7,13.7),(12.525,13.7)), ("/VGH","F",.2,(9.12,18.05),(10.7,18.05),(10.9,17.85),(10.9,15.1),(11.1,14.9),(19.55,14.9)),
 ("/VSH1","F",.2,(9.12,18.55),(11.1,18.55),(11.3,18.35),(11.3,16.3),(11.5,16.1),(12.525,16.1)), ("/VPP","F",.2,(9.12,19.05),(11.5,19.05),(11.7,18.85),(11.7,17.8),(11.9,17.6),(12.525,17.6)), ("/VDD","F",.2,(9.12,19.55),(12.075,19.55),(12.525,19.1)),
 ("GND","F",.2,(9.12,20.05),(9.95,20.05),(10.1,20.2)), ("GND","F",.2,(9.12,24.55),(9.6,24.55),(10.35,25.3),(10.35,25.45)), ("/BUSY","F",.2,(9.12,24.05),(9.75,24.05),(10.35,24.65),(10.55,24.65)), ("/RST","F",.2,(9.12,23.55),(10.2,23.55),(10.5,23.85)), ("/DC","F",.2,(9.12,23.05),(11,23.05),(11.35,23.4)), ("+3V3","F",.25,(9.12,21.05),(12.3,21.05)), ("+3V3","F",.25,(9.12,20.55),(9.5,20.55),(10,21.05)), ("+3V3","F",.3,(11.4,20.2),(11.95,20.75),(12.525,20.75)), ("GND","F",.4,(16.5,21.15),(15.7,21.15),(15.3,20.75)), ("/DIN","F",.2,(9.12,21.55),(14.9,21.55),(15.2,21.85)), ("/CLK","F",.2,(9.12,22.05),(13.85,22.05),(14.3,22.5)), ("/CS","F",.2,(9.12,22.55),(12.85,22.55),(13.3,23)),
 ("/VSH2","F",.2,(9.12,26.05),(10.6,26.05),(12.05,24.6),(12.525,24.6)), ("/EP4","F",.2,(9.12,26.55),(11.6,26.55),(12.05,26.1),(12.525,26.1)),
 # power: battery -> Q1 -> BAT -> switch -> VSW -> Q2 -> VSYS, and USB -> charger
 ("/BATT+","F",.7,(62.3,44.45),(62.3,47),(60.7,48.6),(60.2375,48.6)), ("/BAT","F",.6,(58.3625,49.55),(57.7125,50.2),(54.05,50.2),(53.4,49.55),(53.4,33.5),(52.8,32.9),(13.275,32.9),(13.2,32.975)), ("/BAT","F",.6,(56.55,48.54),(56.55,50.2)), ("/BAT","F",.3,(58.3625,49.55),(58.75,49.9375),(58.75,56.15)), ("/BAT","F",.5,(13.2,32.975),(12.375,32.15),(10.7375,32.15)),
 ("/VSW","F",.6,(55.6,46.66),(55.6,45.5),(54.5,44.4),(54.5,32.6),(53.9,32),(18.4,32),(16.8,30.4),(5.65,30.4),(5.05,31),(5.05,32.65),(4.3875,33.3125),(2.8,33.3125)),
 ("/VSYS","F",.6,(3.75,35.1875),(3.75,35.9),(3.91,36.06),(3.91,38.2)), ("VBUS","F",.4,(1.37,38.2),(1.37,36.15),(1.85,35.67),(1.85,34.45),(1.2,33.8),(1.2,32.375),(2.025,31.55),(2.525,31.55)), ("VBUS","B",.4,(1.2,32.6),(6.2,32.6),(7.45,31.35)),
 ("VBUS","F",.4,(6.4,31.425),(7.375,31.425),(7.45,31.35),(8.25,32.15),(8.4625,32.15)), ("VBUS","F",.25,(8.4625,32.15),(9.6,32.15),(9.6,35.3),(9.9,35.6),(11.125,35.6)),
 ("/CHG","F",.2,(10.7375,34.05),(12,34.05),(12.15,34.2),(15.4,34.2),(15.9875,34.7875),(15.9875,35.6)), ("/PROG","F",.2,(8.4625,34.05),(7.725,34.05),(6.775,35)), ("Net-(D4-A)","F",.2,(12.675,35.6),(14.4125,35.6)),
 ("+3V3","F",.5,(11.53,38.2),(11.53,40.6)), ("+3V3","B",.5,(11.53,40.6),(8.6,37.67),(8.6,19.9),(9.1,19.4),(10.6,19.4),(11.4,20.2),(11.65,19.95),(16.55,19.95),(18.5,18)),
 ("/BTN_A","F",.2,(59.375,1.4),(60.5,1.4),(61.35,2.25),(62.65,2.25),(63.5,1.4),(64.625,1.4)), ("/BTN_B","F",.2,(29.375,1.4),(30.5,1.4),(31.35,2.25),(32.65,2.25),(33.5,1.4),(34.625,1.4))]
for x, y, x2 in ((14.075,11.3,15.3),(14.075,13.7,15.3),(14.075,16.1,15.3),(14.075,17.6,15.3),(14.075,19.1,15.3),(14.075,20.75,15.3),(14.075,24.6,15.3),(14.075,26.1,15.3),(22.35,9.9,20.9),(26.175,26.1,27.4),(10.7375,33.1,11.95)): T.append(("GND","F",.4,(x,y),(x2,y)))
VIAS = [("/LB",70.4,52.75), ("/BUSY",10.55,24.65), ("/RST",10.5,23.85), ("/DC",11.35,23.4), ("/FD",62.9,49.9), ("+3V3",18.5,18), ("+3V3",11.4,20.2), ("/DIN",15.2,21.85), ("/CS",13.3,23), ("+3V3",11.53,40.6), ("VBUS",1.2,32.6), ("VBUS",7.45,31.35)] + [("GND",x,y) for x, y in (
 (10.1,20.2),(10.35,25.45),(15.3,11.3),(15.3,13.7),(15.3,16.1),(15.3,17.6),(15.3,19.1),(15.3,20.75),(15.3,24.6),(15.3,26.1),(20.9,9.9),(27.4,26.1),(17,17.7),(17,9.6),(19.9,29.7),(11.95,33.1),(5.9,34),(14.4,31.4),(3.6,29.7),(54.25,54.7),(58.9,45.2),(65.125,47.1),(66.2,55.2),(59.375,4.6),(64.625,4.6),(29.375,4.6),(34.625,4.6))]
PLAN = [("J3.2","U1.27"),("J3.3","U1.26"),("J3.4","U1.25"),("J3.5","U1.24"),("J3.7","U1.22"),("J3.8","U1.21"), ("J1.12","J3.8"),"/BTN_A","/BTN_B",("J1.14","J3.4"),("J1.10","J3.3"),("J1.11","J3.7"),("J1.13","J3.5"),("J1.9","J3.2"), "/GATE", "/SDA", "/SCL", "/FD", {"net": "+3V3", "width": .3}]
L = {"F": BoardLayer.BL_F_Cu, "B": BoardLayer.BL_B_Cu}; V = lambda x, y: Vector2.from_xy_mm(x+O, y+O)
def place(f, x, y, a):                                          # a part's own keep-out zones must stay as they are in the library
    z = [i for i in f.definition.items if isinstance(i, Zone)]; o = [deepcopy(i.proto.outline) for i in z]
    f.position = V(x, y); f.orientation = Angle.from_degrees(a)
    for i, k in zip(z, o): i.proto.outline.CopyFrom(k)
if __name__ == "__main__":
    (net,) = kicad_sch.export("badge.kicad_sch", "netlist", "tmp").written
    with kicad_pcb.edit("badge.kicad_pcb") as b:
        print("\n".join(l for l in str(b.import_netlist(str(net)).report).splitlines() if "warn" in l.lower() or "error" in l.lower()))
        fps = {f.reference_field.text.value: f for f in b.get_footprints()}
        assert set(fps) == set(PLACE), set(fps) ^ set(PLACE)
        for r, p in PLACE.items(): place(fps[r], *p)
        for f in fps.values(): f.reference_field.visible = f.value_field.visible = False   # the names stay in the assembly drawing
        b.update_items(list(fps.values()))
        nets = {x.name: x for x in b.get_nets()}; new = []
        for name, la, w, *pts in T:
            for p, q in zip(pts, pts[1:]):
                t = Track(); t.start, t.end, t.width, t.layer, t.net = V(*p), V(*q), from_mm(w), L[la], nets[name]; new.append(t)
        for name, x, y in VIAS:
            v = Via(); v.position, v.diameter, v.drill_diameter, v.net = V(x, y), from_mm(.6), from_mm(.3), nets[name]; new.append(v)
        b.create_items(new)
        if PLAN:
            r = route(b, PLAN, layers={"F.Cu": 1.2, "B.Cu": 1}, via_cost=1.5); print("\n".join(r.human_lines()))
        b.refill_zones()
    print("copper that changed its net:", b.net_changes)
    # ground vias all over, wherever both sides have room (not behind the title on the front)
    d = kicad_pcb.read("badge.kicad_pcb"); near = lambda p, a, b, m: math.dist(p, (a[0]+(t := max(0, min(1, ((p[0]-a[0])*(b[0]-a[0])+(p[1]-a[1])*(b[1]-a[1]))/((b[0]-a[0])**2+(b[1]-a[1])**2 or 1))))*(b[0]-a[0]), a[1]+t*(b[1]-a[1]))) < m
    ring = lambda p, q, m: any(near(p, a, z, m) for a, z in zip(q, q[1:]+q[:1])) or sum((a[1] > p[1]) != (z[1] > p[1]) and p[0] < (z[0]-a[0])*(p[1]-a[1])/(z[1]-a[1])+a[0] for a, z in zip(q, q[1:]+q[:1])) % 2
    free = lambda p: not (any(near(p, a, z, .9) for q in d.outline for a, z in zip(q, q[1:]+q[:1])) or any(ring(p, q.polygon, .55) for q in d.pads) or any(near(p, q.points[0], q.points[-1], q.width/2+.55) for q in d.tracks if q.net != "GND") or any(math.dist(p, q.at) < .95 for q in d.vias) or any(math.dist(p, q.at) < q.diameter/2+.7 for q in d.holes))
    grid = [(1.6+4.6*i, 1.6+4.7*j) for i in range(15) for j in range(13)]
    grid = [p for p in grid if p[0] < 66.9 and not (12 < p[0] < 59 and 40.5 < p[1] < 54.5) and not any(abs(p[0]-x) < w and abs(p[1]-y) < 1.6 for x, y, w in ((62.1,58,2.6),(51.4,58,2),(4.5,47.9,4.2),(62,5.3,1.8),(32,5.3,1.8),(16.4,2.6,6),(16.4,6,11))) and free((p[0]+O, p[1]+O))]
    with kicad_pcb.edit("badge.kicad_pcb") as b:
        gnd = next(x for x in b.get_nets() if x.name == "GND"); new = []
        for x, y in grid: v = Via(); v.position, v.diameter, v.drill_diameter, v.net = V(x, y), from_mm(.6), from_mm(.3), gnd; new.append(v)
        b.create_items(new); b.refill_zones()
    print(len(grid), "more ground vias; copper that changed its net:", b.net_changes)
