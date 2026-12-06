#!/usr/bin/env python3
"""Check iron door/trapdoor photos and vanilla slots, not Bedrock rendering."""
import argparse
import io
import json
from pathlib import Path
import unittest
import zipfile
from PIL import Image
import prepare_iron_door as door
from build_complete_snow_bundle import BASE
from build_complete_water_bundle import OUTPUT,RP,BP

ROOT=Path('minecraft')
BASELINE=None
FILES={'textures/blocks/door_iron_upper.png','textures/blocks/door_iron_lower.png','textures/blocks/iron_trapdoor.png','textures/items/door_iron.png'}

def data(path):
    s=path.read_text(encoding='utf-8-sig')
    return json.loads('\n'.join(x for x in s.splitlines() if not x.lstrip().startswith('//')))

class IronDoorTest(unittest.TestCase):
    def test_vanilla_references_and_transparency(self):
        root=ROOT/'catalog-source/bedrock-1.26.30.5'
        atlas=data(root/'vanilla-terrain.json')['texture_data']
        blocks=data(root/'vanilla-blocks.json')
        items=data(root/'vanilla-item-texture.json')['texture_data']
        self.assertEqual(atlas['door_upper']['textures'][6],'textures/blocks/door_iron_upper')
        self.assertEqual(atlas['door_lower']['textures'][6],'textures/blocks/door_iron_lower')
        self.assertEqual(atlas['iron_trapdoor'],{'textures':'textures/blocks/iron_trapdoor'})
        self.assertEqual(items['iron_door'],{'textures':'textures/items/door_iron'})
        expected=door.create()
        for path,im in expected.items():
            with Image.open(path) as actual:
                self.assertEqual((actual.mode,actual.size),('RGBA',(256,256) if path.parent==door.ITEMS else (512,512)))
                self.assertEqual(actual.tobytes(),im.tobytes())
        upper=expected[door.BLOCKS/'door_iron_upper.png'].getchannel('A')
        lower=expected[door.BLOCKS/'door_iron_lower.png'].getchannel('A')
        trap=expected[door.BLOCKS/'iron_trapdoor.png'].getchannel('A')
        for x,y in [(203,98),(464,98),(203,312),(464,312)]:
            self.assertEqual(upper.getpixel((int((x+50-90)*512/668),int((y+50)*1024/1264))),0)
        for x,y in [(201,202),(605,202),(201,592),(605,592)]:
            self.assertEqual(trap.getpixel((int((x+80-9)*512/1006),int((y+80-9)*512/1006))),0)
        self.assertEqual(lower.getextrema(),(255,255))
        self.assertEqual(trap.getpixel((256,256)),255)
        self.assertEqual(expected[door.ITEMS/'door_iron.png'].getpixel((0,0))[3],0)
        with zipfile.ZipFile(BASE) as pack:
            curblocks=json.loads(pack.read('blocks.json'));curatlas=json.loads(pack.read('textures/terrain_texture.json'))['texture_data']
            self.assertEqual(curblocks['iron_door'],blocks['iron_door'])
            self.assertEqual(curblocks['iron_trapdoor'],blocks['iron_trapdoor'])
            self.assertEqual(curatlas['iron_trapdoor'],atlas['iron_trapdoor'])
            # Door arrays are deliberately not overridden: preserve all wood door variants.
            self.assertNotIn('door_upper',curatlas);self.assertNotIn('door_lower',curatlas)
            for name in FILES:self.assertEqual(pack.read(name),(ROOT/'realistic-dirt'/name).read_bytes())

    def test_complete_bundle(self):
        with zipfile.ZipFile(BASE) as main,zipfile.ZipFile(OUTPUT) as full:
            self.assertIsNone(main.testzip());self.assertIsNone(full.testzip())
            self.assertEqual(json.loads(main.read('manifest.json'))['header']['version'],[2,7,23])
            with zipfile.ZipFile(io.BytesIO(full.read(RP))) as rp:
                for name in FILES|{'blocks.json','textures/terrain_texture.json','textures/blocks/photo_carpet_white.png','textures/blocks/magma.png','textures/models/armor/gold_1.png','textures/entity/shield.png'}:
                    self.assertEqual(main.read(name),rp.read(name),name)
                self.assertIn('textures/blocks/water_still_grey.png',rp.namelist())
            with zipfile.ZipFile(io.BytesIO(full.read(BP))) as bp:self.assertIn(b'aegis:sand_footprint',bp.read('scripts/main.js'))

    def test_previous_pack_preserved(self):
        if BASELINE is None:self.skipTest('pass --baseline /path/to/v2.7.22.mcpack')
        with zipfile.ZipFile(BASELINE) as old,zipfile.ZipFile(BASE) as new:
            self.assertEqual(set(new.namelist()),set(old.namelist())|FILES)
            m=json.loads(old.read('manifest.json'));m['header']['version']=[2,7,23]
            for module in m['modules']:module['version']=[2,7,23]
            self.assertEqual(m,json.loads(new.read('manifest.json')))
            vanilla=data(ROOT/'catalog-source/bedrock-1.26.30.5/vanilla-blocks.json')
            blocks=json.loads(old.read('blocks.json'))
            for key in ('iron_door','iron_trapdoor'):blocks[key]=vanilla[key]
            self.assertEqual(blocks,json.loads(new.read('blocks.json')))
            atlas=json.loads(old.read('textures/terrain_texture.json'))
            atlas['texture_data']['iron_trapdoor']=data(ROOT/'catalog-source/bedrock-1.26.30.5/vanilla-terrain.json')['texture_data']['iron_trapdoor']
            self.assertEqual(atlas,json.loads(new.read('textures/terrain_texture.json')))
            for name in set(old.namelist())-{'manifest.json','blocks.json','textures/terrain_texture.json'}:
                self.assertEqual(old.read(name),new.read(name),name)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--baseline',type=Path)
    args,rest=p.parse_known_args();BASELINE=args.baseline
    unittest.main(argv=[__file__,*rest])
