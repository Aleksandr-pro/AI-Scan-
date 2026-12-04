#!/usr/bin/env python3
"""Adapt the supplied illustration to Bedrock's vanilla iron armor atlases.

The original is a concept sheet, not the game's UV layout. Front/back/side
crops are resampled onto the vanilla cuboids; their original transparency is
preserved. This cannot change geometry, trims, glint or mirrored limbs.
Pillow 13.0.0 and OpenCV are required; run from repository root.
"""
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageOps

ROOT=Path('minecraft')
REF=ROOT/'iron-armor-reference'
OUTPUT=ROOT/'realistic-dirt/textures'
SCALE=16  # 64x32 vanilla UV -> 1024x512
ICON=256
CROPS={
 'helmet_front':(90,8,381,246), 'helmet_top':(414,16,653,256),
 'helmet_side':(686,16,946,257),
 'chest_front':(7,272,442,600), 'chest_back':(457,278,726,591),
 'arm':(741,283,882,596),
 'legs_front':(57,611,394,1001), 'legs_back':(434,611,696,1001),
 'boot':(726,692,859,972),
}


def cut_white(image):
    a=np.asarray(image.convert('RGB'))
    white=(a.min(axis=2)>242).astype(np.uint8)
    _,lab,_,_=cv2.connectedComponentsWithStats(white,8)
    edges=np.concatenate((lab[0,:],lab[-1,:],lab[:,0],lab[:,-1]))
    ids=set(int(x) for x in edges if x)
    mask=np.isin(lab,list(ids)).astype('uint8')
    # Clean residual light JPEG fringe only in the vicinity of the background.
    near=cv2.dilate(mask,np.ones((5,5),np.uint8)).astype(bool)
    distance=255-a.min(axis=2).astype('int16')
    alpha=np.full(a.shape[:2],255,np.uint8)
    alpha[near]=np.clip((distance[near]-12)*255//25,0,255).astype('uint8')
    out=Image.fromarray(a).convert('RGBA');out.putalpha(Image.fromarray(alpha))
    return out


def source_parts():
    with Image.open(REF/'iron-armor.jpg') as im: image=ImageOps.exif_transpose(im).convert('RGB')
    if image.size!=(1024,1024):raise ValueError('Unexpected armor reference dimensions')
    return {name:cut_white(image.crop(box)) for name,box in CROPS.items()}


def layer(name,parts):
    with Image.open(REF/f'vanilla-{name}.png') as raw:
        alpha=raw.convert('RGBA').getchannel('A').resize((64*SCALE,32*SCALE),Image.Resampling.NEAREST)
    # Dark metallic base fills missing/unillustrated edges without white seams.
    atlas=Image.new('RGBA',(64*SCALE,32*SCALE),(47,49,53,255))
    def place(part,box):
        x,y,w,h=box
        patch=parts[part].resize((w*SCALE,h*SCALE),Image.Resampling.LANCZOS)
        atlas.alpha_composite(patch,(x*SCALE,y*SCALE))
    if name=='iron_1':
        # Bedrock humanoid 64x32 box UV: head at (0,0), torso at (16,16),
        # arm at (40,16), legs at (0,16). Opposite limbs are mirrored.
        for part,box in [('helmet_top',(8,0,8,8)),('helmet_side',(0,8,8,8)),
                         ('helmet_front',(8,8,8,8)),('helmet_side',(16,8,8,8)),('helmet_top',(24,8,8,8)),
                         ('chest_back',(20,16,8,4)),('chest_front',(20,20,8,12)),
                         ('chest_back',(32,20,8,12)),('chest_back',(16,20,4,12)),('chest_back',(28,20,4,12)),
                         ('arm',(44,16,4,4)),('arm',(40,20,4,12)),('arm',(44,20,4,12)),
                         ('arm',(48,20,4,12)),('arm',(52,20,4,12))]:place(part,box)
        # Vanilla boots are visible only on the lower six rows of leg UVs.
        for x in (0,4,8,12):place('boot',(x,26,4,6))
        place('boot',(8,16,4,4))
    elif name=='iron_2':
        for x in (0,4,8,12):place('legs_front' if x==4 else 'legs_back',(x,20,4,12))
        place('legs_front',(4,16,4,4))
        for part,box in [('legs_front',(20,20,8,12)),('legs_back',(32,20,8,12)),
                         ('legs_back',(16,20,4,12)),('legs_back',(28,20,4,12))]:place(part,box)
    else:raise ValueError(name)
    # Match vanilla alpha exactly, preserving the player's face and slots.
    atlas.putalpha(alpha)
    return atlas


def icon(part):
    img=part.copy(); img.thumbnail((ICON-16,ICON-16),Image.Resampling.LANCZOS)
    result=Image.new('RGBA',(ICON,ICON))
    result.alpha_composite(img,((ICON-img.width)//2,(ICON-img.height)//2))
    return result


def create():
    parts=source_parts()
    images={OUTPUT/f'models/armor/{name}.png':layer(name,parts) for name in ('iron_1','iron_2')}
    for item,part in [('iron_helmet','helmet_front'),('iron_chestplate','chest_front'),
                      ('iron_leggings','legs_front'),('iron_boots','boot')]:
        images[OUTPUT/f'items/{item}.png']=icon(parts[part])
    return images


def main():
    for path,image in create().items():
        path.parent.mkdir(parents=True,exist_ok=True);image.save(path,optimize=True)
        print(path,path.stat().st_size)

if __name__=='__main__':main()
