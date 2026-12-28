# Second look at the finished badge

By a second Claude chat, December 25, 2026. Checked against the makers' own data sheets, and the wiring straight from the factory's copper file, not with the scripts that made it. No file was changed, nothing ordered or uploaded.

**Both fixes are in:** C16 is out of the order files, the new `nfc.py` is in its place, and all checks pass again. The copper files are the ones checked here.

**Result: the board can be ordered as it is. No fault in the wiring or the parts. Better before the order: leave C16 out. Before the badge gets used: swap `nfc.py`.**

## Found, worst first

### 1. The program can lose the NFC chip for good (the board is fine)

NXP's newest list of known faults (rev. 4.1, October 30, 2025) says: when a phone comes near while the Pico is **reading** the chip, the chip can, rarely, take the read for a **write**. If that hits block 0, the chip's address changes. The program then says "NFC chip doesn't answer" forever.

- `nfc.py` reads block 0 at every page flip and doesn't look whether a phone is there. The board already has the wire for that: the chip's pin FD goes to GP14, but the program doesn't use it.
- On the pretend chip of `board\test-program.py` I made this mistake happen at every possible moment: 5 of 45 lose the chip for good.
- **The fix is ready:** `second look\nfc.py` takes the place of `2 - put the program on it\nfc.py`. It looks at GP14 before and after each step, waits 60 microseconds in every read (NXP asks for 50), and finds and repairs a chip that lost its address. Result: 45 of 45 fine, and all 21 checks of `test-program.py` still pass.
- Test it: `python "second look\test-nfc.py"`. For `test-program.py` the stand-ins need two additions: `14: 1` in `PINS`, and `time.sleep_us = lambda us: None`.
- Not tested: a real chip.

### 2. C16 is better left out

C16 tunes the antenna. NXP recommends 14.5 MHz for a single tag. The copper of the antenna adds 3.5 to 11 pF by itself (NXP's tables), and that wasn't counted.

| | With C16 (4.7 pF) | Without C16 |
|---|---|---|
| Tuned to, most likely | 13.5 MHz | 14.0 MHz |
| Range | 12.9 to 13.7 | 13.4 to 14.3 |

My own sum over the real copper gives 2.31 µH, the same as the 2.3 in the plan. NXP's rough formula says 2.35 to 2.8, which would put both even lower. So the badge should work either way, but without C16 a phone finds it from a bit farther.

- **For the order:** delete the line C16 in files 2 and 3, write "C16 stays empty" in the note, and enter **21** different parts and **39** parts in all.
- For a version 2: five turns instead of six, and about 15 pF at C16. Then it can be tuned both ways.

### 3. The ribbon has little spare length

Nominal it fits: about 8.3 mm of soft ribbon, 7.8 needed. With the worst tolerances in the makers' drawings it's up to 0.8 mm too short. The how-to already says to plug it in first, and that's right. One sentence more would help: **"If the ribbon pulls, let the glass sit up to 1 mm over the frame's line, on the side of the ribbon."** There's room for that.

### 4. The shop doesn't say which version of the screen it sends

SKU 12672 has the right size (59.2 x 29.2 mm) and the right plug, but the page names no version. Look at the label on the back when it arrives. **V4** or **V3** fits this board (Waveshare calls V4 fully compatible with V3).

### 5. Small things

- **Battery 4237** has a cable of only 25 mm. It reaches the plug if its cable end points at the plug. **2750** has 10 cm: tuck the wires beside the battery, not on the antenna.
- **Battery the wrong way round while USB is plugged in:** the protection isn't fully closed then. About 10 mA flows, nothing gets hot. The plug and the + and − on the board match Adafruit's batteries.

## Looked at, nothing wrong

| What | Compared with | Result |
|---|---|---|
| Wiring: all 37 connections, 176 pads in the factory's copper file | my own list from the data sheets | all right, nothing extra connected |
| Screen: 24 pins and the 20-volt pump | Waveshare's data sheet V4 and its own circuit | the same circuit |
| Ribbon plug J1: pads, stencil, contact 1, depth | Hirose's catalog | the same. The ribbon goes in 1.5 to 1.6 mm, as planned |
| Pin 1 of the screen meets pin 1 of the plug after the fold | both drawings | yes |
| Pico: 40 pads, test pads, the four pads under the USB socket, the extra solder paste (163%) | Raspberry Pi's data sheet, figures 5 and 6 | the same |
| Q1, Q2, Q4, Q3, U2, D1 to D3, D4: pin order and direction | Diodes, Vishay, Microchip, onsemi, Lite-On | right |
| Battery plug J2: pads and which side is plus | JST's drawing and Adafruit's own board file | plus is on the same side as on Adafruit's boards |
| Switch SW3: pads, holes, and "ON" on both sides of the board | Shou Han's drawing | right |
| Buttons, coil L1 (0.5 A), NFC chip U3 | Panasonic, Bourns, NXP | right |
| Power: battery, USB, charging at 100 mA, switching over | the Pico's and the charger's data sheets | right |
| Holes and outline | the drill and outline files | closed outline, all holes where the parts need them |
| Program: pins, start of the screen, how the link is written | the wiring, Waveshare's program, NXP's data sheet | right, apart from number 1 |
| Parts list | counted | 22 kinds, 40 parts, shop numbers fit the parts I opened |

## Can't be checked here

How far away a real phone reads it, how the ribbon folds, and the first switch-on.

## Sources

[Screen V4](https://files.waveshare.com/upload/4/4e/2.13inch_e-Paper_V4_Specification.pdf) · [Waveshare's circuit](https://files.waveshare.com/upload/4/44/2.13inch_e-Paper_HAT_Schematic_diagram.pdf) · [versions of the screen](https://www.waveshare.com/wiki/2.13inch_e-Paper_HAT_Manual) · [Hirose FH34SRJ](https://www.farnell.com/datasheets/2691085.pdf) · [NFC chip](https://www.farnell.com/datasheets/2148700.pdf) · [NXP's list of faults](https://www.nxp.jp/docs/en/errata/ES_NT3H2111_2211.pdf) · [NXP's antenna guide](https://community.nxp.com/pwmxy87654/attachments/pwmxy87654/nfc/10167/1/AN11276.pdf) · [Adafruit's board file](https://github.com/adafruit/Adafruit-Feather-RP2040-PCB) · [battery 2750](https://www.adafruit.com/product/2750) · [battery 4237](https://www.adafruit.com/product/4237) · the other data sheets are the ones behind the LCSC numbers in the parts list
