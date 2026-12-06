#!/usr/bin/env python3
"""Validate the soil photos, vanilla assignments and complete bundle, not in-game rendering."""
import argparse
import io
import json
from pathlib import Path
import unittest
import zipfile
from PIL import Image
import prepare_soil
from build_complete_snow_bundle import BASE, png_semantic_content
from build_complete_water_bundle import OUTPUT, RP, BP

ROOT=Path('minecraft')
BASELINE=None
KEYS=('coarse_dirt','dirt_with_roots')
FILES={f'textures/blocks/{key}.png' for key in KEYS}

def vanilla():
    text=(ROOT/'catalog-source/bedrock-1.26.30.5/vanilla-terrain.json').read_text(encoding='utf-8-sig')
    return json.loads('\n'.join(x for x in text.splitlines() if not x.lstrip().startswith('//')))['texture_data']

class SoilTest(unittest.TestCase):
    def test_photos_and_mapping(self):
        for source,dest in prepare_soil.PAIRS.items():
            expected=prepare_soil.create(source)
            with Image.open(dest) as actual:
                self.assertEqual(actual.size,(256,256))
                self.assertEqual(actual.convert('RGB').tobytes(),expected.convert('RGB').tobytes())
                self.assertEqual(actual.getpixel((0,0)),actual.getpixel((255,0)))
        with zipfile.ZipFile(BASE) as main:
            self.assertIsNone(main.testzip())
            atlas=json.loads(main.read('textures/terrain_texture.json'))['texture_data']
            blocks=json.loads((ROOT/'catalog-source/bedrock-1.26.30.5/vanilla-blocks.json').read_text(encoding='utf-8-sig'))
            for key in KEYS:
                self.assertEqual(blocks[key]['textures'],key)
                self.assertEqual(atlas[key],vanilla()[key])
                self.assertEqual(main.read(f'textures/blocks/{key}.png'),(ROOT/'realistic-dirt/textures/blocks'/f'{key}.png').read_bytes())

    def test_full_bundle(self):
        with zipfile.ZipFile(BASE) as main, zipfile.ZipFile(OUTPUT) as outer:
            with zipfile.ZipFile(io.BytesIO(outer.read(RP))) as rp:
                for name in FILES|{'textures/terrain_texture.json','textures/blocks/lava_still.png','textures/blocks/lava_flow.png','textures/items/iron_sword.png','textures/entity/pistonarm/pistonArmSticky.png'}:
                    self.assertEqual(main.read(name),rp.read(name),name)
                self.assertIn('textures/blocks/water_still_grey.png',rp.namelist())
                self.assertIn('particles/sand_footprint.json',rp.namelist())
            with zipfile.ZipFile(io.BytesIO(outer.read(BP))) as bp:self.assertIn(b'aegis:sand_footprint',bp.read('scripts/main.js'))

    def test_previous_pack_preserved(self):
        if BASELINE is None:self.skipTest('pass --baseline /path/to/v2.7.15.mcpack')
        with zipfile.ZipFile(BASELINE) as old, zipfile.ZipFile(BASE) as new:
            self.assertEqual(set(new.namelist()),set(old.namelist())|FILES)
            manifest=json.loads(old.read('manifest.json'));manifest['header']['version']=[2,7,19]
            for module in manifest['modules']:module['version']=[2,7,19]
            self.assertEqual(manifest,json.loads(new.read('manifest.json')))
            atlas=json.loads(old.read('textures/terrain_texture.json'))
            for key in KEYS:atlas['texture_data'][key]=vanilla()[key]
            self.assertEqual(atlas,json.loads(new.read('textures/terrain_texture.json')))
            for name in set(old.namelist())-{'manifest.json','textures/terrain_texture.json'}:
                a,b=old.read(name),new.read(name)
                if a!=b:
                    self.assertTrue(name.endswith('.png'),name)
                    self.assertEqual(png_semantic_content(a),png_semantic_content(b),name)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--baseline',type=Path)
    args,rest=parser.parse_known_args();BASELINE=args.baseline
    unittest.main(argv=[__file__,*rest])
