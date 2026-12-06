#!/usr/bin/env python3
"""Check magma photograph, vanilla animation slots and prior-pack preservation."""
import argparse
import io
import json
from pathlib import Path
import unittest
import zipfile
from PIL import Image,ImageChops
import prepare_magma as magma
from build_complete_snow_bundle import BASE
from build_complete_water_bundle import OUTPUT,RP,BP

ROOT=Path('minecraft')
FILE='textures/blocks/magma.png'
BASELINE=None

def data(path):
    s=path.read_text(encoding='utf-8-sig')
    return json.loads('\n'.join(x for x in s.splitlines() if not x.lstrip().startswith('//')))

class MagmaTest(unittest.TestCase):
    def test_vanilla_slot_and_photo_animation(self):
        source=ROOT/'catalog-source/bedrock-1.26.30.5'
        vatlas=data(source/'vanilla-terrain.json')['texture_data'];vblocks=data(source/'vanilla-blocks.json')
        flipbook=data(ROOT/'lava-reference/vanilla-flipbook-textures.json')
        entry=next(x for x in flipbook if x.get('atlas_tile')=='magma')
        self.assertEqual(entry,{'flipbook_texture':'textures/blocks/magma','atlas_tile':'magma','ticks_per_frame':10})
        with Image.open(ROOT/'magma-reference/vanilla-magma.png') as original:self.assertEqual(original.size,(16,48))
        base=magma.tile();frames=[magma.frame(base,i) for i in range(3)]
        self.assertEqual(base.tobytes(),frames[0].tobytes())
        self.assertEqual(magma.frame(base,3).tobytes(),frames[0].tobytes())
        self.assertIsNotNone(ImageChops.difference(frames[0],frames[1]).getbbox())
        self.assertIsNotNone(ImageChops.difference(frames[0],frames[2]).getbbox())
        with Image.open(magma.OUTPUT) as image:
            self.assertEqual((image.size,image.mode),((256,768),'RGB'))
            self.assertEqual(image.tobytes(),magma.create().tobytes())
            for i,frame in enumerate(frames):self.assertEqual(image.crop((0,i*256,256,(i+1)*256)).tobytes(),frame.tobytes())
        with zipfile.ZipFile(BASE) as pack:
            atlas=json.loads(pack.read('textures/terrain_texture.json'))['texture_data']
            blocks=json.loads(pack.read('blocks.json'))
            self.assertEqual(atlas['magma'],vatlas['magma'])
            self.assertEqual(blocks['magma'],vblocks['magma'])
            self.assertEqual(pack.read(FILE),magma.OUTPUT.read_bytes())
            self.assertNotIn('textures/flipbook_textures.json',pack.namelist())

    def test_complete_bundle(self):
        with zipfile.ZipFile(BASE) as main,zipfile.ZipFile(OUTPUT) as full:
            self.assertIsNone(main.testzip());self.assertIsNone(full.testzip())
            self.assertEqual(json.loads(main.read('manifest.json'))['header']['version'],[2,7,23])
            with zipfile.ZipFile(io.BytesIO(full.read(RP))) as rp:
                for name in {FILE,'textures/blocks/lava_still.png','textures/blocks/lava_flow.png','textures/blocks/barrel_top.png','textures/models/armor/gold_1.png','textures/entity/shield.png'}:
                    self.assertEqual(main.read(name),rp.read(name),name)
                self.assertIn('textures/blocks/water_still_grey.png',rp.namelist())
            with zipfile.ZipFile(io.BytesIO(full.read(BP))) as bp:self.assertIn(b'aegis:sand_footprint',bp.read('scripts/main.js'))

    def test_previous_main_preserved(self):
        if BASELINE is None:self.skipTest('pass --baseline /path/to/v2.7.20.mcpack')
        with zipfile.ZipFile(BASELINE) as old,zipfile.ZipFile(BASE) as new:
            self.assertEqual(set(new.namelist()),set(old.namelist())|{FILE})
            manifest=json.loads(old.read('manifest.json'));manifest['header']['version']=[2,7,23]
            for m in manifest['modules']:m['version']=[2,7,23]
            self.assertEqual(manifest,json.loads(new.read('manifest.json')))
            atlas=json.loads(old.read('textures/terrain_texture.json'))
            atlas['texture_data']['magma']=data(ROOT/'catalog-source/bedrock-1.26.30.5/vanilla-terrain.json')['texture_data']['magma']
            self.assertEqual(atlas,json.loads(new.read('textures/terrain_texture.json')))
            blocks=json.loads(old.read('blocks.json'));blocks['magma']=data(ROOT/'catalog-source/bedrock-1.26.30.5/vanilla-blocks.json')['magma']
            self.assertEqual(blocks,json.loads(new.read('blocks.json')))
            for name in set(old.namelist())-{'manifest.json','blocks.json','textures/terrain_texture.json'}:
                self.assertEqual(old.read(name),new.read(name),name)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--baseline',type=Path)
    args,rest=parser.parse_known_args();BASELINE=args.baseline
    unittest.main(argv=[__file__,*rest])
