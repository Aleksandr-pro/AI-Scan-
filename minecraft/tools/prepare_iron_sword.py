#!/usr/bin/env python3
"""Assemble a flat Bedrock iron-sword sprite from the user's parts sheet.

Uses the first supplied image for the steel blade, crossguard, leather grip
and pommel, and the second as a visual assembly reference. Pillow only; this
is not a 3-D model or a change to iron-sword gameplay.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps

REFERENCE=Path('minecraft/iron-sword-reference/parts.jpg')
OUTPUT=Path('minecraft/realistic-dirt/textures/items/iron_sword.png')


def masked(image,box,points):
    image=image.crop(box).convert('RGBA')
    scale=3
    mask=Image.new('L',(image.width*scale,image.height*scale),0)
    local=[((x-box[0])*scale,(y-box[1])*scale) for x,y in points]
    ImageDraw.Draw(mask).polygon(local,fill=255)
    image.putalpha(mask.resize(image.size,Image.Resampling.LANCZOS))
    return image


def prepare():
    with Image.open(REFERENCE) as src:im=ImageOps.exif_transpose(src).convert('RGB')
    if im.size!=(559,768):raise ValueError('Unexpected reference dimensions')
    # One blade is a complete face, not two halves. Its point is already up.
    blade=masked(im,(59,12,165,756),[(108,14),(118,14),(163,85),(163,664),(146,664),(146,688),(132,713),(122,736),(121,752),(99,752),(98,736),(84,710),(78,688),(78,664),(61,664),(61,85)])
    blade=blade.resize((150,725),Image.Resampling.LANCZOS)
    grip=im.crop((335,88,420,523)).convert('RGBA')
    m=Image.new('L',grip.size);ImageDraw.Draw(m).rounded_rectangle((1,1,grip.width-2,grip.height-2),radius=5,fill=255);grip.putalpha(m)
    grip=grip.resize((70,202),Image.Resampling.LANCZOS)
    # The middle left-hand cross piece is the front of the guard; its right
    # side touches a separate pommel piece on the sheet, so exclude that part.
    guard=masked(im,(315,518,455,674),[(336,521),(418,521),(418,559),(454,559),(454,621),(418,621),(418,672),(335,672),(335,621),(317,621),(317,560),(335,560)])
    guard=guard.resize((218,104),Image.Resampling.LANCZOS)
    pommel=im.crop((336,674,418,754)).convert('RGBA')
    pm=Image.new('L',pommel.size);ImageDraw.Draw(pm).rounded_rectangle((1,1,pommel.width-2,pommel.height-2),radius=4,fill=255);pommel.putalpha(pm)
    pommel=pommel.resize((82,68),Image.Resampling.LANCZOS)
    canvas=Image.new('RGBA',(288,1024))
    canvas.alpha_composite(blade,(69,10))
    canvas.alpha_composite(grip,(109,750))
    canvas.alpha_composite(guard,(35,685))
    canvas.alpha_composite(pommel,(103,940))
    rotated=canvas.rotate(-45,resample=Image.Resampling.BICUBIC,expand=True)
    rotated=rotated.crop(rotated.getchannel('A').getbbox())
    rotated.thumbnail((486,486),Image.Resampling.LANCZOS)
    result=Image.new('RGBA',(512,512));result.alpha_composite(rotated,((512-rotated.width)//2,(512-rotated.height)//2))
    return result


def main():
    OUTPUT.parent.mkdir(parents=True,exist_ok=True)
    prepare().save(OUTPUT,optimize=True)
    print('Prepared',OUTPUT,OUTPUT.stat().st_size,'bytes')

if __name__=='__main__':main()
