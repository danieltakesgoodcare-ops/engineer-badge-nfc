"""Tests the badge's program on this laptop: python test-program.py [picture.png]

Stand-ins play the Pico, the screen, a phone and the NFC chip (after NXP's data sheet NT3H2111_2211 rev. 3.2).
MicroPython's own letters (font_petme128_8x8.h, MIT) draw the pages, so the picture shows what the screen will show.
"""
import builtins, os, re, sys, time, types
from pathlib import Path
import cv2
import numpy as np

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "2 - put the program on it"))
os.chdir(os.environ["TEMP"])                                    # page.txt lands here, not in the project
Path("page.txt").unlink(missing_ok=True)


class Stop(Exception): pass


class Clock:
    ms, timers, plan = 0, [], []                                # plan: [(at ms, what to do)]
    def sleep(self, ms):
        end = self.ms + ms
        while self.ms < end:
            self.ms += min(10, end - self.ms)
            for t in self.timers: t(None)
            while self.plan and self.plan[0][0] <= self.ms: self.plan.pop(0)[1]()


clock, PINS = Clock(), {14: 1, 26: 0, 27: 1}                           # button A held: main.py stays quiet when it is imported


class Pin:
    IN, OUT, PULL_UP = 0, 1, 2
    def __init__(self, n, mode=0, pull=None, value=0): self.n = n; PINS.setdefault(n, value)
    def value(self): return PINS[self.n]
    def __call__(self, v): PINS[self.n] = v


class Panel:                                                    # the screen's memory, as its driver chip fills it
    def __init__(self, *a, **k): self.cmd, self.ram = None, b""
    def write(self, d):
        assert PINS[16] == 0, "CS must be low"
        if PINS[17] == 0: self.cmd = d[0]
        elif self.cmd == 0x24: Panel.ram = bytes(d)


class Chip:
    """The NFC chip. I2C sees blocks of 16 bytes, a phone sees pages of 4."""
    def __init__(self):
        self.mem = bytearray(os.urandom(0x3A * 16))             # what a new chip holds isn't defined ...
        self.mem[0:16] = bytes([4, 0x51, 0x62, 0x73, 0x14, 0x25, 0x36, 0, 0x44, 0]) + bytes(6)     # ... but here: not yet a tag
        self.mem[0x388:0x3A0] = bytes(7) + b"\xFF" + bytes(4) + b"\xFF" * 4 + bytes(8)             # no lock bits, no password
        self.addr, self.free_at, self.phone, self.calls, self.fail_at, self.log, self.seen = 0x55, 0, False, 0, 0, [], []
    def _reach(self, addr):
        self.calls += 1
        if self.calls == self.fail_at or self.phone or addr != self.addr or clock.ms < self.free_at: raise OSError(5)
    def writeto(self, addr, b):
        self._reach(addr)
        self.at = b[0]
        if len(b) == 1: return
        assert len(b) == 17, "the chip takes whole blocks"
        assert self.at <= 0x39, "block 3Ah can lock the chip for good"
        new = bytearray(b[1:])
        if self.at == 0: self.addr = new[0] >> 1; new[:10] = self.mem[:10]      # byte 0 sets the address, 1 to 9 can't change
        self.mem[self.at * 16:self.at * 16 + 16] = new
        self.free_at = clock.ms + 4.5
        self.log.append(self.at); self.seen.append(phone_opens(self))
    def readfrom(self, addr, n):
        self._reach(addr)
        b = bytearray(self.mem[self.at * 16:self.at * 16 + n])
        if self.at == 0x39: b[4:10] = bytes(6)                  # the password always reads as 0
        return bytes(b)
    def page(self, p): return bytes(self.mem[p * 4:p * 4 + 4])
    def phone_may_write(self, p): return p < self.mem[0x38F] or p == 0xE2        # E2h, lock bits: never behind the password


def phone_opens(chip):
    """What a phone makes of the tag, by the NFC Forum's rules: None no tag, "" empty, else the link."""
    cc = chip.page(3)
    if cc[0] != 0xE1 or cc[1] >> 4 != 1 or chip.mem[0x390] & 0x80: return None
    area, i = b"".join(chip.page(p) for p in range(4, 4 + cc[2] * 2)), 0
    while i < len(area) and area[i] != 0xFE:
        if area[i] == 0: i += 1; continue
        kind, n, i = area[i], area[i + 1], i + 2
        if n == 255: n, i = area[i] * 256 + area[i + 1], i + 2
        if kind == 3:
            r = area[i:i + n]
            if not n: return ""
            if r[0] != 0xD1 or r[1] != 1 or r[3:4] != b"U" or r[2] + 4 != n: return "BROKEN"
            return ("", "http://www.", "https://www.", "http://", "https://")[r[4]] + r[5:].decode()
        i += n
    return None


