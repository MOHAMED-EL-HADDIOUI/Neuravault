#!/usr/bin/env python3
"""
Generate simple PNG icons for Neuravault Chrome Extension using Pillow.
Creates placeholder icons that can be replaced with proper designs later.
"""

from PIL import Image, ImageDraw, ImageFont
import os

# Icon sizes needed for Chrome extension
SIZES = [16, 32, 48, 128]

def create_gradient_background(size, color1, color2):
    """Create a gradient background."""
    img = Image.new('RGB', (size, size))
    draw = ImageDraw.Draw(img)

    for y in range(size):
        r = int(color1[0] + (color2[0] - color1[0]) * y / size)
        g = int(color1[1] + (color2[1] - color1[1]) * y / size)
        b = int(color1[2] + (color2[2] - color1[2]) * y / size)
        draw.line([(0, y), (size, y)], fill=(r, g, b))

    return img

def create_icon(size):
    """Create a single icon with the Neuravault design."""
    # Colors from the gradient in the SVG
    color1 = (0x4f, 0x46, 0xe5)  # #4f46e5
    color2 = (0x7c, 0x3a, 0xed)  # #7c3aed

    # Create gradient background
    img = create_gradient_background(size, color1, color2)
    draw = ImageDraw.Draw(img)

    # Add rounded corners (simulate by drawing a rounded rectangle mask)
    radius = size // 6

    # Draw the "N" or vault-like symbol
    margin = size // 4
    line_width = max(2, size // 16)

    # Draw stylized "N" / vault symbol
    x1 = margin
    x2 = size // 2
    x3 = size - margin
    y1 = margin
    y2 = size - margin

    # Draw using polygons/triangles (simplified vault symbol)
    # Left triangle (white)
    draw.polygon([(x1, y1), (x2, size//2), (x1, y2)], fill=(255, 255, 255))

    # Middle triangle (semi-transparent white)
    overlay = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    overlay_draw = ImageDraw.Draw(overlay)
    overlay_draw.polygon([(x2 - margin//2, y1), (x3, size//2), (x2 - margin//2, y2)], fill=(255, 255, 255, 150))
    img = img.convert('RGBA')
    img = Image.alpha_composite(img, overlay)

    # Green checkmark circle in corner (for smaller sizes, skip this)
    if size >= 48:
        check_radius = size // 8
        check_center = (size - check_radius - margin//2, check_radius + margin//2)
        draw = ImageDraw.Draw(img)
        draw.ellipse([
            check_center[0] - check_radius, check_center[1] - check_radius,
            check_center[0] + check_radius, check_center[1] + check_radius
        ], fill=(16, 185, 130))  # #10b981

    return img.convert('RGB')

def generate_icons():
    """Generate PNG icons in all required sizes."""
    print("Generating Neuravault Extension Icons...")

    for size in SIZES:
        output_file = f"icon{size}.png"
        img = create_icon(size)
        img.save(output_file, "PNG")
        print(f"  Created {output_file} ({size}x{size})")

    print("\nAll icons generated successfully!")
    print("\nNext steps:")
    print("1. Load the extension in Chrome: chrome://extensions/ → Developer mode → Load unpacked")
    print("2. Select the chrome-extension directory")
    print("3. Test the extension on any webpage")

if __name__ == "__main__":
    generate_icons()
