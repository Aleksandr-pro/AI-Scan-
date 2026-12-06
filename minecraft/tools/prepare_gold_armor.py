#!/usr/bin/env python3
"""Adapt user-supplied gold armor views to Bedrock's vanilla armor UVs.

The artwork is not a UV map. Separate front/back/side photos are resampled to
vanilla cuboid faces; black backdrop pixels are removed for inventory icons
and blended into gold for rectangular model faces. Vanilla model alpha
is retained. Pillow 13.0.0, NumPy and OpenCV; run from repository root.
"""
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageOps

ROOT=Path('minecraft')
REF=ROOT/'gold-armor-reference'
OUTPUT=ROOT/'realistic-dirt/textures'
SCALE=16
ICON=256
# Boxes describe actual views in the two supplied sheets (not game UVs).
CROPS={
 'helmet_front':('front',(68,12,405,370)),
 'helmet_side':('sides',(27,22,276,302)),
 'helmet_back':('sides',(282,19,505,302)),
 'chest_front':('front',(420,29,1018,550)),
 'chest_side':('sides',(509,25,764,449)),
 'chest_back':('sides',(765,27,1192,454)),
 'shoulder':('front',(408,30,627,233)),
 'glove':('front',(53,775,231,994)),
 'legs_front':('front',(72,384,232,751)),
 'legs_side':('sides',(49,322,230,652)),
 'legs_back':('sides',(258,323,487,647)),
 'boot_front':('front',(491,590,729,980)),
 'boot_side':('sides',(453,511,714,861)),
 'boot_back':('sides',(997,512,1138,861)),
 'icon_legs':('front',(70,382,424,752)),
 'icon_boots':('front',(490,589,975,981)),
}


def load_views():
    result={}
    for name,size in [('front',(1024,1024)),('sides',(1200,896))]:
        with Image.open(REF/f'{name}.jpg') as source:
            im=ImageOps.exif_transpose(source).convert('RGB')
        if im.size!=size:raise ValueError(f'Unexpected {name} dimensions')
        result[name]=im
    return result


def parts():
    views=load_views()
    return {key:views[view].crop(box) for key,(view,box) in CROPS.items()}


def extend_gold(image):
    """Blend away the black backdrop into a clean nearby gold plate.

    A small genuine gold patch is the fill beneath the silhouette. This avoids
    both black matte and streaks extending across the cuboid's rectangular UV.
    """
    pixels=np.asarray(image.convert('RGB'),dtype=np.float32)
    with Image.open(REF/'front.jpg') as source:
        fill=source.convert('RGB').crop((660,235,760,315)).resize(image.size,Image.Resampling.LANCZOS)
    base=np.asarray(fill,dtype=np.float32)
    level=pixels.max(axis=2)
    weight=np.clip((level-32)/60,0,1)
    weight=cv2.GaussianBlur(weight,(3,3),0.5)
    # Lighten only dark matte-contaminated edge pixels; keep real metal details.
    boost=np.maximum(1,70/np.maximum(level,1))
    clean=np.clip(pixels*boost[:,:,None],0,255)
    result=clean*weight[:,:,None]+base*(1-weight[:,:,None])
    return Image.fromarray(np.clip(result,0,255).astype('uint8'),'RGB').convert('RGBA')


def icon_cutout(image):
    """Remove black backdrop; keep interior dark detailing where unconnected."""
    p=np.asarray(image.convert('RGB'));level=p.max(axis=2).astype(np.int16)
    dark=(level<52).astype(np.uint8)
    _,labels,_,_=cv2.connectedComponentsWithStats(dark,8)
    edges=np.concatenate((labels[0,:],labels[-1,:],labels[:,0],labels[:,-1]))
    ids={int(x) for x in edges if x}; background=np.isin(labels,list(ids)).astype(np.uint8)
    near=cv2.dilate(background,np.ones((5,5),np.uint8)).astype(bool)
    alpha=np.full(level.shape,255,dtype=np.uint8)
    alpha[near]=np.clip((level[near]-16)*255//45,0,255).astype(np.uint8)
    alpha[background.astype(bool) & (level<=16)]=0
    # Straight-alpha colors around the outline use nearby gold, not black matte.
    clean=np.asarray(extend_gold(image)).copy()
    rgb=p.copy();edge=(alpha<255)&(alpha>0);rgb[edge]=clean[edge,:3]
    out=Image.fromarray(rgb,'RGB').convert('RGBA');out.putalpha(Image.fromarray(alpha,'L'))
    return out


def layer(name,images):
    with Image.open(REF/f'vanilla-{name}.png') as raw:
        alpha=raw.convert('RGBA').getchannel('A').resize((64*SCALE,32*SCALE),Image.Resampling.NEAREST)
    atlas=Image.new('RGBA',(64*SCALE,32*SCALE),(130,76,20,255))
    extended={key:extend_gold(images[key]) for key in images}
    def place(key,box):
        x,y,w,h=box
        atlas.paste(extended[key].resize((w*SCALE,h*SCALE),Image.Resampling.LANCZOS),(x*SCALE,y*SCALE))
    if name=='gold_1':
        for key,box in [('helmet_front',(8,0,8,8)),('helmet_side',(0,8,8,8)),
                        ('helmet_front',(8,8,8,8)),('helmet_side',(16,8,8,8)),('helmet_back',(24,8,8,8)),
                        ('chest_side',(20,16,8,4)),('chest_front',(20,20,8,12)),
                        ('chest_back',(32,20,8,12)),('chest_side',(16,20,4,12)),('chest_side',(28,20,4,12)),
                        ('shoulder',(44,16,4,4))]:place(key,box)
        # Build a continuous arm from the supplied shoulder and glove views.
        for x in (40,44,48,52):
            place('shoulder',(x,20,4,7));place('glove',(x,27,4,5))
        for key,x in [('boot_side',0),('boot_front',4),('boot_side',8),('boot_back',12)]:place(key,(x,26,4,6))
        place('boot_front',(8,16,4,4))
    elif name=='gold_2':
        for key,x in [('legs_side',0),('legs_front',4),('legs_side',8),('legs_back',12)]:place(key,(x,20,4,12))
        place('legs_front',(4,16,4,4))
        for key,box in [('legs_front',(20,20,8,12)),('legs_back',(32,20,8,12)),
                        ('legs_side',(16,20,4,12)),('legs_side',(28,20,4,12))]:place(key,box)
    else:raise ValueError(name)
    atlas.putalpha(alpha)
    return atlas


def icon(image):
    out=icon_cutout(image);out.thumbnail((ICON-16,ICON-16),Image.Resampling.LANCZOS)
    result=Image.new('RGBA',(ICON,ICON));result.alpha_composite(out,((ICON-out.width)//2,(ICON-out.height)//2))
    return result


def create():
    images=parts()
    result={OUTPUT/f'models/armor/{n}.png':layer(n,images) for n in ('gold_1','gold_2')}
    for name,part in [('helmet','helmet_front'),('chestplate','chest_front'),('leggings','icon_legs'),('boots','icon_boots')]:
        result[OUTPUT/f'items/gold_{name}.png']=icon(images[part])
    return result


def main():
    for path,im in create().items():
        path.parent.mkdir(parents=True,exist_ok=True);im.save(path,optimize=True)
        print(path,path.stat().st_size)

if __name__=='__main__':main()
