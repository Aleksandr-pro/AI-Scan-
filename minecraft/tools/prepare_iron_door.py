#!/usr/bin/env python3
"""Prepare an iron door and trapdoor from two supplied images.

The four dark window interiors in each photo become transparent; photographed
metal bevels, hinges and the handle remain opaque. Vanilla cuboid geometry and
mechanics are unchanged. Requires Pillow 13.0.0; run from repository root.
"""
from pathlib import Path
from PIL import Image,ImageDraw,ImageOps

ROOT=Path('minecraft')
REF=ROOT/'iron-door-reference'
BLOCKS=ROOT/'realistic-dirt/textures/blocks'
ITEMS=ROOT/'realistic-dirt/textures/items'
SIZE=512
# Only dark opening interiors; leave their photographed beveled metal borders.
DOOR_HOLES=((203,98,384,222),(464,98,646,222),(203,312,384,437),(464,312,646,437))
TRAP_HOLES=((201,202,419,415),(605,202,823,415),(201,592,419,804),(605,592,823,804))


def source(name,size,holes,crop):
    with Image.open(REF/f'{name}.jpg') as img:im=ImageOps.exif_transpose(img).convert('RGB')
    if im.size!=size:raise ValueError(f'Unexpected {name} image size')
    mask=Image.new('L',size,255);draw=ImageDraw.Draw(mask)
    for box in holes:draw.rectangle(box,fill=0)
    out=im.convert('RGBA');out.putalpha(mask)
    return out.crop(crop)


def create():
    door=source('door',(848,1264),DOOR_HOLES,(90,0,758,1264)).resize((SIZE,SIZE*2),Image.Resampling.LANCZOS)
    trap=source('trapdoor',(1024,1024),TRAP_HOLES,(9,9,1015,1015)).resize((SIZE,SIZE),Image.Resampling.LANCZOS)
    # Inventory icon is a small full-height door on a transparent square.
    icon=Image.new('RGBA',(256,256));part=door.resize((120,240),Image.Resampling.LANCZOS)
    icon.alpha_composite(part,(68,8))
    return {BLOCKS/'door_iron_upper.png':door.crop((0,0,SIZE,SIZE)),
            BLOCKS/'door_iron_lower.png':door.crop((0,SIZE,SIZE,SIZE*2)),
            BLOCKS/'iron_trapdoor.png':trap,ITEMS/'door_iron.png':icon}


def main():
    for path,image in create().items():
        image.save(path,optimize=True);print(path,path.stat().st_size)

if __name__=='__main__':main()
