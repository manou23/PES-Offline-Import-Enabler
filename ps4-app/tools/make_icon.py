#!/usr/bin/env python3
"""Generate a tiny dependency-free 512x512 PNG icon for the homebrew package."""
import math
import struct
import sys
import zlib

W = H = 512
rows = []
for y in range(H):
    row = bytearray([0])
    for x in range(W):
        t = (x + y) / (W + H)
        r = int(13 + 28 * t)
        g = int(12 + 8 * t)
        b = int(28 + 48 * t)
        # A simple luminous V mark, drawn from two thick diagonal strokes.
        left_x = 145 + (y - 125) * 0.48
        right_x = 367 - (y - 125) * 0.48
        if 125 <= y <= 385 and (abs(x - left_x) < 17 or abs(x - right_x) < 17):
            r, g, b = 174, 113, 255
        # Small central square suggests a file/save tile.
        if 224 <= x <= 288 and 224 <= y <= 288:
            r, g, b = 235, 231, 255
        row.extend((r, g, b))
    rows.append(bytes(row))

def chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)

png = b"\x89PNG\r\n\x1a\n"
png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
png += chunk(b"IDAT", zlib.compress(b"".join(rows), 9))
png += chunk(b"IEND", b"")
out = sys.argv[1] if len(sys.argv) > 1 else "sce_sys/icon0.png"
with open(out, "wb") as f:
    f.write(png)
print(f"wrote {out} ({len(png)} bytes)")
