"""Second look at the circuit: every connection as the data sheets ask for it, written down separately from make-circuit.py.
Run: cad run check-circuit.py   (sources: Waveshare 2.13 inch V4 spec, Pico data sheet, NT3H2x11, MCP73831, Si1308EDL, DMG2305UX, MBR0530)"""
from cad import kicad_sch
s = kicad_sch.read("badge.kicad_sch"); have = {}
for p in s.pins:
    if not p.ref.startswith("#"): have.setdefault(p.net or f"nc {p.ref}.{p.number}", set()).add(f"{p.ref}.{p.number}")
WANT = [x.split() for x in """
U1.36 J1.15 J1.16 J3.1 C5.1 C3.1 L1.* U3.6 C15.1 R4.1 R5.1
U1.40 U2.4 C1.1 R1.1 Q2.1 R3.1
U1.39 Q2.2
Q4.3 Q2.3
Q4.1 SW3.2
Q1.2 Q4.2 SW3.3 U2.3 C2.1
J2.1 Q1.3
U2.5 R2.1
U2.1 D4.1
D4.2 R3.2
U1.25 J1.14 J3.4
U1.24 J1.13 J3.5
U1.21 J1.12 J3.8
U1.22 J1.11 J3.7
U1.26 J1.10 J3.3
U1.27 J1.9 J3.2
U1.31 SW1.1
U1.32 SW2.1
U1.16 U3.5 R4.2
U1.17 U3.3 R5.2
U1.19 U3.4
U3.1 C16.1 AE1.*
U3.8 C16.2 AE1.*
J1.2 Q3.1 R6.1
J1.3 Q3.2 R7.1
Q3.3 L1.* D1.2 C4.1
D1.1 J1.21 C9.1
C4.2 D2.2 D3.1
D3.2 J1.23 C11.1
J1.4 C14.1
J1.5 C13.1
J1.18 C6.1
J1.19 C7.1
J1.20 C8.1
J1.22 C10.1
J1.24 C12.1
SW3.1 U1.3 U1.8 U1.13 U1.18 U1.23 U1.28 U1.33 U1.38 J1.8 J1.17 J1.MP J2.2 J2.MP J3.6 Q1.1 U2.2 U3.2 SW1.2 SW2.2 D2.1 R1.2 R2.2 R6.2 R7.2 C1.2 C2.2 C3.2 C5.2 C6.2 C7.2 C8.2 C9.2 C10.2 C11.2 C12.2 C13.2 C14.2 C15.2
""".strip().splitlines()]
bad = 0; seen = set()
for w in WANT:
    fixed = {x for x in w if "*" not in x}; net = [k for k, v in have.items() if fixed <= v]
    if len(net) != 1: bad += 1; print("NOT JOINED:", w, "->", {x: [k for k, v in have.items() if x in v] for x in fixed}); continue
    rest = have[net[0]]-fixed; stars = {x[:-2] for x in w if "*" in x}
    if {x.split(".")[0] for x in rest} != stars or len(rest) != len(stars): bad += 1; print("TOO MANY OR TOO FEW:", net[0], rest, stars)
    seen.add(net[0])
free = {x for k, v in have.items() if k not in seen for x in v}
WANT_FREE = {"J1.1", "J1.6", "J1.7", "U3.7"} | {f"U1.{i}" for i in (1,2,4,5,6,7,9,10,11,12,14,15,20,29,30,34,35,37)}
if free != WANT_FREE: bad += 1; print("loose pins differ:", free ^ WANT_FREE)
assert have and {"L1.1", "L1.2"} <= {x for v in have.values() for x in v}
print(len(WANT), "nets and", len(WANT_FREE), "free pins compared,", bad, "differences"); raise SystemExit(bool(bad))
