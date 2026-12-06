#!/usr/bin/env python3
"""Adapt the two barrel photos to Bedrock's four vanilla texture slots.

The photographic side and closed lid are used directly. The opposite end is
inferred by retouching the lid latch; the open lid is a shaded illustration,
not real geometry. Requires Pillow 13.0.0 and NumPy.
"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

ROOT=Path('minecraft')
REF=ROOT/'barrel-reference'
OUT=ROOT/'realistic-dirt/textures/blocks'
SIZE=512


def load(name):
    with Image.open(REF/f'{name}.jpg') as src:
        image=ImageOps.exif_transpose(src).convert('RGB')
    if image.size!=(1024,1024):raise ValueError('Unexpected barrel photo dimensions')
    return image


def bottom_from_lid(lid):
    # Retouch the square metal latch with adjacent wood; nothing else is moved.
    result=lid.copy()
    source=lid.crop((540,170,690,325))
    mask=Image.new('L',source.size)
    ImageDraw.Draw(mask).rectangle((7,7,143,148),fill=255)
    mask=mask.filter(ImageFilter.GaussianBlur(5))
    result.paste(source,(685,170),mask)
    return result


def opened(bottom):
    # Simulate a shadowed square interior, while retaining the photographed rim.
    # It is an opaque image on the vanilla flat face, not an actual hole.
    image=np.asarray(bottom,dtype=np.float32)
    y,x=np.mgrid[0:1024,0:1024]
    d=np.minimum.reduce((x-105,918-x,y-105,918-y)).astype(np.float32)
    # Feather from the original rim into a dark, deeper inner opening.
    inside=np.clip(d/105.0,0,1)
    inside=inside*inside*(3-2*inside)
    # A small vertical light gradient suggests the wooden inside walls.
    shading=np.clip(0.29+0.12*y/1024,0,1)
    factor=1.0-inside*(1.0-shading)
    return Image.fromarray(np.clip(image*factor[...,None],0,255).astype(np.uint8),'RGB')


def create():
    side=load('side');lid=load('lid');bottom=bottom_from_lid(lid)
    full={'barrel_side':side,'barrel_top':lid,'barrel_bottom':bottom,'barrel_top_open':opened(bottom)}
    return {OUT/f'{key}.png':im.resize((SIZE,SIZE),Image.Resampling.LANCZOS) for key,im in full.items()}


def main():
    for path,image in create().items():
        image.save(path,optimize=True);print(path,path.stat().st_size)

if __name__=='__main__':main()
