#!/usr/bin/env python3
"""Build modestly sized, looped lava sheets from the user's lava photograph.

Each sheet contains four 128px photo-based frames; flow frames are tiled 2x2
for the vanilla replicate=2 UV. This is a visual animation, not fluid physics
or dynamic emissive lighting. Pillow 13.0.0; run from repository root.
"""
from pathlib import Path
import math
from PIL import Image, ImageChops, ImageOps
from build_water_fancy_experiment import match_edges

ROOT=Path('minecraft')
SOURCE=ROOT/'lava-reference/lava.jpg'
BLOCKS=ROOT/'realistic-dirt/textures/blocks'
SIZE=128
FRAMES=4


def tile():
    with Image.open(SOURCE) as src:
        image=ImageOps.fit(ImageOps.exif_transpose(src).convert('RGB'),(SIZE,SIZE),Image.Resampling.LANCZOS)
    return match_edges(image)


def frame(base,index):
    # Smooth periodic shifts of the photo, not physical movement. Align the
    # first and last stages; the edge blending reduces wrapping seams.
    angle=2*math.pi*(index%FRAMES)/FRAMES
    return ImageChops.offset(base,round(2*math.sin(angle)),round(2*(1-math.cos(angle))))


def create():
    base=tile()
    still=Image.new('RGB',(SIZE,SIZE*FRAMES))
    flow=Image.new('RGB',(SIZE*2,SIZE*2*FRAMES))
    for i in range(FRAMES):
        f=frame(base,i);still.paste(f,(0,SIZE*i))
        for x in (0,SIZE):
            for y in (0,SIZE):flow.paste(f,(x,SIZE*2*i+y))
    return {BLOCKS/'lava_still.png':still,BLOCKS/'lava_flow.png':flow}


def main():
    for path,im in create().items():
        path.parent.mkdir(parents=True,exist_ok=True);im.save(path,optimize=True)
        print(path,path.stat().st_size,'bytes')

if __name__=='__main__':main()
