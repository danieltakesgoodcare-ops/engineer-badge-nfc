# Order the finished badge from PCBWay

![The finished badge](../how%20the%20finished%20badge%20looks.png)

PCBWay makes the board and solders all 39 parts. You only plug in the screen and the battery. You need an account there, and the order and the payment are yours.

## What it costs (looked up December 25, 2026)

| | About |
|---|---|
| 5 boards | from $5 |
| Soldering, up to 20 boards | from $29 |
| Parts for one badge | $11 |
| Screen, bought separately | $7 |
| Battery, bought separately | $6 to $7 |
| Shipping and import duty | not known before the quote |

**My advice: 5 boards, 2 of them with parts.** The second badge costs little more, and you have a spare.

**Student deal:** half off boards and soldering (not parts, shipping or duty). Get the price first, then apply with your student ID at [PCBWay for students](https://www.pcbway.com/project/sponsor/future-innovators-program.html), and pay after their yes. Their name has to be on the board, so it's printed on the back. You can't sell badges made with this deal.

## Order it

1. On [pcbway.com](https://www.pcbway.com/) open the instant quote for boards **with assembly**.
2. Fill in (the names on their page can differ a little):

| Field | Choose |
|---|---|
| Size | 94 x 60 mm, single pieces |
| Quantity | 5 |
| Layers, thickness | 2 layers, 1.6 mm, FR-4 |
| Smallest track and gap | 5/5 mil |
| Smallest hole | 0.3 mm |
| Solder mask, print | black, white |
| Surface | HASL lead-free |
| Copper | 1 oz |
| Assembly | yes, turnkey (PCBWay buys the parts) |
| Side with parts | top |
| Boards to assemble | 2 |
| Different parts, all parts | 21, 39, all SMD |

3. Upload file **1** as the board files, then **2** (parts), **3** (positions) and **4** (drawing) for the assembly.
4. Paste this as the note:

```
All 39 parts are on the top side, all SMD. For resistors and capacitors any brand is fine with the same value, size and voltage. Please ask before you change any other part.
SW1, SW2, the knob of SW3 and the USB socket of U1 reach over the board edge: please leave room there.
U1 is a Raspberry Pi Pico (SC0915) without pins, soldered flat by its edge pads.
J3 and C16 stay empty on purpose. Please keep parts, labels and stickers off the antenna area.
The screen and the battery are not part of this order.
```

5. Their picture of the board has to look like mine: black, slot at the top, notch at one side. They check the files and send the real price. Pay after that.

They're closed on January 1.

## Buy these too

- **Screen:** Waveshare 2.13 inch e-paper, black and white, 250 x 122, **without** a circuit board: [SKU 12672](https://www.waveshare.com/2.13inch-e-paper.htm). The label on its back should say V4 or V3.
- **Battery:** 350 mAh with a small white plug: [Adafruit 2750](https://www.adafruit.com/product/2750) or [4237](https://www.adafruit.com/product/4237). On other brands + and − can be swapped. That breaks nothing, but the badge won't run from it. The 4237 has a very short cable (25 mm), so its cable end has to point at the plug. With the 2750, tuck the wires beside the battery, not on the antenna.
- A micro-USB cable that carries data, and thin double-sided tape.

## Put it together

1. **Screen:** on the back, push the ribbon through the notch into the plug marked SCREEN as far as it goes. Then press the small dark bar behind it down. Bend the ribbon gently around the edge, and tape the glass into the white frame on the front. If the ribbon pulls, let the glass sit up to 1 mm over the frame's line on the side of the ribbon. Glass and ribbon break easily.
2. **Program:** plug in the USB cable, without the battery the first time. Go on with [put the program on it](../2%20-%20put%20the%20program%20on%20it/READ%20ME%20-%20put%20the%20program%20on%20it.md).
3. **Battery:** once the badge works, switch it OFF, push the battery's plug in and tape the battery into its frame. Never bend, poke or squeeze it.

## Not tested yet

The files pass every check I could run, and a second look from the makers' data sheets found no fault in the wiring or the parts ([second look](../second%20look.md)). But nobody has built this board. Three things only the real one can show: how far away a phone reads it, whether the ribbon folds nicely, and the first switch-on. So order few. If phones have trouble finding it, the empty place C16 is there to tune the antenna by hand.

The badge is about 8 mm thick at the battery plug.
