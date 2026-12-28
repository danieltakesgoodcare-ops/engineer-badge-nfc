"""The mistake from NXP's errata sheet (rev. 4.1, October 30, 2025), on main's pretend chip: a phone comes near in the middle of a READ, and the chip takes it for a WRITE.
python test-nfc.py            tests the nfc.py in this folder
python test-nfc.py <folder>   tests the nfc.py of another folder, like "../2 - put the program on it"
It borrows the stand-ins of board/test-program.py and changes no file."""
import sys, os, shutil, tempfile
from pathlib import Path
me = Path(__file__).resolve().parent; here = me.parent / "board"
work = Path(tempfile.mkdtemp()); shutil.copytree(me.parent / "2 - put the program on it", work / "p")
shutil.copy(Path(sys.argv[1] if len(sys.argv) > 1 else me).resolve() / "nfc.py", work / "p" / "nfc.py"); folder = str(work / "p")
src = (here / "test-program.py").read_text(encoding="utf-8")
src = src.replace('str(HERE.parent / "2 - put the program on it")', repr(folder)).split("# ---- the NFC chip")[0]
src = src.replace("time.sleep_ms, time.ticks_ms", "time.sleep_us = lambda us: None\ntime.sleep_ms, time.ticks_ms")
src = src.replace('PINS = Clock(), {26: 0, 27: 1}', 'PINS = Clock(), {26: 0, 27: 1, 14: 1}')
sys.argv = [str(here / "test-program.py")]; g = {"__name__": "t", "__file__": sys.argv[0]}
exec(compile(src, sys.argv[0], "exec"), g)
Chip, clock, nfc, PINS, phone_opens = (g[k] for k in ("Chip", "clock", "nfc", "PINS", "phone_opens"))

class Real(Chip):
    """Adds the mistake: at the given call a phone comes near, and that READ becomes a WRITE of what is on the empty line, all ones."""
    trip = 0
    def readfrom(self, addr, n):
        if self.calls + 1 == self.trip:
            self.calls += 1; PINS[14] = 0; self.phone = True; self.gone = clock.ms + 700
            if addr != self.addr: raise OSError(5)
            if self.at == 0: self.addr = 0x7F; self.mem[10:16] = b"\xFF" * 6
            elif self.at == 0x38: self.mem[0x380:0x390] = b"\xFF" * 16
            elif self.at <= 0x37: self.mem[self.at * 16:self.at * 16 + 16] = b"\xFF" * 16
            return b"\xFF" * n
        return super().readfrom(addr, n)
    def _reach(self, addr):
        if self.phone and clock.ms >= getattr(self, "gone", 0): self.phone = False; PINS[14] = 1
        super()._reach(addr)
    def settle(self):
        if self.phone and clock.ms >= getattr(self, "gone", 0): self.phone = False; PINS[14] = 1

A, B = "https://www.example.com/me", "https://example.com/second/longer/link"
def finish(c, link):
    """what main.py does: once a second until the chip has it, here for a minute at most"""
    for n in range(60):
        c.settle()
        if nfc.sync(c, link): return n + 1
        clock.sleep(1000)
bad = tried = 0; lost = []
for old in (None, A, B):
    k = 0
    while True:
        k += 1; c = Real(); PINS[14] = 1
        if hasattr(nfc, "misses"): nfc.misses[0] = 0
        if old: finish(c, old)
        start = c.calls; c.trip = c.calls + k
        n = finish(c, A)
        if c.calls < c.trip: break
        if c.calls >= c.trip and not PINS[14]: clock.sleep(1000); c.settle(); n = finish(c, A)
        tried += 1
        if not n or phone_opens(c) != A or c.addr != 0x55: bad += 1; lost.append((old and old[-6:], k, "address now 0x%02X" % c.addr, phone_opens(c)))
print(f"{tried} moments tried: {tried - bad} fine, {bad} the chip stays lost", lost[:6])
