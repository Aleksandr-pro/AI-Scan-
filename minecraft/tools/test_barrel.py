#!/usr/bin/env python3
"""Validate barrel reference processing, directional slots and bundle preservation."""
import argparse
import io
import json
from pathlib import Path
import unittest
import zipfile
from PIL import Image,ImageChops,ImageStat
import prepare_barrel as barrel
from build_complete_snow_bundle import BASE
from build_complete_water_bundle import OUTPUT, RP, BP

ROOT=Path('minecraft')
BASELINE=None
KEYS=('barrel_side','barrel_bottom','barrel_top')
FILES={f'textures/blocks/{key}.png' for key in ('barrel_side','barrel_bottom','barrel_top','barrel_top_open')}

def data(path):
    text=path.read_text(encoding='utf-8-sig')
    return json.loads('\n'.join(x for x in text.splitlines() if not x.lstrip().startswith('//')))

class BarrelTest(unittest.TestCase):
    def test_photo_and_vanilla_mapping(self):
        images=barrel.create()
        for path,expected in images.items():
            with Image.open(path) as image:
                self.assertEqual((image.mode,image.size),('RGB',(512,512)))
                self.assertEqual(image.tobytes(),expected.tobytes())
        self.assertEqual(images[barrel.OUT/'barrel_side.png'].tobytes(),barrel.load('side').resize((512,512),Image.Resampling.LANCZOS).tobytes())
        self.assertEqual(images[barrel.OUT/'barrel_top.png'].tobytes(),barrel.load('lid').resize((512,512),Image.Resampling.LANCZOS).tobytes())
        closed=images[barrel.OUT/'barrel_top.png'];bottom=images[barrel.OUT/'barrel_bottom.png'];opened=images[barrel.OUT/'barrel_top_open.png']
        self.assertIsNotNone(ImageChops.difference(closed,bottom).getbbox())
        self.assertLess(ImageStat.Stat(opened.crop((150,150,370,370)).convert('L')).mean[0],ImageStat.Stat(bottom.crop((150,150,370,370)).convert('L')).mean[0]*0.5)
        source=ROOT/'catalog-source/bedrock-1.26.30.5'
        vblocks=data(source/'vanilla-blocks.json');vatlas=data(source/'vanilla-terrain.json')['texture_data']
        with zipfile.ZipFile(BASE) as pack:
            atlas=json.loads(pack.read('textures/terrain_texture.json'))['texture_data'];blocks=json.loads(pack.read('blocks.json'))
            self.assertEqual(blocks['barrel'],vblocks['barrel'])
            self.assertEqual(blocks['barrel']['textures'],{'north':'barrel_top','south':'barrel_bottom','east':'barrel_side','west':'barrel_side','up':'barrel_side','down':'barrel_side'})
            for key in KEYS:self.assertEqual(atlas[key],vatlas[key])
            self.assertEqual(atlas['barrel_top']['textures'],['textures/blocks/barrel_top','textures/blocks/barrel_top_open'])
            for name in FILES:self.assertEqual(pack.read(name),(ROOT/'realistic-dirt'/name).read_bytes())

    def test_complete_bundle(self):
        with zipfile.ZipFile(BASE) as main,zipfile.ZipFile(OUTPUT) as bundle:
            self.assertIsNone(main.testzip());self.assertIsNone(bundle.testzip())
            with zipfile.ZipFile(io.BytesIO(bundle.read(RP))) as rp:
                for name in FILES|{'blocks.json','textures/terrain_texture.json','textures/entity/shield.png','textures/models/armor/iron_1.png','textures/blocks/trapdoor.png','textures/blocks/lava_still.png'}:
                    self.assertEqual(main.read(name),rp.read(name),name)
                self.assertIn('textures/blocks/water_still_grey.png',rp.namelist())
            with zipfile.ZipFile(io.BytesIO(bundle.read(BP))) as bp:self.assertIn(b'aegis:sand_footprint',bp.read('scripts/main.js'))

    def test_previous_resources_unchanged(self):
        if BASELINE is None:self.skipTest('pass --baseline /path/to/v2.7.18.mcpack')
        with zipfile.ZipFile(BASELINE) as old,zipfile.ZipFile(BASE) as new:
            self.assertEqual(set(new.namelist()),set(old.namelist())|FILES)
            manifest=json.loads(old.read('manifest.json'));manifest['header']['version']=[2,7,22]
            for module in manifest['modules']:module['version']=[2,7,22]
            self.assertEqual(manifest,json.loads(new.read('manifest.json')))
            blocks=json.loads(old.read('blocks.json'));blocks['barrel']=data(ROOT/'catalog-source/bedrock-1.26.30.5/vanilla-blocks.json')['barrel']
            self.assertEqual(blocks,json.loads(new.read('blocks.json')))
            atlas=json.loads(old.read('textures/terrain_texture.json'));vanilla=data(ROOT/'catalog-source/bedrock-1.26.30.5/vanilla-terrain.json')['texture_data']
            for key in KEYS:atlas['texture_data'][key]=vanilla[key]
            self.assertEqual(atlas,json.loads(new.read('textures/terrain_texture.json')))
            for name in set(old.namelist())-{'manifest.json','blocks.json','textures/terrain_texture.json'}:
                self.assertEqual(old.read(name),new.read(name),name)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--baseline',type=Path)
    args,rest=parser.parse_known_args();BASELINE=args.baseline
    unittest.main(argv=[__file__,*rest])
