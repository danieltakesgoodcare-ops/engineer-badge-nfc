# A QR code for a short link, made on the badge itself. Up to 106 letters.
# Versions 1 to 5 at the lowest error level have a single block, which keeps this small.
DATA, CHECK = (19, 34, 55, 80, 108), (7, 10, 15, 20, 26)        # bytes per version
FORMAT = 0b111011111000100                                      # lowest error level, mask 0


def _mul(a, b):
    r = 0
    while b:
        if b & 1:
            r ^= a
        a = (a << 1) ^ (0x11D if a & 0x80 else 0)
        b >>= 1
    return r


def _check_bytes(data, n):
    gen, x = [1], 1
    for _ in range(n):
        gen = [a ^ _mul(b, x) for a, b in zip(gen + [0], [0] + gen)]
        x = _mul(x, 2)
    rest = [0] * n
    for byte in data:
        f = byte ^ rest[0]
        rest = [r ^ _mul(g, f) for r, g in zip(rest[1:] + [0], gen[1:])]
    return rest


def matrix(text):
    """The code as rows of 1 (black) and 0."""
    text = text.encode()
    if len(text) > 106:
        raise ValueError("this link is too long for the QR code (106 letters at most)")
    v = 0
    while DATA[v] < len(text) + 2:
        v += 1
    # 4 bits "bytes follow", 8 bits length, the text, 4 bits "end": everything sits half a byte off
    half = bytes([0x40 | len(text) >> 4, (len(text) & 15) << 4]) + bytes(len(text))
    data = list(half)
    for i, c in enumerate(text):
        data[i + 1] |= c >> 4
        data[i + 2] = (c & 15) << 4
    while len(data) < DATA[v]:
        data.append(0x11 if (len(data) - len(text)) % 2 else 0xEC)
    data += _check_bytes(data, CHECK[v])

    size = 21 + 4 * v
    dark = [[None] * size for _ in range(size)]                 # None: free for data

    def square(r0, c0, reach, white):                           # rings around a middle
        for r in range(-reach, reach + 1):
            for c in range(-reach, reach + 1):
                if 0 <= r0 + r < size and 0 <= c0 + c < size:
                    dark[r0 + r][c0 + c] = 0 if max(abs(r), abs(c)) in white else 1
    for r0, c0 in ((3, 3), (3, size - 4), (size - 4, 3)):
        square(r0, c0, 4, (2, 4))
    if v:
        square(size - 7, size - 7, 2, (1,))
    for i in range(8, size - 8):
        dark[6][i] = dark[i][6] = 1 - i % 2
    for i in range(15):
        on = FORMAT >> (14 - i) & 1
        r, c = (8, i) if i < 6 else (8, i + 1) if i < 8 else (7, 8) if i == 8 else (14 - i, 8)
        dark[r][c] = on
        r, c = (size - 1 - i, 8) if i < 7 else (8, size - 15 + i)
        dark[r][c] = on
    dark[size - 8][8] = 1

    n, up, col = 0, True, size - 1
    while col > 0:
        if col == 6:
            col = 5
        for i in range(size):
            r = size - 1 - i if up else i
            for c in (col, col - 1):
                if dark[r][c] is None:
                    bit = data[n >> 3] >> (7 - n % 8) & 1 if n < 8 * len(data) else 0
                    dark[r][c] = bit ^ (1 - (r + c) % 2)
                    n += 1
        up, col = not up, col - 2
    return dark
