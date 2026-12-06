#!/usr/bin/env python3
"""Prepare five user photographs for independent carpet textures.

Original color and texture are preserved; a narrow edge blend reduces tile
seams. These are flat Bedrock carpet textures, not 3-D fibers. Pillow 13.0.0.
"""
from pathlib import Path
from PIL import Image,ImageOps
from build_water_fancy_experiment import match_edges

ROOT=Path('minecraft')
REF=ROOT/'carpet-reference'
OUT=ROOT/'realistic-dirt/textures/blocks'
COLORS=('white','gray','red','blue','black')
SIZE=512


def create(color):
    if color not in COLORS:raise ValueError(color)
    with Image.open(REF/f'{color}.jpg') as src:
        image=ImageOps.fit(ImageOps.exif_transpose(src).convert('RGB'),(SIZE,SIZE),Image.Resampling.LANCZOS)
    return match_edges(image)


def main():
    for color in COLORS:
        dest=OUT/f'photo_carpet_{color}.png'
        create(color).save(dest,optimize=True)
        print(dest,dest.stat().st_size)

if __name__=='__main__':main()
