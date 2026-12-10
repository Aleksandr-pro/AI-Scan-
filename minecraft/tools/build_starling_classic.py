#!/usr/bin/env python3
"""Build a standalone, non-Vibrant Bedrock atmosphere pack. Requires Pillow.

The water is a procedural, looping grayscale texture tinted by Bedrock, not a
shader. Output dimensions and 32 frames follow Mojang's vanilla flipbook.
"""
import math
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / 'starling-classic'
OUTPUT = ROOT / 'starling-classic.mcpack'
FRAMES = 32
TAU = 2 * math.pi


def water(size, flowing):
    sheet = Image.new('RGBA', (size, size * FRAMES))
    px = sheet.load()
    # Frequencies are integer over the tile and in time: no seams in space or
    # abrupt time loop. Multiple diagonal waves evoke Starling's wave normals.
    for t in range(FRAMES):
        phase = TAU * t / FRAMES
        for y in range(size):
            v = TAU * y / size
            for x in range(size):
                u = TAU * x / size
                a = math.sin(2*u + v + phase)
                b = math.sin(-u + 3*v - phase)
                c = math.sin(4*u - 2*v + 2*phase)
                detail = math.sin(3*u + 4*v - 2*phase)
                wave = .45*a + .28*b + .16*c + .11*detail
                # Modest highlights are baked in, not real reflections.
                brightness = round(max(0, min(255, 197 + 30*wave)))
                px[x, t*size+y] = (brightness, brightness, brightness, 255 if flowing else 240)
    return sheet


def sun():
    size = 128
    image = Image.new('RGBA', (size, size))
    px = image.load()
    for y in range(size):
        for x in range(size):
            r = math.hypot(x + .5 - size/2, y + .5 - size/2) / (size/2)
            # A round disk with a restrained pre-painted halo. It cannot glow
            # over geometry or simulate sun rays; outside the square is clear.
            disk = max(0.0, min(1.0, (0.37-r)/0.035))
            halo = 0.18 * max(0.0, 1-r/0.95)**2
            alpha = round(255 * min(1.0, disk + halo))
            px[x, y] = (255, 247, 224, alpha)
    return image


def icon():
    im = Image.new('RGB', (128, 128), '#557994')
    draw = ImageDraw.Draw(im)
    for y in range(80):
        t = y/80
        draw.line((0,y,127,y), fill=(int(51+61*t), int(91+74*t), int(126+67*t)))
    draw.ellipse((48, 21, 80, 53), fill='#fff3d5')
    draw.polygon([(0,85),(22,67),(41,82),(69,59),(100,83),(128,73),(128,128),(0,128)], fill='#394c4d')
    draw.rectangle((0,99,128,128), fill='#456f7a')
    for y in (105, 113, 122):
        draw.line((8,y,42,y), fill='#9bb6b7', width=1)
        draw.line((66,y+2,108,y+2), fill='#9bb6b7', width=1)
    return im


def main():
    blocks = PACK / 'textures/blocks'
    environment = PACK / 'textures/environment'
    blocks.mkdir(parents=True, exist_ok=True)
    environment.mkdir(parents=True, exist_ok=True)
    water(32, False).save(blocks / 'water_still_grey.png')
    water(64, True).save(blocks / 'water_flow_grey.png')
    sun().save(environment / 'sun.png')
    icon().save(PACK / 'pack_icon.png')
    with ZipFile(OUTPUT, 'w', ZIP_DEFLATED, compresslevel=9) as archive:
        for path in sorted(PACK.rglob('*')):
            if path.is_file():
                archive.write(path, path.relative_to(PACK).as_posix())
    print(f'Built {OUTPUT} ({OUTPUT.stat().st_size} bytes)')


if __name__ == '__main__':
    main()
