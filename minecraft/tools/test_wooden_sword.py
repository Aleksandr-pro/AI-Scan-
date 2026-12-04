#!/usr/bin/env python3
"""Verify wood sword mapping, art and archive preservation, not game rendering."""
import argparse
import io
import json
from pathlib import Path
import unittest
import zipfile
from PIL import Image
import prepare_wooden_sword as art
from build_complete_snow_bundle import BASE, OUTPUT as SNOW, png_semantic_content
from build_complete_water_bundle import OUTPUT as FULL, RP

BASELINE=None
ITEM='textures/items/wood_sword.png'
VERSION=[2,7,16]

class WoodenSwordTest(unittest.TestCase):
    def test_mojang_item_mapping_and_art(self):
        raw=Path('minecraft/catalog-source/bedrock-1.26.30.5/vanilla-item-texture.json').read_text(encoding='utf-8-sig')
        atlas=json.loads('\n'.join(line for line in raw.splitlines() if not line.lstrip().startswith('//')))['texture_data']
        self.assertEqual(atlas['sword']['textures'][0],'textures/items/wood_sword')
        self.assertEqual(atlas['sword']['textures'][1],'textures/items/stone_sword')
        prepared=art.prepare()
        with Image.open(art.OUT) as im:
            self.assertEqual((im.size,im.mode),((512,512),'RGBA'))
            self.assertEqual(prepared.tobytes(),im.tobytes())
            a=im.getchannel('A');self.assertEqual(a.getextrema(),(0,255))
            for xy in [(0,0),(511,0),(0,511),(511,511)]:self.assertEqual(a.getpixel(xy),0)
            self.assertGreater(sum(a.histogram()[200:]),20000)
        with Image.open('minecraft/wooden-sword-reference/vanilla-wood_sword.png') as im:self.assertEqual(im.size,(16,16))

    def test_in_main_and_bundles(self):
        with zipfile.ZipFile(BASE) as main,zipfile.ZipFile(SNOW) as snow,zipfile.ZipFile(FULL) as full:
            self.assertIsNone(main.testzip());self.assertEqual(main.read(ITEM),art.OUT.read_bytes())
            self.assertEqual(json.loads(main.read('manifest.json'))['header']['version'],VERSION)
            for outer in (snow,full):
                with zipfile.ZipFile(io.BytesIO(outer.read(RP))) as rp:
                    self.assertEqual(rp.read(ITEM),main.read(ITEM))
                    for name in ('textures/blocks/ice.png','textures/models/armor/elytra.png','textures/entity/shield.png'):
                        self.assertEqual(rp.read(name),main.read(name))
                    if outer is full:
                        self.assertIn('textures/blocks/water_still_grey.png',rp.namelist())
                        self.assertIn('particles/sand_footprint.json',rp.namelist())

    def test_previous_main_unchanged(self):
        if BASELINE is None:self.skipTest('pass --baseline /path/to/v2.7.11.mcpack')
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
