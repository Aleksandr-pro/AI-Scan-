#!/usr/bin/env python3
"""Validate five independent carpet slots and prior resource preservation."""
import argparse
import io
import json
from pathlib import Path
import unittest
import zipfile
from PIL import Image,ImageOps
import prepare_carpets as carpet
from build_complete_snow_bundle import BASE
from build_complete_water_bundle import OUTPUT,RP,BP

ROOT=Path('minecraft')
COLORS=carpet.COLORS
FILES={f'textures/blocks/photo_carpet_{c}.png' for c in COLORS}
BASELINE=None

def data(path):
    text=path.read_text(encoding='utf-8-sig')
    return json.loads('\n'.join(x for x in text.splitlines() if not x.lstrip().startswith('//')))

class CarpetTest(unittest.TestCase):
    def test_photos_and_specific_mappings(self):
        vanilla=data(ROOT/'catalog-source/bedrock-1.26.30.5/vanilla-blocks.json')
        with zipfile.ZipFile(BASE) as main:
            atlas=json.loads(main.read('textures/terrain_texture.json'))['texture_data']
            blocks=json.loads(main.read('blocks.json'))
            for color in COLORS:
                key=f'photo_carpet_{color}'; name=f'{color}_carpet'
                self.assertEqual(vanilla[name]['sound'],'cloth')
                self.assertEqual(blocks[name],{'sound':'cloth','textures':key})
                self.assertEqual(atlas[key],{'textures':f'textures/blocks/{key}'})
                self.assertNotEqual(atlas[key]['textures'],f'textures/blocks/wool_colored_{color}')
                with Image.open(carpet.OUT/f'{key}.png') as image:
                    self.assertEqual((image.mode,image.size),('RGB',(512,512)))
                    self.assertEqual(image.tobytes(),carpet.create(color).tobytes())
                    with Image.open(carpet.REF/f'{color}.jpg') as source:
                        reference=ImageOps.fit(source.convert('RGB'),(512,512),Image.Resampling.LANCZOS)
                        self.assertEqual(image.crop((4,4,508,508)).tobytes(),reference.crop((4,4,508,508)).tobytes())
                self.assertEqual(main.read(f'textures/blocks/{key}.png'),(carpet.OUT/f'{key}.png').read_bytes())
            self.assertNotIn('light_gray_carpet',blocks)
            self.assertNotIn('carpet',blocks,'legacy color-state carpet not overridden')
            for color in COLORS:self.assertNotIn(f'{color}_wool',blocks)

    def test_complete_bundle(self):
        with zipfile.ZipFile(BASE) as main,zipfile.ZipFile(OUTPUT) as full:
            self.assertIsNone(main.testzip());self.assertIsNone(full.testzip())
            self.assertEqual(json.loads(main.read('manifest.json'))['header']['version'],[2,7,23])
            with zipfile.ZipFile(io.BytesIO(full.read(RP))) as rp:
                for name in FILES|{'blocks.json','textures/terrain_texture.json','textures/blocks/wool_colored_white.png','textures/blocks/magma.png','textures/blocks/barrel_top.png','textures/models/armor/gold_1.png','textures/entity/shield.png'}:
                    self.assertEqual(main.read(name),rp.read(name),name)
                self.assertIn('textures/blocks/water_still_grey.png',rp.namelist())
            with zipfile.ZipFile(io.BytesIO(full.read(BP))) as bp:self.assertIn(b'aegis:sand_footprint',bp.read('scripts/main.js'))

    def test_previous_main_preserved(self):
        if BASELINE is None:self.skipTest('pass --baseline /path/to/v2.7.21.mcpack')
        with zipfile.ZipFile(BASELINE) as old,zipfile.ZipFile(BASE) as new:
            self.assertEqual(set(new.namelist()),set(old.namelist())|FILES)
            manifest=json.loads(old.read('manifest.json'));manifest['header']['version']=[2,7,23]
            for module in manifest['modules']:module['version']=[2,7,23]
            self.assertEqual(manifest,json.loads(new.read('manifest.json')))
            atlas=json.loads(old.read('textures/terrain_texture.json'));blocks=json.loads(old.read('blocks.json'))
            for color in COLORS:
                key=f'photo_carpet_{color}'
                atlas['texture_data'][key]={'textures':f'textures/blocks/{key}'}
                blocks[f'{color}_carpet']={'sound':'cloth','textures':key}
            self.assertEqual(atlas,json.loads(new.read('textures/terrain_texture.json')))
            self.assertEqual(blocks,json.loads(new.read('blocks.json')))
            for name in set(old.namelist())-{'manifest.json','blocks.json','textures/terrain_texture.json'}:
                self.assertEqual(old.read(name),new.read(name),name)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--baseline',type=Path)
    args,rest=parser.parse_known_args();BASELINE=args.baseline
    unittest.main(argv=[__file__,*rest])
