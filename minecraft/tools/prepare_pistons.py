#!/usr/bin/env python3
"""Prepare photo-based ordinary and sticky Bedrock piston textures (Pillow).

Bedrock uses shared side/bottom textures and separate animated piston-arm
atlases. The vanilla arm UV layout is retained, including the unmodified rod.
Realism is photographic, not new geometry; visual orientation is untested.
"""
from pathlib import Path
from PIL import Image,ImageOps

REF=Path('minecraft/piston-reference')
ROOT=Path('minecraft/realistic-dirt')
BLOCK=ROOT/'textures/blocks'
ARM=ROOT/'textures/entity/pistonarm'
SIZE=256
SCALE=4


def crop(image,box):
    return ImageOps.fit(image.crop(box).convert('RGB'),(SIZE,SIZE),Image.Resampling.LANCZOS)


def create():
    with Image.open(REF/'normal.jpg') as im:normal=ImageOps.exif_transpose(im).convert('RGB')
    with Image.open(REF/'sticky.jpg') as im:sticky=ImageOps.exif_transpose(im).convert('RGB')
    if normal.size!=(1024,1024) or sticky.size!=(1024,1024):raise ValueError('Unexpected reference size')
    # Aligned tiles exclude the black gutters and the lower-right illustration.
    side=crop(normal,(12,10,333,329));bottom=crop(normal,(346,342,655,655))
    top=crop(normal,(344,9,657,330));sticky_top=crop(sticky,(344,9,677,334))
    inner=crop(normal,(666,340,982,655))
    output={BLOCK/'piston_side.png':side,BLOCK/'piston_bottom.png':bottom,
            BLOCK/'piston_inner.png':inner,BLOCK/'piston_top_normal.png':top,
            BLOCK/'piston_top_sticky.png':sticky_top}
    for filename,face in [('pistonArm',top),('pistonArmSticky',sticky_top)]:
        arm=Image.open(REF/f'vanilla-{filename}.png').convert('RGBA').resize((128*SCALE,32*SCALE),Image.Resampling.NEAREST)
        # Bedrock's vanilla 128x32 pistonArm atlas: front and reverse of the
        # 16x16 head, plus its four 16x4 edge strips. Original rod preserved.
        arm.paste(face.resize((16*SCALE,16*SCALE),Image.Resampling.LANCZOS).convert('RGBA'),(16*SCALE,0))
        arm.paste(inner.resize((16*SCALE,16*SCALE),Image.Resampling.LANCZOS).convert('RGBA'),(32*SCALE,0))
        strip=side.resize((16*SCALE,4*SCALE),Image.Resampling.LANCZOS).convert('RGBA')
        for x in (0,16,32,48):arm.paste(strip,(x*SCALE,16*SCALE))
        output[ARM/f'{filename}.png']=arm
    return output


def main():
    for path,im in create().items():
        path.parent.mkdir(parents=True,exist_ok=True);im.save(path,optimize=True)
        print(path, path.stat().st_size)

if __name__=='__main__':main()
