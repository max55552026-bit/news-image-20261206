#!/usr/bin/env python3
"""
Sum up 6 December 2026 world news in one image.
make.fun bounty: news-image-20261206
Stdlib only: no Pillow, no network, deterministic output.
Writes /output/entry.png (1024x1024), falls back to output.png
if /output does not exist.
Run: python3 main.py
Headlines (Dec 6, 2026, sources: BBC / Reuters / AP / IAEA):
 1. Five oil tankers explode and catch fire in the Strait of Hormuz.
 2. US military carries out its first firing squad execution in 65 years.
 3. Israel asks for an emergency Security Council meeting on Syria.
 4. Ukraine's Zaporizhzhia nuclear plant reconnected after repairs.
 5. Australia heatwave, temps over 40C, bushfire warning.
"""
import os
import struct
import zlib

W = H = 1024
BG = (10, 16, 32)
ACCENT = (255, 180, 0)
WHITE = (255, 255, 255)
BODY = (200, 210, 230)
FOOT = (150, 160, 180)

# 5x7 bitmap font: each glyph is 7 rows of 5 bits.
FONT = {
    'A': ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    'B': ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    'C': ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    'D': ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    'F': ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    'G': ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    'H': ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    'I': ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    'J': ["00111", "00010", "00010", "00010", "00010", "10010", "01100"],
    'K': ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    'L': ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    'M': ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    'N': ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    'O': ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    'P': ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    'Q': ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    'R': ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    'S': ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    'T': ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    'U': ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    'V': ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    'W': ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    'X': ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    'Y': ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    'Z': ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    '0': ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    '1': ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    '2': ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    '3': ["11111", "00010", "00100", "00010", "00001", "10001", "01110"],
    '4': ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    '5': ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    '6': ["00110", "01000", "10000", "11110", "10001", "10001", "01110"],
    '7': ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    '8': ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    '9': ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    ' ': ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
    '-': ["00000", "00000", "00000", "01110", "00000", "00000", "00000"],
    '.': ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    ',': ["00000", "00000", "00000", "00000", "01100", "00100", "01000"],
    '%': ["11001", "11010", "00010", "00100", "01000", "01011", "10011"],
    ':': ["00000", "01100", "01100", "00000", "01100", "01100", "00000"],
    '/': ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    '$': ["00100", "01111", "10100", "01110", "00101", "11110", "00100"],
    '(': ["00010", "00100", "01000", "01000", "01000", "00100", "00010"],
    ')': ["01000", "00100", "00010", "00010", "00010", "00100", "01000"],
    "'": ["00100", "00100", "01000", "00000", "00000", "00000", "00000"],
}

# The canvas: one RGB bytearray, dark navy background.
# BG is a 3-tuple, so repeating it fills every pixel the same way.
pix = bytearray(BG * (W * H))


def set_px(x, y, rgb):
 if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        pix[i:i + 3] = bytes(rgb)


def rect(x, y, w, h, rgb):
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            set_px(xx, yy, rgb)


def border(x, y, w, h, rgb, t=3):
    rect(x, y, w, t, rgb)
    rect(x, y + h - t, w, t, rgb)
    rect(x, y, t, h, rgb)
    rect(x + w - t, y, t, h, rgb)


def draw_text(x, y, text, scale, rgb):
    cx = x
    for ch in text.upper():
        glyph = FONT.get(ch, FONT[' '])
        for r in range(7):
            for c in range(5):
                if glyph[r][c] == '1':
                    for dy in range(scale):
                        for dx in range(scale):
                            set_px(cx + c * scale + dx, y + r * scale + dy, rgb)
        cx += 6 * scale
    return cx


def wrap(text, max_chars):
    words = text.split(' ')
    lines, cur = [], ''
    for w in words:
        if len(cur) + len(w) + (1 if cur else 0) <= max_chars:
            cur = cur + ' ' + w if cur else w
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_items():
    items = [
        ("HORMUZ TANKERS ON FIRE",
         "Five oil tankers explode and catch fire in the Strait of Hormuz."),
        ("FORT HOOD EXECUTION",
         "US military carries out its first firing squad execution in 65 years."),
        ("ISRAEL SEEKS UN MEETING",
         "Israel asks for an emergency Security Council meeting on Syria."),
        ("ZAPORIZHZHIA BACK ON GRID",
         "Ukraine nuclear plant reconnected after repairs, IAEA confirms."),
        ("AUSTRALIA HEATWAVE",
         "Temps over 40C, bushfire warning across Australian states."),
    ]
    y = 180
    for head, body in items:
        border(40, y, W - 80, 130, ACCENT, 3)
        draw_text(60, y + 12, head, 3, WHITE)
        for i, line in enumerate(wrap(body, 52)):
            draw_text(60, y + 55 + i * 28, line, 2, BODY)
        y += 150


def write_png(path):
    def chunk(typ, data):
        c = struct.pack('>I', len(data)) + typ + data
        c += struct.pack('>I', zlib.crc32(typ + data) & 0xffffffff)
        return c

    ihdr = struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0)
    raw = bytearray()
    for yy in range(H):
        raw.append(0)
        raw.extend(pix[yy * W * 3:(yy + 1) * W * 3])
    png = (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr)
           + chunk(b'IDAT', zlib.compress(bytes(raw), 9)) + chunk(b'IEND', b''))
    with open(path, 'wb') as f:
        f.write(png)
    print(f"Saved {path} (1024x1024)")


def main():
    # Header band with the date.
    rect(0, 0, W, 150, ACCENT)
    draw_text(40, 35, "DEC 6, 2026", 7, BG)
    draw_text(40, 105, "WORLD NEWS IN ONE IMAGE", 3, BG)
    draw_items()
    # Footer: story count and sources.
    rect(40, 935, W - 80, 3, ACCENT)
    draw_text(40, 955, "5 STORIES - SOURCES: BBC / REUTERS / AP / IAEA, DEC 6, 2026", 2, FOOT)
    out = '/output/entry.png' if os.path.isdir('/output') else 'output.png'
    write_png(out)


if __name__ == '__main__':
    main()
