#!/usr/bin/env python3
"""Prepare the two supplied photos as separate 256px Bedrock soil textures.

A narrow edge blend reduces seams between repeated tiles. Pillow 13.0.0.
"""
from pathlib import Path
from PIL import Image, ImageOps
from build_water_fancy_experiment import match_edges

ROOT = Path('minecraft')
PAIRS = {
    ROOT/'soil-reference/coarse-dirt.jpg': ROOT/'realistic-dirt/textures/blocks/coarse_dirt.png',
    ROOT/'soil-reference/rooted-dirt.jpg': ROOT/'realistic-dirt/textures/blocks/dirt_with_roots.png',
}

def create(source):
    with Image.open(source) as photo:
        image = ImageOps.fit(ImageOps.exif_transpose(photo).convert('RGB'), (256, 256), Image.Resampling.LANCZOS)
    # Indexed PNG retains 256 representative colors while reducing pack size.
    return match_edges(image).quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG)

def main():
    for source, dest in PAIRS.items():
        create(source).save(dest, optimize=True)
        print(dest, dest.stat().st_size)

if __name__ == '__main__':
    main()
