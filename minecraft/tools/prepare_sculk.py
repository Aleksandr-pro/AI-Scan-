#!/usr/bin/env python3
"""Prepare the supplied picture for the vanilla four-frame sculk texture."""
from pathlib import Path
from PIL import Image, ImageOps

ROOT = Path('minecraft')
SOURCE = ROOT / 'sculk-reference/sculk.jpg'
OUTPUT = ROOT / 'realistic-dirt/textures/blocks/sculk.png'
SIZE = 512
FRAMES = 4


def tile():
    with Image.open(SOURCE) as source:
        image = ImageOps.fit(ImageOps.exif_transpose(source).convert('RGB'),
                             (SIZE, SIZE), Image.Resampling.LANCZOS)
    # Make touching borders equal while retaining the photo inside the block.
    # Interior pattern can still repeat, especially on larger floors.
    for d in range(8):
        blend = .5 * (1 - d/8) ** 2
        left = image.crop((d, 0, d+1, SIZE))
        right = image.crop((SIZE-1-d, 0, SIZE-d, SIZE))
        image.paste(Image.blend(left, right, blend), (d, 0))
        image.paste(Image.blend(right, left, blend), (SIZE-1-d, 0))
    for d in range(8):
        blend = .5 * (1 - d/8) ** 2
        top = image.crop((0, d, SIZE, d+1))
        bottom = image.crop((0, SIZE-1-d, SIZE, SIZE-d))
        image.paste(Image.blend(top, bottom, blend), (0, d))
        image.paste(Image.blend(bottom, top, blend), (0, SIZE-1-d))
    return image


def create():
    base = tile()
    sheet = Image.new('RGB', (SIZE, SIZE*FRAMES))
    # Vanilla uses a 4-frame flipbook. Repeat the user's still image without
    # introducing movement or fake emissive lighting not requested by the user.
    for i in range(FRAMES):
        sheet.paste(base, (0, SIZE*i))
    return sheet


def main():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    create().save(OUTPUT, optimize=True)
    print(OUTPUT, OUTPUT.stat().st_size, 'bytes')

if __name__ == '__main__':
    main()