FONT = [int(x, 16) for x in re.findall(r"0x(\w\w)", (HERE / "font_petme128_8x8.h").read_text().split("[] = {")[1])]


class FrameBuffer:                                              # MicroPython's framebuf, one bit per dot
    def __init__(self, buf, w, h, fmt): self.b, self.w, self.h, self.fmt = buf, w, h, fmt
    def pixel(self, x, y, c=None):
        if not (0 <= x < self.w and 0 <= y < self.h): return
        i, m = ((y * ((self.w + 7) // 8) + x // 8, 0x80 >> x % 8) if self.fmt == "HLSB" else (y // 8 * self.w + x, 1 << y % 8))
        if c is None: return 1 if self.b[i] & m else 0
        self.b[i] = self.b[i] | m if c else self.b[i] & ~m
    def fill_rect(self, x, y, w, h, c): [self.pixel(i, j, c) for j in range(y, y + h) for i in range(x, x + w)]
    def fill(self, c): self.fill_rect(0, 0, self.w, self.h, c)
    def rect(self, x, y, w, h, c):
        for a in ((x, y, w, 1), (x, y + h - 1, w, 1), (x, y, 1, h), (x + w - 1, y, 1, h)): self.fill_rect(*a, c)
    def text(self, s, x, y, c=1):
        for k, ch in enumerate(s):
            for j in range(8):
                for i in range(8):
                    if FONT[(ord(ch) - 32) * 8 + i] >> j & 1: self.pixel(x + k * 8 + i, y + j, c)


chip = Chip()
def I2C(n, sda, scl, freq): assert (n, sda.n, scl.n) == (0, 12, 13); return chip
def module(name, **what): sys.modules[name] = types.SimpleNamespace(**what)
module("machine", Pin=Pin, SPI=Panel, I2C=I2C, Timer=lambda period, callback: clock.timers.append(callback),
       ADC=lambda n: types.SimpleNamespace(read_u16=lambda: int(3.98 / 3 / 3.3 * 65535)))
module("framebuf", FrameBuffer=FrameBuffer, MONO_HLSB="HLSB", MONO_VLSB="VLSB")
module("micropython", viper=lambda f: f)
builtins.ptr8 = bytearray
time.sleep_us = lambda us: None
time.sleep_ms, time.ticks_ms, time.ticks_diff = clock.sleep, lambda: int(clock.ms), lambda a, b: a - b

import main, nfc, pages, qr
from epd import EPD, W, H

passed = 0
def check(what, ok):
    global passed
    if not ok: sys.exit("FAILED: " + what)
    passed += 1; print("ok  ", what)
def until_done(c, link):                                        # the program asks again until the chip has it
    for n in range(1, 5):
        if nfc.sync(c, link): return n
def scan(img): return cv2.QRCodeDetector().detectAndDecode(img)[0]

# ---- the NFC chip
A, C = "https://www.example.com/me", "https://example.com/a/much/longer/link/that/takes/five/blocks?and=more&letters=here"
c = Chip(); uid, lock = bytes(c.mem[:10]), bytes(c.mem[10:12])
until_done(c, A)
check("a brand-new chip: a phone opens the link", phone_opens(c) == A)
check("the chip keeps its address, serial number and lock bits", c.addr == 0x55 and c.mem[:10] == uid and c.mem[10:12] == lock)
check("on the way there a phone never saw rubbish", set(c.seen) <= {None, "", A})
check("strangers' phones can't change any page", not any(c.phone_may_write(p) for p in range(0xE8) if p != 0xE2) and c.mem[15] == 0x0F)
check("a random password, the Pico keeps full access", c.mem[0x394:0x398] not in (b"\xFF" * 4, bytes(4)) and c.mem[0x39C] == 0 == c.mem[0x390])
c.log.clear(); check("the same link again writes nothing", nfc.sync(c, A) and not c.log)
c.seen.clear(); until_done(c, C)
check("a new link: a phone sees the old one, nothing or the new one", phone_opens(c) == C and set(c.seen) <= {"", A, C} and 0 not in c.log and 0x39 not in c.log)
c.phone = True; busy = nfc.sync(c, A); c.phone = False
check("a phone is reading: no crash, later it works", not busy and until_done(c, A) and phone_opens(c) == A)
for old in (None, C):                                           # a phone or the switch cuts in at every single step
    k = 0
    while True:
        k += 1; c = Chip()
        if old: until_done(c, old)
        c.seen, c.fail_at = [], c.calls + k
        first = nfc.sync(c, A)
        if c.calls < c.fail_at: break
        clock.sleep(50)
        if first or not until_done(c, A) or phone_opens(c) != A or not set(c.seen) <= {None, "", old, A} or c.addr != 0x55: sys.exit(f"FAILED: cut at step {k}")
    check(f"cut off at any of {k - 1} steps ({'new chip' if not old else 'other link'}): it repairs itself", k > 5)
for link in ("http://www.a.de", "http://a.de", "https://a.de", "mailto:you@example.com", "https://a.de/" + "x" * 230):
    c = Chip(); until_done(c, link); assert phone_opens(c) == link, link
check("all kinds of links, up to 243 letters", True)
try: nfc.message("https://a.de/" + "x" * 300); check("a link that is too long says so", False)
except ValueError: check("a link that is too long says so", True)

# ---- the QR code
def picture(m, s=8): return np.kron(np.pad(1 - np.array(m, np.uint8), 4, constant_values=1) * 255, np.ones((s, s), np.uint8)).astype(np.uint8)
links = [("https://example.com/" + "abcdefghij" * 9)[:n] for n in range(12, 107)] + [A, C, "https://www.linkedin.com/in/your-name-here/"]
bad = [t for t in links if scan(picture(qr.matrix(t))) != t]
check(f"{len(links)} QR codes read back right, 12 to 106 letters", not bad)
try: qr.matrix("x" * 107); check("a link too long for the QR code says so", False)
except ValueError: check("a link too long for the QR code says so", True)

# ---- the pages
epd, shots = EPD(rotate=pages.ROTATE), []
for i, p in enumerate(pages.PAGES):
    main.draw(epd, i)
    img = np.unpackbits(np.frombuffer(bytes(epd.canvas), np.uint8).reshape(H, 32), axis=1)[:, :W]
    shots.append(255 - img * 255)
    if "qr" in p: check("the QR code on the screen opens the same link as the tap", scan(cv2.copyMakeBorder(cv2.resize(shots[-1], None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST), 60, 60, 60, 60, cv2.BORDER_CONSTANT, value=255)) == p.get("link", pages.LINK))
    epd.show()
    ram = np.unpackbits(np.frombuffer(Panel.ram, np.uint8).reshape(250, 16), axis=1)[:, :122]      # rows from the end without ribbon
    assert (np.rot90(ram, 1) == 1 - img).all(), "the picture is turned the wrong way for a ribbon on the right"
check(f"{len(shots)} pages, upright with the ribbon on the right", True)
wide = []; epd.big_text = lambda t, x, y, s=1, c=1: wide.append(x >= 0 and x + len(t) * 8 * s <= W)
main.draw_lines(epd, [("A VERY LONG NAME INDEED", 5), ("", 2), ("x", 2)], 0, W, 24, 110); del epd.big_text
check("text that is too wide gets smaller", all(wide))

# ---- the whole program, with buttons
def press(n): return [(0, lambda: PINS.update({n: 0})), (80, lambda: PINS.update({n: 1}))]
def stop(): raise Stop
def run(*events):
    clock.timers.clear(); PINS.update({26: 1, 27: 1}); shown.clear()
    clock.plan = [(clock.ms + at + d, f) for at, evs in events for d, f in evs]
    try: main.main()
    except Stop: pass
shown, real = [], main.draw
main.draw = lambda e, i: (shown.append(i), real(e, i))
second = "https://example.com/second"; pages.PAGES[1]["link"] = second
run((3000, [(0, lambda: None)]), (3100, [(0, stop)]))
check("it starts on page 1 and a tap opens the main link", shown == [0] and phone_opens(chip) == pages.LINK)
run((1000, press(27)), (3000, [(0, stop)]))
check("button B: next page, with its own link", shown == [0, 1] and phone_opens(chip) == second)
run((1000, press(26)), (2000, press(26)), (4000, [(0, stop)]))
check("it remembers the page, button A goes back, also past the first one", shown == [1, 0, len(shots) - 1] and phone_opens(chip) == pages.LINK)
chip.phone = True
run((1000, press(27)), (5000, [(0, lambda: setattr(chip, "phone", False)), (1500, stop)]))
check("a phone lies on the badge: buttons still work, the link follows", shown == [len(shots) - 1, 0] and phone_opens(chip) == pages.LINK)
Path("page.txt").unlink(missing_ok=True)

if len(sys.argv) > 1:
    big = [cv2.copyMakeBorder(cv2.resize(s, None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST), 24, 24, 24, 24, cv2.BORDER_CONSTANT, value=150) for s in shots]
    cv2.imwrite(sys.argv[1], np.vstack([np.hstack(big[i:i + 2]) for i in range(0, len(big), 2)]))
print(f"ALL GOOD, {passed} checks")
