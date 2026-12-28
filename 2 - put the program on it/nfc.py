# The NFC chip on this board (NXP NT3H2111 or NT3H2211, data sheet rev. 3.2). The Pico writes a link into it,
# and a phone that touches the badge opens that link, also while the badge is switched off.
import os
from machine import Pin
from time import sleep_ms, sleep_us

ADDR = 0x55
FIELD = Pin(14, Pin.IN, Pin.PULL_UP)    # the chip pulls it to 0 while a phone is near
misses = [0]
STARTS = (b"http://www.", b"https://www.", b"http://", b"https://")     # the short codes 1 to 4
IS_A_TAG = b"\xE1\x10\x36\x0F"      # tells phones: a tag with 432 bytes, only for reading


def message(link):
    """The link the way phones expect it (NFC Forum type 2 tag, one URI record), filled up to blocks of 16 bytes."""
    link, code = link.encode(), 0
    for i, start in enumerate(STARTS):
        if link.startswith(start):
            link, code = link[len(start):], i + 1
            break
    n = len(link) + 5
    if n > 254:
        raise ValueError("this link is too long for the NFC chip")
    m = bytes([3, n, 0xD1, 1, n - 4, 0x55, code]) + link + b"\xFE"
    return m + bytes(-len(m) % 16)


def _calm():
    """NXP's errata sheet (October 30, 2025): when a phone comes near in the middle of a read, the chip can take it for a write."""
    sleep_us(20)
    if not FIELD.value():
        raise OSError               # a phone is here, so later


def _read(i2c, block, addr=ADDR):
    _calm()
    i2c.writeto(addr, bytes([block]))
    sleep_us(60)                    # at least 50, says the same sheet
    data = i2c.readfrom(addr, 16)
    _calm()
    return data


def _write(i2c, block, data, addr=ADDR):
    _calm()
    i2c.writeto(addr, bytes([block]) + data)
    sleep_ms(10)                    # the chip needs 4.5 ms to store it


def _find(i2c):
    """No answer three times and no phone near: maybe the chip lost its address that way. Look at all of them and give it back."""
    for addr in range(128):
        try:
            top = _read(i2c, 0, addr)
            if top[0] == 4:         # byte 0 always reads as 4 on this chip
                _write(i2c, 0, b"\xAA" + top[1:12] + IS_A_TAG, addr)
                return
        except OSError:
            pass


def sync(i2c, link):
    """Bring the chip to this link. True: it was all in place already. False: something was written, or the chip
    didn't answer (a phone is reading it, or there is none), so call again a little later."""
    m = message(link)
    blocks = [m[i:i + 16] for i in range(0, len(m), 16)]
    done = True
    try:
        if any(_read(i2c, 1 + i) != b for i, b in enumerate(blocks)):
            done = False
            _write(i2c, 1, b"\x03\x00\xFE" + bytes(13))         # empty first and the beginning last: never half a link
            for i in range(len(blocks) - 1, -1, -1):
                _write(i2c, 1 + i, blocks[i])
        end = _read(i2c, 0x38)
        if end[15]:                 # new chip: a random password, so that no stranger's phone can change the link
            done = False
            _write(i2c, 0x39, bytes(4) + os.urandom(4) + bytes(8))
            _write(i2c, 0x38, end[:15] + b"\x00")
        top = _read(i2c, 0)
        if top[12:] != IS_A_TAG:    # new chip: until now phones didn't see a tag at all
            done = False
            _write(i2c, 0, b"\xAA" + top[1:12] + IS_A_TAG)      # 0xAA keeps the chip's address, byte 0 reads as 4
        misses[0] = 0
        return done
    except OSError:
        misses[0] = misses[0] + 1 if FIELD.value() else 0
        if misses[0] >= 3:
            misses[0] = 0
            _find(i2c)
        return False
