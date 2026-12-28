# Put the program on the badge

## Once: MicroPython

1. Switch the badge **OFF** and unplug it.
2. Download MicroPython for the **Raspberry Pi Pico**: [micropython.org](https://micropython.org/download/RPI_PICO/), the newest file that ends in `.uf2`.
3. Hold the small white button **BOOTSEL** on the green Pico and plug in the USB cable. Let go.
4. A drive called **RPI-RP2** opens. Drag the file onto it. The drive closes by itself.

## The badge's program

1. Install [Thonny](https://thonny.org) and open it. In the bottom right corner choose **MicroPython (Raspberry Pi Pico)**.
2. **View** > **Files**. Go to this folder, mark `main.py`, `epd.py`, `nfc.py`, `qr.py` and `pages.py`, right-click > **Upload to /**.
3. Click into the lower window and press **Ctrl+D**. After about 5 seconds the badge shows the first page.

## Your name and your link

Open `pages.py` on the Pico in Thonny, change the words and links, save, and press **Ctrl+D** in the lower window. The QR code makes itself. If Thonny says the Pico is busy, press the red **Stop** button first.

## Use it

- The two buttons on top flip the pages. A tap with a phone opens the link of the page you see: iPhone unlocked, its top edge on the phone picture.
- **Switch it OFF once the page is there.** The page stays for weeks, and the tap still works. That's how the battery lasts. Switched on, it runs for about 15 hours (my estimate).
- Charge it with the USB cable, about 4 hours. The red light goes out when it's full.

## If something doesn't work

The lower window in Thonny tells you:

| It says | It means |
|---|---|
| `refresh ok` | The screen works |
| `refresh TIMEOUT` | The ribbon isn't all the way in, or the dark bar isn't down |
| `a tap opens https://...` | The NFC chip has your link |
| `NFC chip doesn't answer` | A phone lies on it, or the chip has a problem |
| An error with a line number | A typo in `pages.py`, mostly a missing comma or quote |

Picture upside down? Set `ROTATE` in `pages.py` to 90.

The screen part comes from [pico-eink-badge](https://github.com/jinglebells2020/pico-eink-badge), the project in the reel (free to use, see `LICENSE`). New are the NFC link, the QR code made on the badge, and text that shrinks until it fits.
