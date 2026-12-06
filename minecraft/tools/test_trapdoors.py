#!/usr/bin/env python3
"""Check source images, transparency, vanilla mappings and prior-pack preservation."""
import argparse
import io
import json
from pathlib import Path
import unittest
import zipfile
from PIL import Image
import prepare_trapdoors as td
from build_complete_snow_bundle import BASE
from build_complete_water_bundle import OUTPUT, RP, BP

ROOT=Path('minecraft')
BASELINE=None
KEYS=set(td.MAPPING.values())
FILES={f'textures/blocks/{name}.png' for name in KEYS}

def read_vanilla(path):
    text=path.read_text(encoding='utf-8-sig')
    return json.loads('\n'.join(line for line in text.splitlines() if not line.lstrip().startswith('//')))

class TrapdoorsTest(unittest.TestCase):
    def test_sources_alpha_and_vanilla_mappings(self):
        vanilla=read_vanilla(ROOT/'catalog-source/bedrock-1.26.30.5/vanilla-terrain.json')['texture_data']
        blocks=read_vanilla(ROOT/'catalog-source/bedrock-1.26.30.5/vanilla-blocks.json')
        with zipfile.ZipFile(BASE) as pack:
            atlas=json.loads(pack.read('textures/terrain_texture.json'))['texture_data']
            for ref,key in td.MAPPING.items():
                self.assertEqual(blocks[key]['textures'],key)
                self.assertEqual(atlas[key],vanilla[key])
                with Image.open(td.BLOCKS/f'{key}.png') as image:
                    self.assertEqual((image.mode,image.size),('RGBA',(512,512)))
                    self.assertEqual(image.tobytes(),td.create(ref).tobytes())
                    alpha=image.getchannel('A')
                    if ref in {'oak','jungle','acacia','mangrove'}:
                        self.assertLess(alpha.getextrema()[0],10,ref)
                    else:self.assertEqual(alpha.getextrema(),(255,255),ref)
                    self.assertGreater(alpha.getpixel((20,20)),240,ref)
                self.assertEqual(pack.read(f'textures/blocks/{key}.png'),(td.BLOCKS/f'{key}.png').read_bytes())
        for ref,seeds in td.SEEDS.items():
            alpha=td.create(ref).getchannel('A')
            for x,y in seeds:self.assertEqual(alpha.getpixel((x//2,y//2)),0,(ref,x,y))
        self.assertEqual(td.create('mangrove').getchannel('A').getpixel((256,256)),0)

    def test_bundle_preservation(self):
        with zipfile.ZipFile(BASE) as main,zipfile.ZipFile(OUTPUT) as outer:
            self.assertIsNone(outer.testzip())
            with zipfile.ZipFile(io.BytesIO(outer.read(RP))) as rp:
                for name in FILES|{'textures/terrain_texture.json','textures/blocks/coarse_dirt.png','textures/blocks/dirt_with_roots.png','textures/blocks/lava_flow.png','textures/entity/pistonarm/pistonArm.png'}:
                    self.assertEqual(main.read(name),rp.read(name),name)
                for name in ('textures/blocks/water_still_grey.png','particles/sand_footprint.json'):self.assertIn(name,rp.namelist())
            with zipfile.ZipFile(io.BytesIO(outer.read(BP))) as bp:self.assertIn(b'aegis:sand_footprint',bp.read('scripts/main.js'))

    def test_prior_resources(self):
        if BASELINE is None:self.skipTest('pass --baseline /path/to/v2.7.16.mcpack')
        with zipfile.ZipFile(BASELINE) as old,zipfile.ZipFile(BASE) as new:
            self.assertEqual(set(new.namelist()),set(old.namelist())|FILES)
            m=json.loads(old.read('manifest.json'));m['header']['version']=[2,7,20]
            for mod in m['modules']:mod['version']=[2,7,20]
            self.assertEqual(m,json.loads(new.read('manifest.json')))
            atlas=json.loads(old.read('textures/terrain_texture.json'))
            vanilla=read_vanilla(ROOT/'catalog-source/bedrock-1.26.30.5/vanilla-terrain.json')['texture_data']
            for key in KEYS:atlas['texture_data'][key]=vanilla[key]
            self.assertEqual(atlas,json.loads(new.read('textures/terrain_texture.json')))
            for name in set(old.namelist())-{'manifest.json','textures/terrain_texture.json'}:
                self.assertEqual(old.read(name),new.read(name),name)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--baseline',type=Path)
    args,rest=parser.parse_known_args();BASELINE=args.baseline
    unittest.main(argv=[__file__,*rest])
