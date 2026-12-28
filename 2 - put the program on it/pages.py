# Your words and links. Change them, save this file on the Pico, then press Ctrl+D in Thonny's lower window.
# Lines are (text, size): size 1 is 8 dots tall, 2 is 16 and so on. Text that is too wide gets smaller by itself.

LINK = "https://example.com"        # a tap with a phone opens this, and the QR code holds it (106 letters at most)

PAGES = [
    {"title": "HELLO my name is", "lines": [("YOUR NAME", 5)]},
    {"title": "YOUR NAME", "lines": [("Electrical", 2), ("Engineering", 2), ("Your University", 1)]},
    # A page can have its own link. The tap follows the page on the screen.
    {"title": "FIND ME", "lines": [("@yourhandle", 2), ("you@example.com", 1)], "link": "https://example.com/me"},
    {"qr": True, "lines": [("scan me", 2), ("or tap", 2)]},
]

ROTATE = 270        # upside down? Then 90
