#!/usr/bin/env python3
"""Validate the iron sword and preservation of the existing Bedrock packs."""
import argparse
import io
import json
from pathlib import Path
import unittest
import zipfile
from PIL import Image
import prepare_iron_sword as art
from build_complete_snow_bundle import BASE, OUTPUT as SNOW, png_semantic_content
from build_complete_water_bundle import OUTPUT as FULL, RP, BP

BASELINE=None
ITEM='textures/items/iron_sword.png'
VERSION=[2,7,14]

class IronSwordTest(unittest.TestCase):
    def test_reference_and_item_mapping(self):
        raw=Path('minecraft/catalog-source/bedrock-1.26.30.5/vanilla-item-texture.json').read_text(encoding='utf-8-sig')
        data=json.loads('\n'.join(x for x in raw.splitlines() if not x.lstrip().startswith('//')))['texture_data']
        self.assertEqual(data['sword']['textures'][2],ITEM.removesuffix('.png'))
        self.assertEqual(data['sword']['textures'][0],'textures/items/wood_sword')
        with Image.open(art.OUTPUT) as im:
            self.assertEqual((im.mode,im.size),('RGBA',(512,512)))
            self.assertEqual(im.tobytes(),art.prepare().tobytes())
            a=im.getchannel('A');self.assertEqual(a.getextrema(),(0,255))
            for point in ((0,0),(511,0),(0,511),(511,511)):self.assertEqual(a.getpixel(point),0)
            self.assertGreater(sum(a.histogram()[200:]),12000)
        with Image.open('minecraft/iron-sword-reference/vanilla-iron_sword.png') as im:self.assertEqual(im.size,(16,16))
        with Image.open('minecraft/iron-sword-reference/appearance.jpg') as im:self.assertEqual(im.size,(793,768))

    def test_installed_and_full_bundle_preserves_features(self):
        with zipfile.ZipFile(BASE) as main,zipfile.ZipFile(SNOW) as snow,zipfile.ZipFile(FULL) as full:
            self.assertIsNone(main.testzip());self.assertEqual(main.read(ITEM),art.OUTPUT.read_bytes())
            self.assertEqual(json.loads(main.read('manifest.json'))['header']['version'],VERSION)
            for outer in (snow,full):
                with zipfile.ZipFile(io.BytesIO(outer.read(RP))) as rp:
                    for name in (ITEM,'textures/items/wood_sword.png','textures/blocks/ice.png','textures/models/armor/elytra.png','textures/entity/shield.png'):
                        self.assertEqual(rp.read(name),main.read(name))
                    if outer is full:
                        self.assertIn('textures/blocks/water_still_grey.png',rp.namelist())
                        self.assertIn('particles/sand_footprint.json',rp.namelist())
                        self.assertIn('particles/footprint.json',rp.namelist())
            with zipfile.ZipFile(io.BytesIO(full.read(BP))) as bp:
                self.assertIn(b"aegis:sand_footprint",bp.read('scripts/main.js'))
                self.assertIn(b"aegis:snow_footprint",bp.read('scripts/main.js'))

    def test_previous_main_preserved(self):
        if BASELINE is None:self.skipTest('pass --baseline /path/to/v2.7.12.mcpack')
        with zipfile.ZipFile(BASELINE) as old,zipfile.ZipFile(BASE) as new:
            self.assertEqual(set(new.namelist()),set(old.namelist())|{ITEM})
            manifest=json.loads(old.read('manifest.json'));manifest['header']['version']=VERSION
            for m in manifest['modules']:m['version']=VERSION
            self.assertEqual(manifest,json.loads(new.read('manifest.json')))
            for name in set(old.namelist())-{'manifest.json'}:
                a,b=old.read(name),new.read(name)
                if a!=b:
                    self.assertTrue(name.endswith('.png'),name)
                    self.assertEqual(png_semantic_content(a),png_semantic_content(b),name)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--baseline',type=Path)
    args,rest=parser.parse_known_args();BASELINE=args.baseline
    unittest.main(argv=[__file__,*rest])
