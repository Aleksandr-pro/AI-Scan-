#!/usr/bin/env python3
"""Check gold armor source processing, vanilla alpha and bundle preservation."""
import argparse
import io
import json
from pathlib import Path
import unittest
import zipfile
import numpy as np
from PIL import Image,ImageChops
import prepare_gold_armor as gold
from build_complete_snow_bundle import BASE
from build_complete_water_bundle import OUTPUT,RP,BP

ROOT=Path('minecraft')
BASELINE=None
FILES={f'textures/models/armor/gold_{n}.png' for n in ('1','2')}|{f'textures/items/gold_{n}.png' for n in ('helmet','chestplate','leggings','boots')}

def data(path):
    s=path.read_text(encoding='utf-8-sig')
    return json.loads('\n'.join(x for x in s.splitlines() if not x.lstrip().startswith('//')))

class GoldArmorTest(unittest.TestCase):
    def test_vanilla_paths_and_source_views(self):
        atlas=data(ROOT/'catalog-source/bedrock-1.26.30.5/vanilla-item-texture.json')['texture_data']
        for item in ('helmet','chestplate','leggings','boots'):
            attach=data(gold.REF/f'vanilla-golden_{item}.json')['minecraft:attachable']['description']
            layer='gold_2' if item=='leggings' else 'gold_1'
            self.assertEqual(attach['identifier'],f'minecraft:golden_{item}')
            self.assertEqual(attach['textures']['default'],f'textures/models/armor/{layer}')
            self.assertEqual(attach['geometry']['default'],f'geometry.humanoid.armor.{item}')
            self.assertEqual(atlas[item]['textures'][3],f'textures/items/gold_{item}')
        self.assertEqual(gold.CROPS['helmet_side'][0],'sides')
        self.assertEqual(gold.CROPS['helmet_back'][0],'sides')
        self.assertEqual(gold.CROPS['chest_back'][0],'sides')
        self.assertEqual(gold.CROPS['legs_back'][0],'sides')
        for path,expected in gold.create().items():
            with Image.open(path) as im:self.assertEqual((im.mode,im.size,im.tobytes()),(expected.mode,expected.size,expected.tobytes()),str(path))
        for layer in ('gold_1','gold_2'):
            with Image.open(gold.REF/f'vanilla-{layer}.png') as raw,Image.open(gold.OUTPUT/f'models/armor/{layer}.png') as actual:
                self.assertEqual((actual.mode,actual.size),('RGBA',(1024,512)))
                expected=raw.getchannel('A').resize(actual.size,Image.Resampling.NEAREST)
                self.assertIsNone(ImageChops.difference(actual.getchannel('A'),expected).getbbox())
                pixels=np.asarray(actual); brightness=pixels[:,:,:3].max(axis=2)
                self.assertTrue(np.all(brightness[pixels[:,:,3]==255]>=45),'opaque model pixels must not contain black source background')
        for name in ('helmet','chestplate','leggings','boots'):
            with Image.open(gold.OUTPUT/f'items/gold_{name}.png') as icon:
                self.assertEqual((icon.mode,icon.size),('RGBA',(256,256)))
                a=np.asarray(icon.getchannel('A'))
                self.assertEqual((a.min(),a.max()),(0,255))
                self.assertTrue(np.all(a[0,:]==0) and np.all(a[-1,:]==0) and np.all(a[:,0]==0) and np.all(a[:,-1]==0))

    def test_full_bundle(self):
        with zipfile.ZipFile(BASE) as main,zipfile.ZipFile(OUTPUT) as outer:
            self.assertIsNone(main.testzip());self.assertIsNone(outer.testzip())
            self.assertEqual(json.loads(main.read('manifest.json'))['header']['version'],[2,7,23])
            with zipfile.ZipFile(io.BytesIO(outer.read(RP))) as rp:
                for name in FILES|{'textures/blocks/barrel_side.png','textures/blocks/barrel_top.png','textures/models/armor/iron_1.png','textures/entity/shield.png','textures/blocks/lava_still.png'}:
                    self.assertEqual(main.read(name),rp.read(name),name)
                self.assertIn('textures/blocks/water_still_grey.png',rp.namelist())
            with zipfile.ZipFile(io.BytesIO(outer.read(BP))) as bp:self.assertIn(b'aegis:sand_footprint',bp.read('scripts/main.js'))

    def test_previous_pack(self):
        if BASELINE is None:self.skipTest('pass --baseline /path/to/v2.7.19.mcpack')
        with zipfile.ZipFile(BASELINE) as old,zipfile.ZipFile(BASE) as new:
            self.assertEqual(set(new.namelist()),set(old.namelist())|FILES)
            manifest=json.loads(old.read('manifest.json'));manifest['header']['version']=[2,7,23]
            for m in manifest['modules']:m['version']=[2,7,23]
            self.assertEqual(manifest,json.loads(new.read('manifest.json')))
            for name in set(old.namelist())-{'manifest.json'}:self.assertEqual(old.read(name),new.read(name),name)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--baseline',type=Path)
    args,rest=parser.parse_known_args();BASELINE=args.baseline
    unittest.main(argv=[__file__,*rest])
