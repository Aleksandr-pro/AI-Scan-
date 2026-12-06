#!/usr/bin/env python3
"""Verify piston art and exact vanilla growth mappings; does not run Bedrock."""
import argparse
import io
import json
from pathlib import Path
import unittest
import zipfile
from PIL import Image
import prepare_pistons
from build_complete_snow_bundle import BASE, png_semantic_content
from build_complete_water_bundle import OUTPUT,RP,BP

BASELINE=None
VERSION=[2,7,22]
ROOT=Path('minecraft')
PISTONS={'textures/blocks/'+x+'.png' for x in ('piston_side','piston_bottom','piston_inner','piston_top_normal','piston_top_sticky')}|{'textures/entity/pistonarm/pistonArm.png','textures/entity/pistonarm/pistonArmSticky.png'}
KEYS=('wheat','carrots','potatoes','beetroot','piston_top','piston_top_normal','piston_top_sticky','piston_side','piston_bottom')


def vanilla(name):
    raw=(ROOT/'catalog-source/bedrock-1.26.30.5'/name).read_text(encoding='utf-8-sig')
    return json.loads('\n'.join(x for x in raw.splitlines() if not x.lstrip().startswith('//')))


class PistonAndCropTests(unittest.TestCase):
    def test_piston_reference_art_and_arm(self):
        for p,expected in prepare_pistons.create().items():
            with Image.open(p) as actual:
                self.assertEqual((actual.mode,actual.size),(expected.mode,expected.size))
                self.assertEqual(actual.tobytes(),expected.tobytes())
                if 'pistonarm' in str(p):
                    self.assertEqual(actual.size,(512,128))
                    with Image.open(ROOT/'piston-reference'/f'vanilla-{p.name}') as vanilla_img:
                        orig=vanilla_img.convert('RGBA').resize((512,128),Image.Resampling.NEAREST)
                        self.assertEqual(actual.crop((256,0,512,128)).tobytes(),orig.crop((256,0,512,128)).tobytes(),'rod unchanged')
                else:self.assertEqual(actual.size,(256,256))
        images=prepare_pistons.create()
        self.assertNotEqual(images[prepare_pistons.BLOCK/'piston_top_normal.png'].tobytes(),images[prepare_pistons.BLOCK/'piston_top_sticky.png'].tobytes())

    def test_complete_bundle_and_growth_mappings(self):
        original=vanilla('vanilla-terrain.json')['texture_data']
        blocks=vanilla('vanilla-blocks.json')
        with zipfile.ZipFile(BASE) as main,zipfile.ZipFile(OUTPUT) as full:
            self.assertIsNone(main.testzip());terrain=json.loads(main.read('textures/terrain_texture.json'))['texture_data']
            self.assertEqual(json.loads(main.read('manifest.json'))['header']['version'],VERSION)
            for key in KEYS:self.assertEqual(terrain[key],original[key],key)
            for block in ('wheat','carrots','potatoes','beetroot'):
                self.assertEqual(blocks[block]['textures'],block)
                for path in terrain[block]['textures']:
                    with Image.open(io.BytesIO(main.read(path+'.png'))) as im:
                        self.assertEqual(im.mode,'RGBA');self.assertGreater(im.getchannel('A').getextrema()[1],0)
            self.assertEqual(blocks['piston']['textures']['up'],'piston_top')
            self.assertEqual(blocks['sticky_piston']['carried_textures']['up'],'piston_top_sticky')
            with zipfile.ZipFile(io.BytesIO(full.read(RP))) as rp:
                for name in PISTONS|{'textures/terrain_texture.json','textures/items/wood_sword.png','textures/items/iron_sword.png','textures/blocks/ice.png'}:
                    self.assertEqual(rp.read(name),main.read(name),name)
                self.assertIn('textures/blocks/water_still_grey.png',rp.namelist())
                self.assertIn('particles/sand_footprint.json',rp.namelist())
            with zipfile.ZipFile(io.BytesIO(full.read(BP))) as bp:
                self.assertIn(b'aegis:sand_footprint',bp.read('scripts/main.js'))

    def test_old_main_content(self):
        if BASELINE is None:self.skipTest('pass --baseline /path/to/v2.7.13.mcpack')
        with zipfile.ZipFile(BASELINE) as old,zipfile.ZipFile(BASE) as new:
            self.assertEqual(set(new.namelist()),set(old.namelist())|PISTONS)
            m=json.loads(old.read('manifest.json'));m['header']['version']=VERSION
            for mod in m['modules']:mod['version']=VERSION
            self.assertEqual(m,json.loads(new.read('manifest.json')))
            a=json.loads(old.read('textures/terrain_texture.json'));v=vanilla('vanilla-terrain.json')['texture_data']
            for k in KEYS:a['texture_data'][k]=v[k]
            self.assertEqual(a,json.loads(new.read('textures/terrain_texture.json')))
            for name in set(old.namelist())-{'manifest.json','textures/terrain_texture.json'}:
                x,y=old.read(name),new.read(name)
                if x!=y:
                    self.assertTrue(name.endswith('.png'),name)
                    self.assertEqual(png_semantic_content(x),png_semantic_content(y),name)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--baseline',type=Path)
    args,rest=parser.parse_known_args();BASELINE=args.baseline
    unittest.main(argv=[__file__,*rest])
