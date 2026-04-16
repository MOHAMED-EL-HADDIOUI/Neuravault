#!/usr/bin/env python3
"""
Generate PNG icons from SVG for Neuravault Chrome Extension.
Requires: pip install cairosvg pillow
"""

import cairosvg
from PIL import Image
import io
import os

# Icon sizes needed for Chrome extension
SIZES = [16, 32, 48, 128]

# SVG icon content
SVG_ICON = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128">
  <defs>
    <linearGradient id="grad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" style="stop-color:#4f46e5"/>
      <stop offset="100%" style="stop-color:#7c3aed"/>
    </linearGradient>
  </defs>
  <rect x="8" y="8" width="112" height="112" rx="24" fill="url(#grad)"/>
  <path d="M36 40 L64 64 L36 88 Z" fill="white" opacity="0.9"/>
  <path d="M56 40 L84 64 L56 88 Z" fill="white" opacity="0.6"/>
  <circle cx="92" cy="36" r="16" fill="#10b981"/>
  <path d="M86 36 L90 40 L98 32" stroke="white" stroke-width="3" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
</svg>'''

def generate_icons():
    """Generate PNG icons in all required sizes."""
    print("Generating Neuravault Extension Icons...")

    for size in SIZES:
        output_file = f"icon{size}.png"

        # Convert SVG to PNG using cairosvg
        png_data = cairosvg.svg2png(
            bytestring=SVG_ICON.encode(),
            output_width=size,
            output_height=size
        )

        # Save the PNG
        with open(output_file, 'wb') as f:
            f.write(png_data)

        print(f"  Created {output_file} ({size}x{size})")

    print("\nAll icons generated successfully!")
    print("\nNext steps:")
    print("1. Load the extension in Chrome: chrome://extensions/ → Developer mode → Load unpacked")
    print("2. Select the chrome-extension directory")
    print("3. Test the extension on any webpage")

if __name__ == "__main__":
    generate_icons()
