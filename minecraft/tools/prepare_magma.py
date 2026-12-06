#!/usr/bin/env python3
"""Prepare the supplied photo as Bedrock's three-frame magma block flipbook.

The rock stays fixed; warm cracks pulse very subtly. No emissive shader,
lighting or block mechanics are added. Pillow 13.0.0 and NumPy are required.
"""
from pathlib import Path
import math
import numpy as np
from PIL import Image,ImageOps
from build_water_fancy_experiment import match_edges

ROOT=Path('minecraft')
SOURCE=ROOT/'magma-reference/magma.jpg'
OUTPUT=ROOT/'realistic-dirt/textures/blocks/magma.png'
SIZE=256
FRAMES=3


def tile():
    with Image.open(SOURCE) as src:
        image=ImageOps.fit(ImageOps.exif_transpose(src).convert('RGB'),(SIZE,SIZE),Image.Resampling.LANCZOS)
    return match_edges(image)


def frame(base,index):
    a=np.asarray(base,dtype=np.float32)
    r,g,b=a[:,:,0],a[:,:,1],a[:,:,2]
    heat=np.clip((r-0.4*g-0.6*b)/160,0,1)*np.clip((r-85)/150,0,1)
    pulse=math.sin(2*math.pi*(index%FRAMES)/FRAMES)
    shift=heat[:,:,None]*np.array([7,10,3],dtype=np.float32)*pulse
    return Image.fromarray(np.clip(np.rint(a+shift),0,255).astype(np.uint8),'RGB')


def create():
    base=tile();sheet=Image.new('RGB',(SIZE,SIZE*FRAMES))
    for i in range(FRAMES):sheet.paste(frame(base,i),(0,i*SIZE))
    return sheet


def main():
    image=create();image.save(OUTPUT,optimize=True)
    print(OUTPUT,OUTPUT.stat().st_size,'bytes')

if __name__=='__main__':main()
