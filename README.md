# Engineer badge with e-paper and NFC

**▶ [Watch the start-to-finish tour (MP4)](docs/tour.mp4)**

[![Watch the Engineer Badge start-to-finish tour](docs/tour.jpg)](docs/tour.mp4)

![Front and back of the badge, drawn on the computer](how%20the%20finished%20badge%20looks.png)

A name badge with an e-paper screen. Tap it with a phone and it opens the link of the page you see, even while the badge is switched off.

**This is a test of Claude (Anthropic's AI).** I saw [pico-eink-badge](https://github.com/jinglebells2020/pico-eink-badge) by @jinglebells2020 and asked Claude to turn the idea into a finished circuit board that a factory can build. Claude made the circuit, the board, the factory files and the program.

**Nobody has built this board yet.** It passes KiCad's checks and checks against the makers' data sheets, and the program runs on a simulated Pico. The antenna, the real parts and the first switch-on are untested. If you order it, order few.

## Two ways to use it

1. **Order it finished:** [files and steps for PCBWay](1%20-%20order%20it%20%28PCBWay%29/READ%20ME%20-%20how%20to%20order.md). You plug in the screen and the battery. Then [put the program on it](2%20-%20put%20the%20program%20on%20it/READ%20ME%20-%20put%20the%20program%20on%20it.md).
2. **Work it out backwards:** [design your own](3%20-%20design%20your%20own/Task%20sheet.md) from the same task Claude had, without looking at the solution. Then compare the two.

There's also a [small one with an Arduino](small%20badge%20%28Arduino%29) that runs in the free Wokwi simulator.

## What's new compared to the original

- One finished circuit board with the Pico, the charger and the NFC chip on it
- NFC, with the antenna in the board's copper
- The badge makes its own QR code
- Text that is too long shrinks to fit

## What's in here

| Folder | What |
|---|---|
| `1 - order it (PCBWay)` | Board files, parts list, positions, drawing |
| `2 - put the program on it` | MicroPython program for the Pico |
| `3 - design your own` | The task sheet |
| `board for KiCad 10` | The board, to open in KiCad |
| `board` | The scripts that made and checked it |
| `second look.md` | What a second check against the data sheets found |

## Credit and license

The idea and the screen program come from [pico-eink-badge](https://github.com/jinglebells2020/pico-eink-badge) (MIT). The rest is MIT too. Symbols and footprints come from the KiCad libraries (CC-BY-SA 4.0 with KiCad's exception). Not connected with PCBWay, Raspberry Pi or Waveshare.
