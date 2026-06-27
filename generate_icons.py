#!/usr/bin/env python3
"""
Generate PWA icon files for APEX Trading Terminal.
Pure Python PNG generation (no PIL/Pillow required).
Generates solid #2962ff blue square icons at all required PWA sizes.
Also generates an SVG icon (blue rounded square with 'A' text).
"""

import os
import struct
import zlib

# --- Configuration ---
ICONS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "icons")
SIZES = [72, 96, 128, 144, 152, 192, 384, 512]
# Color: #2962ff
R, G, B = 0x29, 0x62, 0xFF


def create_png(width, height, r, g, b):
    """Create a minimal valid PNG file with a solid color image."""
    def chunk(chunk_type, data):
        c = chunk_type + data
        crc = struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF)
        return struct.pack(">I", len(data)) + c + crc

    # PNG signature
    signature = b"\x89PNG\r\n\x1a\n"

    # IHDR chunk
    ihdr_data = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)  # 8-bit, RGB
    ihdr = chunk(b"IHDR", ihdr_data)

    # IDAT chunk - raw image data (filter byte 0 + RGB pixels per row)
    raw_data = b""
    for y in range(height):
        raw_data += b"\x00"  # filter type: None
        for x in range(width):
            raw_data += bytes([r, g, b])

    compressed = zlib.compress(raw_data)
    idat = chunk(b"IDAT", compressed)

    # IEND chunk
    iend = chunk(b"IEND", b"")

    return signature + ihdr + idat + iend


def generate_svg():
    """Generate SVG icon: blue rounded square with white 'A' text."""
    svg = '''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" height="512">
  <rect x="0" y="0" width="512" height="512" rx="64" ry="64" fill="#2962ff"/>
  <text x="256" y="340" font-family="Arial, sans-serif" font-size="320" font-weight="bold" fill="#ffffff" text-anchor="middle" dominant-baseline="central">A</text>
</svg>'''
    return svg


def main():
    os.makedirs(ICONS_DIR, exist_ok=True)
    print(f"Generating PWA icons in: {ICONS_DIR}")
    print(f"Color: #{R:02X}{G:02X}{B:02X}")
    print(f"Sizes: {SIZES}")
    print()

    # Generate PNG icons
    for size in SIZES:
        filename = f"icon-{size}x{size}.png"
        filepath = os.path.join(ICONS_DIR, filename)
        png_data = create_png(size, size, R, G, B)
        with open(filepath, "wb") as f:
            f.write(png_data)
        print(f"  ✓ Generated {filename} ({size}x{size}, {len(png_data)} bytes)")

    # Generate SVG icon
    svg_path = os.path.join(ICONS_DIR, "icon.svg")
    svg_data = generate_svg()
    with open(svg_path, "w") as f:
        f.write(svg_data)
    print(f"  ✓ Generated icon.svg ({len(svg_data)} bytes)")

    print()
    print("All icons generated successfully!")

    # Verify
    print("\nVerification:")
    all_ok = True
    for size in SIZES:
        filepath = os.path.join(ICONS_DIR, f"icon-{size}x{size}.png")
        exists = os.path.isfile(filepath)
        size_bytes = os.path.getsize(filepath) if exists else 0
        status = "✓" if exists else "✗"
        print(f"  {status} icon-{size}x{size}.png ({size_bytes} bytes)")
        if not exists:
            all_ok = False

    svg_exists = os.path.isfile(svg_path)
    svg_size = os.path.getsize(svg_path) if svg_exists else 0
    status = "✓" if svg_exists else "✗"
    print(f"  {status} icon.svg ({svg_size} bytes)")
    if not svg_exists:
        all_ok = False

    if all_ok:
        print("\n✅ All files verified successfully!")
    else:
        print("\n❌ Some files are missing!")

    return 0 if all_ok else 1


if __name__ == "__main__":
    exit(main())
