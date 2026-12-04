#!/usr/bin/env python3
"""Prepare seven photographic 512px trapdoor textures; no geometry is changed.

White backdrops are removed only from the three reference images with white
cut-outs. The mangrove opening is masked by hand; birch's light lattice cells
are retained as depicted. Requirements: Pillow 13.0.0, NumPy, OpenCV.
"""
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT=Path('minecraft')
REF=ROOT/'trapdoor-reference'
BLOCKS=ROOT/'realistic-dirt/textures/blocks'
MAPPING={'oak':'trapdoor', 'spruce':'spruce_trapdoor', 'birch':'birch_trapdoor',
         'jungle':'jungle_trapdoor', 'acacia':'acacia_trapdoor',
         'dark_oak':'dark_oak_trapdoor', 'mangrove':'mangrove_trapdoor'}
SEEDS={
    'oak':[(250,250),(750,250),(250,750),(750,750)],
    'jungle':[(300,350),(700,350),(300,650),(700,650)],
    'acacia':[(500,250),(500,500),(500,750)],
}


def cut_white(rgb, seeds):
    # Select only white regions connected to known holes, so pale wood is kept.
    a=np.asarray(rgb); white=(a.min(axis=2)>=245).astype(np.uint8)
    _,labels,_,_=cv2.connectedComponentsWithStats(white, 8)
    chosen={int(labels[y,x]) for x,y in seeds}
    if 0 in chosen or len(chosen)!=len(seeds):
        raise ValueError(f'White holes not found separately: {seeds} {chosen}')
    core=np.isin(labels,list(chosen)).astype(np.uint8)
    near=cv2.dilate(core,np.ones((7,7),np.uint8),iterations=1).astype(bool)
    # A narrow antialiased transition at JPEG edges; wood beyond the hole is opaque.
    opacity=np.full(a.shape[:2],255,np.uint8)
    white_distance=255-a.min(axis=2).astype(np.int16)
    opacity[near]=np.clip((white_distance[near]-12)*255//24,0,255).astype(np.uint8)
    return Image.fromarray(opacity,'L')


def create(name):
    with Image.open(REF/f'{name}.jpg') as im: image=im.convert('RGB')
    if image.size!=(1024,1024):raise ValueError('Unexpected reference dimensions')
    rgba=image.convert('RGBA')
    if name in SEEDS:
        rgba.putalpha(cut_white(image,SEEDS[name]))
    if name=='mangrove':
        # Follow the stepped inner opening, leaving the surrounding wooden bevel.
        alpha=Image.new('L',(1024,1024),255); draw=ImageDraw.Draw(alpha)
        draw.polygon([(395,310),(628,310),(628,328),(678,328),(678,377),
                      (711,377),(711,628),(678,628),(678,668),(628,668),
                      (628,695),(395,695),(395,668),(345,668),(345,628),
                      (312,628),(312,377),(345,377),(345,328),(395,328)],fill=0)
        rgba.putalpha(alpha)
        # Remove surrounding wall, framing the door itself as a square texture.
        rgba=rgba.crop((40,45,984,989))
    elif name=='dark_oak':
        rgba=rgba.crop((40,45,984,989))
    return rgba.resize((512,512),Image.Resampling.LANCZOS)


def main():
    for name,key in MAPPING.items():
        dest=BLOCKS/f'{key}.png';create(name).save(dest,optimize=True)
        print(dest,dest.stat().st_size)

if __name__=='__main__':main()
