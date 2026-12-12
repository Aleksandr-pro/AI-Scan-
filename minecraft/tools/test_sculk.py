#!/usr/bin/env python3
"""Validate the sculk flipbook, atlas bindings and full bundle; not an in-game test."""
import io
import json
from pathlib import Path
import unittest
from zipfile import ZipFile
from PIL import Image, ImageChops
import prepare_sculk as sculk
from build_complete_snow_bundle import BASE
from build_complete_water_bundle import OUTPUT, RP, BP

ROOT = Path('minecraft')
NAME = 'textures/blocks/sculk.png'


def data(path):
    return json.loads('\n'.join(line for line in path.read_text(encoding='utf-8-sig').splitlines()
                                if not line.lstrip().startswith('//')))


class SculkTest(unittest.TestCase):
    def test_texture_and_vanilla_flipbook(self):
        with Image.open(ROOT/'sculk-reference/vanilla-sculk.png') as vanilla:
            self.assertEqual(vanilla.size, (16,64))
        entries = data(ROOT/'lava-reference/vanilla-flipbook-textures.json')
        self.assertEqual(next(x for x in entries if x.get('atlas_tile') == 'sculk'),
                         {'flipbook_texture':'textures/blocks/sculk','atlas_tile':'sculk','ticks_per_frame':20})
        with Image.open(sculk.OUTPUT) as actual:
            self.assertEqual((actual.mode, actual.size), ('RGB', (512,2048)))
            self.assertEqual(actual.tobytes(), sculk.create().tobytes())
            first = actual.crop((0,0,512,512))
            for i in range(1,4):
                self.assertIsNone(ImageChops.difference(first, actual.crop((0,i*512,512,(i+1)*512))).getbbox())
            self.assertEqual(first.crop((0,0,1,512)).tobytes(), first.crop((511,0,512,512)).tobytes())
            self.assertEqual(first.crop((0,0,512,1)).tobytes(), first.crop((0,511,512,512)).tobytes())

    def test_atlas_and_full_bundle(self):
        reference = ROOT/'catalog-source/bedrock-1.26.30.5'
        vanilla_atlas = data(reference/'vanilla-terrain.json')['texture_data']['sculk']
        vanilla_block = data(reference/'vanilla-blocks.json')['sculk']
        with ZipFile(BASE) as main, ZipFile(OUTPUT) as full:
            self.assertIsNone(main.testzip()); self.assertIsNone(full.testzip())
            self.assertEqual(json.loads(main.read('textures/terrain_texture.json'))['texture_data']['sculk'], vanilla_atlas)
            self.assertEqual(json.loads(main.read('blocks.json'))['sculk'], vanilla_block)
            self.assertEqual(main.read(NAME), sculk.OUTPUT.read_bytes())
            self.assertNotIn('textures/flipbook_textures.json', main.namelist())
            self.assertEqual(json.loads(main.read('manifest.json'))['header']['version'], [2,7,24])
            with ZipFile(io.BytesIO(full.read(RP))) as rp:
                self.assertEqual(rp.read(NAME), main.read(NAME))
                self.assertEqual(json.loads(rp.read('manifest.json'))['header']['version'], [1,0,19])
                for name in ('textures/blocks/iron_trapdoor.png','textures/blocks/magma.png',
                             'textures/blocks/water_still_grey.png','textures/entity/shield.png'):
                    self.assertIn(name, rp.namelist())
                for name in ('textures/blocks/sculk_vein.png', 'textures/blocks/sculk_sensor_top.png'):
                    self.assertNotIn(name, rp.namelist())
            with ZipFile(io.BytesIO(full.read(BP))) as bp:
                self.assertEqual(json.loads(bp.read('manifest.json'))['header']['version'], [1,0,19])
                self.assertIn(b'aegis:sand_footprint', bp.read('scripts/main.js'))

if __name__ == '__main__':
    unittest.main()
