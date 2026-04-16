#!/usr/bin/env python3
"""
Generate PNG icons from SVG for Neuravault Chrome Extension using Pillow and svglib.
"""

from svglib.svglib import svg2rlg
from reportlab.graphics import renderPM
from PIL import Image
import io

# Icon sizes needed for Chrome extension
SIZES = [16, 32, 48, 128]

def generate_icons():
    """Generate PNG icons in all required sizes."""
    print("Generating Neuravault Extension Icons...")

    # Read the SVG file
    drawing = svg2rlg("icon.svg")

    for size in SIZES:
        output_file = f"icon{size}.png"

        # Render to PIL Image
        pil_img = renderPM.drawToPIL(drawing, dpi=size * 2)

        # Resize to exact dimensions
        pil_img = pil_img.resize((size, size), Image.Resampling.LANCZOS)

        # Save
        pil_img.save(output_file, "PNG")

        print(f"  Created {output_file} ({size}x{size})")

    print("\nAll icons generated successfully!")
    print("\nNext steps:")
    print("1. Load the extension in Chrome: chrome://extensions/ → Developer mode → Load unpacked")
    print("2. Select the chrome-extension directory")
    print("3. Test the extension on any webpage")

if __name__ == "__main__":
    generate_icons()
