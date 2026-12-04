#!/usr/bin/env python3
"""Check lava mapping, image loop and complete-bundle preservation, not rendering."""
import argparse
import io
import json
from pathlib import Path
import unittest
import zipfile
from PIL import Image
import prepare_lava as lava
from build_complete_snow_bundle import BASE,png_semantic_content
from build_complete_water_bundle import OUTPUT,RP,BP

ROOT=Path('minecraft')
BASELINE=None
VERSION=[2,7,16]
FILES={'textures/blocks/lava_still.png','textures/blocks/lava_flow.png'}
KEYS=('still_lava','flowing_lava')


def read_json(path):
    s=path.read_text(encoding='utf-8-sig')
    return json.loads('\n'.join(x for x in s.splitlines() if not x.lstrip().startswith('//')))


class LavaTest(unittest.TestCase):
    def test_vanilla_mappings_and_sheets(self):
        atlas=read_json(ROOT/'catalog-source/bedrock-1.26.30.5/vanilla-terrain.json')['texture_data']
        self.assertEqual(atlas['still_lava'],{'textures':'textures/blocks/lava_still'})
        self.assertEqual(atlas['flowing_lava'],{'quad':1,'textures':'textures/blocks/lava_flow'})
        info=read_json(ROOT/'lava-reference/vanilla-flipbook-textures.json')
        still=next(a for a in info if a.get('atlas_tile')=='still_lava')
        flow=next(a for a in info if a.get('atlas_tile')=='flowing_lava')
        self.assertEqual((still['ticks_per_frame'],flow['ticks_per_frame'],flow['replicate']),(16,10,2))
        base=lava.tile();self.assertEqual(lava.frame(base,0).tobytes(),lava.frame(base,lava.FRAMES).tobytes())
        self.assertNotEqual(lava.frame(base,0).tobytes(),lava.frame(base,1).tobytes())
        expected=lava.create()
        for path,image in expected.items():
            with Image.open(path) as actual:
                self.assertEqual((actual.mode,actual.size),(image.mode,image.size))
                self.assertEqual(actual.tobytes(),image.tobytes())
        self.assertEqual(expected[lava.BLOCKS/'lava_still.png'].size,(128,512))
        self.assertEqual(expected[lava.BLOCKS/'lava_flow.png'].size,(256,1024))
        for i in range(lava.FRAMES):
            f=lava.frame(base,i)
            self.assertEqual(expected[lava.BLOCKS/'lava_still.png'].crop((0,i*128,128,(i+1)*128)).tobytes(),f.tobytes())
            for x in (0,128):
                for y in (0,128):self.assertEqual(expected[lava.BLOCKS/'lava_flow.png'].crop((x,i*256+y,x+128,i*256+y+128)).tobytes(),f.tobytes())

    def test_lava_in_full_bundle(self):
        with zipfile.ZipFile(BASE) as main,zipfile.ZipFile(OUTPUT) as full:
            self.assertIsNone(main.testzip());self.assertEqual(json.loads(main.read('manifest.json'))['header']['version'],VERSION)
            atlas=json.loads(main.read('textures/terrain_texture.json'))['texture_data']
            for key in KEYS:self.assertEqual(atlas[key],read_json(ROOT/'catalog-source/bedrock-1.26.30.5/vanilla-terrain.json')['texture_data'][key])
            self.assertNotIn('textures/flipbook_textures.json',main.namelist(),'do not override other flipbooks')
            with zipfile.ZipFile(io.BytesIO(full.read(RP))) as rp:
                for name in FILES|{'textures/terrain_texture.json','textures/blocks/ice.png','textures/items/iron_sword.png','textures/entity/pistonarm/pistonArmSticky.png'}:
                    self.assertEqual(main.read(name),rp.read(name),name)
                self.assertIn('textures/blocks/water_still_grey.png',rp.namelist());self.assertIn('particles/sand_footprint.json',rp.namelist())
            with zipfile.ZipFile(io.BytesIO(full.read(BP))) as bp:self.assertIn(b'aegis:sand_footprint',bp.read('scripts/main.js'))

    def test_previous_main_preserved(self):
        if BASELINE is None:self.skipTest('pass --baseline /path/to/v2.7.14.mcpack')
        with zipfile.ZipFile(BASELINE) as old,zipfile.ZipFile(BASE) as new:
            self.assertEqual(set(new.namelist()),set(old.namelist())|FILES)
            m=json.loads(old.read('manifest.json'));m['header']['version']=VERSION
            for mod in m['modules']:mod['version']=VERSION
            self.assertEqual(m,json.loads(new.read('manifest.json')))
            atlas=json.loads(old.read('textures/terrain_texture.json'));v=read_json(ROOT/'catalog-source/bedrock-1.26.30.5/vanilla-terrain.json')['texture_data']
            for key in KEYS:atlas['texture_data'][key]=v[key]
            self.assertEqual(atlas,json.loads(new.read('textures/terrain_texture.json')))
            for name in set(old.namelist())-{'manifest.json','textures/terrain_texture.json'}:
                a,b=old.read(name),new.read(name)
                if a!=b:
                    self.assertTrue(name.endswith('.png'),name)
                    self.assertEqual(png_semantic_content(a),png_semantic_content(b),name)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--baseline',type=Path);args,rest=p.parse_known_args();BASELINE=args.baseline
    unittest.main(argv=[__file__,*rest])
