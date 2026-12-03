#!/usr/bin/env python3
"""Compose a transparent Bedrock wooden-sword sprite from the supplied parts.

Pillow, NumPy and opencv-python-headless required. The photo is a parts sheet,
not a ready-to-use sprite: blade, crossguard, grip and pommel are assembled into
one flat diagonal icon. No custom model or item behavior is changed.
"""
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageOps

REF=Path('minecraft/wooden-sword-reference/wooden-sword.jpg')
OUT=Path('minecraft/realistic-dirt/textures/items/wood_sword.png')


def piece(image,box):
    crop=image.crop(box).convert('RGB')
    data=np.asarray(crop)
    # The sheet's almost uniform black backdrop touches the crop boundary.
    # Keep enclosed dark wood and dark leather while removing connected backdrop.
    mx=data.max(axis=2); mn=data.min(axis=2)
    dark=((mx < 57) & (mx.astype('int16')-mn < 23)).astype('uint8')
    count,labels=cv2.connectedComponents(dark,connectivity=8)
    edge=np.unique(np.concatenate((labels[0],labels[-1],labels[:,0],labels[:,-1])))
    edge=edge[edge!=0]
    background=np.isin(labels,edge) if count>1 else np.zeros(mx.shape,bool)
    opaque=(~background).astype('uint8')
    count,objects,stats,_=cv2.connectedComponentsWithStats(opaque,connectivity=8)
    if count>1:
        largest=1+int(np.argmax(stats[1:,cv2.CC_STAT_AREA]))
        opaque=(objects==largest).astype('uint8')
    dist=cv2.distanceTransform(opaque,cv2.DIST_L2,3)
    alpha=np.clip(dist/1.5*255,0,255).astype('uint8')
    rgba=np.dstack((data,alpha))
    return Image.fromarray(rgba)


def prepare():
    with Image.open(REF) as src:
        image=ImageOps.exif_transpose(src).convert('RGB')
    if image.size!=(832,1292):raise ValueError('Unexpected source dimensions')
    # Long toothed panels have their tips at the bottom of the parts sheet.
    # Rotate both as a single blade so the point faces away from the hilt.
    left=piece(image,(40,15,242,1276)).resize((118,700),Image.Resampling.LANCZOS)
    right=piece(image,(282,15,466,1276)).resize((118,700),Image.Resampling.LANCZOS)
    blade=Image.new('RGBA',(224,700));blade.alpha_composite(left,(0,0));blade.alpha_composite(right,(106,0))
    blade=blade.rotate(180)
    # Grip and guard are distinct parts from the reference; blend through alpha
    # rather than pasting the black background into the item sprite.
    # The dark leather is close to the background value: use the known
    # rectangular grip silhouette, not the background brightness classifier.
    grip=image.crop((510,103,636,773)).convert('RGBA')
    mask=Image.new('L',grip.size);ImageDraw.Draw(mask).rounded_rectangle((2,1,grip.width-3,grip.height-2),radius=8,fill=255)
    grip.putalpha(mask)
    grip=grip.resize((76,210),Image.Resampling.LANCZOS)
    guard=piece(image,(434,765,811,1044)).resize((260,105),Image.Resampling.LANCZOS)
    pommel=piece(image,(469,1055,681,1268)).resize((78,58),Image.Resampling.LANCZOS)
    assembled=Image.new('RGBA',(320,1024))
    assembled.alpha_composite(blade,(48,12))
    assembled.alpha_composite(grip,(122,755))
    assembled.alpha_composite(guard,(30,684))
    assembled.alpha_composite(pommel,(121,940))
    # Vanilla item artwork points up-right with handle bottom-left.
    angled=assembled.rotate(-45,resample=Image.Resampling.BICUBIC,expand=True)
    bbox=angled.getchannel('A').getbbox()
    angled=angled.crop(bbox)
    angled.thumbnail((486,486),Image.Resampling.LANCZOS)
    result=Image.new('RGBA',(512,512))
    result.alpha_composite(angled,((512-angled.width)//2,(512-angled.height)//2))
    return result


def main():
    OUT.parent.mkdir(parents=True,exist_ok=True)
    prepare().save(OUT,optimize=True)
    print('Prepared',OUT,OUT.stat().st_size,'bytes')

if __name__=='__main__':main()
