# Design your own badge: the same task Claude had

**The rule:** you may look at the finished badge. The folders `board`, `board for KiCad 10` and the files of `1 - order it` hold the solution, so open them when yours is done.

You need [KiCad](https://www.kicad.org/download/), it's free.

## The task

Design a name badge that a factory delivers finished. Only the screen and the battery get plugged in by hand.

1. **Size:** 100 x 65 mm at most, 2 layers, 1.6 mm, a slot for a lanyard.
2. **Front:** the bare Waveshare 2.13 inch e-paper screen (V4) and a spot to tap. All parts are on the back.
3. **Raspberry Pi Pico**, soldered flat, with its USB socket at an edge.
4. **Two buttons** you can press while you wear it.
5. **Battery:** 3.7 V, 350 mAh, charges from the Pico's USB socket. A battery plugged in the wrong way must not break anything. A switch turns it off.
6. **NFC:** an NXP NTAG I2C plus with its antenna in the board's copper. A tap has to work while the badge is off.
7. **The same program runs on it**, so these pins are fixed:

| Screen | Pin | Other | Pin |
|---|---|---|---|
| DIN | GP19 | Button "back" to GND | GP26 |
| CLK | GP18 | Button "next" to GND | GP27 |
| CS | GP16 | NFC SDA | GP12 |
| DC | GP17 | NFC SCL | GP13 |
| RST | GP20 | NFC field detect (optional) | GP14 |
| BUSY | GP21 | | |

8. **Files for the factory:** Gerber files with holes, parts list, positions and an assembly drawing.

## What Claude read

- [Raspberry Pi Pico](https://datasheets.raspberrypi.com/pico/pico-datasheet.pdf): powering it from a battery and USB, and its outline
- [The screen](https://files.waveshare.com/upload/4/4e/2.13inch_e-Paper_V4_Specification.pdf): the ribbon's pins, the circuit around it, the size of the glass
- [The NFC chip](https://download.mikroe.com/documents/datasheets/NT3H2111_2211.pdf), and for the antenna search for "NXP AN11276 antenna design guide"
- [Adafruit's screen board](https://github.com/adafruit/Adafruit-2-13in-eInk-Bonnet-PCB) and [Adafruit's battery charger](https://github.com/adafruit/Adafruit-MicroLipo-PCB), both open designs
- [What PCBWay can make](https://www.pcbway.com/capabilities.html) and [which files it wants](https://www.pcbway.com/assembly-file-requirements.html)

## The order that works

Pick the parts > draw the circuit > run KiCad's circuit check (ERC) > place the parts > draw the tracks > run the board check (DRC) > print the front and back on paper at 100% and lay the real parts on it > make the files.

## Compare

| | Claude | You |
|---|---|---|
| Works at the first switch-on | | |
| Rounds of boards until it worked | | |
| Errors in ERC and DRC | 0 and 0, one harmless warning | |
| Size | 94 x 60 mm | |
| Parts, different parts | 40, 22 | |
| Parts for one badge | about $11 | |
| Thickest spot | about 8 mm | |
| How far away a phone reads it | | |
| Hours switched on with one charge | | |
| From the task to the order files | 2 hours 10 minutes, with other jobs in between | |

Fair to know: Claude can't hold a part, measure an antenna or feel a button. You can, and that's where your version can beat this one.
