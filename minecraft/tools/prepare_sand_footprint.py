#!/usr/bin/env python3
"""Make a feathered, photo-derived sand footprint; no terrain deformation.

The footprint and shadows come from the supplied JPEG. A modest colour shift
uses the ordinary sand texture to soften the seam; appearance still depends on
lighting and resource packs. Run from the repo root with Pillow 13.0.0.
"""
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps, ImageStat

ROOT=Path('minecraft')
REFERENCE=ROOT/'sand-footprints/reference/sand-footprints.jpg'
SAND=ROOT/'realistic-dirt/textures/blocks/sand.png'
OUTPUT=ROOT/'sand-footprints/resources/textures/particle/aegis_sand_footprint.png'


def prepare():
    with Image.open(REFERENCE) as src:
        # Align the left-hand print, retaining its raised edge and real shadows.
        crop=ImageOps.exif_transpose(src).convert('RGBA').crop((255,280,530,690))
    crop=crop.rotate(10,Image.Resampling.BICUBIC,expand=True).crop((38,28,303,432)).resize((256,512),Image.Resampling.LANCZOS)
    with Image.open(SAND) as tile:
        target=ImageStat.Stat(tile.convert('RGB')).mean
    original=crop.convert('RGB')
    samples=[original.crop((8,100,32,410)),original.crop((224,100,248,410))]
    source=[sum(ImageStat.Stat(s).mean[i] for s in samples)/len(samples) for i in range(3)]
    channels=[]
    for band,want,have in zip(original.split(),target,source):
        delta=(want-have)*0.55
        channels.append(band.point([max(0,min(255,round(v+delta*(.4+.6*v/255)))) for v in range(256)]))
    image=Image.merge('RGB',channels).convert('RGBA')
    mask=Image.new('L',image.size,0)
    ImageDraw.Draw(mask).rounded_rectangle((15,15,241,497),radius=45,fill=245)
    mask=mask.filter(ImageFilter.GaussianBlur(13))
    # The geometric edge is guaranteed transparent, preventing a hard seam
    # where even a blurred mask would otherwise be clipped by the PNG border.
    taper=Image.new('L',image.size)
    taper.putdata([round(255*max(0,min(1,min(x,y,255-x,511-y)/14)))
                   for y in range(512) for x in range(256)])
    mask=ImageChops.multiply(mask,taper)
    image.putalpha(ImageChops.multiply(mask,crop.getchannel('A')))
    return image


def main():
    OUTPUT.parent.mkdir(parents=True,exist_ok=True)
    prepare().save(OUTPUT,optimize=True)
    print('Prepared',OUTPUT)

if __name__=='__main__':main()
