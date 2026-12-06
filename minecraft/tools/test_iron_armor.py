#!/usr/bin/env python3
"""Check iron armor assets and shield correction, not Bedrock rendering."""
import argparse
import io
import json
from pathlib import Path
import unittest
import zipfile
from PIL import Image, ImageChops
import prepare_iron_armor as armor
from build_complete_snow_bundle import BASE, OUTPUT as SNOW
from build_complete_water_bundle import OUTPUT, RP, BP

ROOT=Path('minecraft')
BASELINE=None
FILES={f'textures/models/armor/iron_{n}.png' for n in ('1','2')}|{f'textures/items/iron_{n}.png' for n in ('helmet','chestplate','leggings','boots')}
SHIELD='textures/entity/shield.png'

def read_json(path):
    text=path.read_text(encoding='utf-8-sig')
    return json.loads('\n'.join(x for x in text.splitlines() if not x.lstrip().startswith('//')))

class ArmorTests(unittest.TestCase):
    def test_vanilla_paths_and_layers(self):
        atlas=read_json(ROOT/'catalog-source/bedrock-1.26.30.5/vanilla-item-texture.json')['texture_data']
        for item in ('helmet','chestplate','leggings','boots'):
            attach=read_json(armor.REF/f'vanilla-iron_{item}.json')['minecraft:attachable']['description']
            self.assertEqual(attach['identifier'],f'minecraft:iron_{item}')
            layer='iron_2' if item=='leggings' else 'iron_1'
            self.assertEqual(attach['textures']['default'],f'textures/models/armor/{layer}')
            self.assertEqual(attach['geometry']['default'],f'geometry.humanoid.armor.{item}')
            self.assertEqual(atlas[item]['textures'][2],f'textures/items/iron_{item}')
        geo=read_json(armor.REF/'vanilla-armor-geometry.json')['geometry.humanoid']['bones']
        boxes={b['name']:b['cubes'][0] for b in geo if 'cubes' in b}
        for name,uv in [('head',[0,0]),('body',[16,16]),('rightArm',[40,16]),('rightLeg',[0,16])]:
            self.assertEqual(boxes[name]['uv'],uv)
        generated=armor.create()
        for path,expected in generated.items():
            with Image.open(path) as actual:self.assertEqual((actual.mode,actual.size,actual.tobytes()),(expected.mode,expected.size,expected.tobytes()),str(path))
        for layer in ('iron_1','iron_2'):
            with Image.open(armor.REF/f'vanilla-{layer}.png') as v,Image.open(armor.OUTPUT/f'models/armor/{layer}.png') as actual:
                self.assertEqual(actual.size,(1024,512))
                self.assertIsNone(ImageChops.difference(actual.getchannel('A'),v.getchannel('A').resize(actual.size,Image.Resampling.NEAREST)).getbbox())
        for item in ('helmet','chestplate','leggings','boots'):
            with Image.open(armor.OUTPUT/f'items/iron_{item}.png') as icon:
                self.assertEqual((icon.size,icon.mode),((256,256),'RGBA'))
                self.assertEqual(icon.getchannel('A').getextrema(),(0,255))

    def test_shield_faces_swapped_without_touching_other_uvs(self):
        before=Image.open(ROOT/'shield-reference/shield-before-swap.png').convert('RGBA')
        after=Image.open(ROOT/'realistic-dirt'/SHIELD).convert('RGBA')
        a=(8,8,104,184);b=(112,8,208,184)
        self.assertEqual(before.crop(a).tobytes(),after.crop(b).tobytes())
        self.assertEqual(before.crop(b).tobytes(),after.crop(a).tobytes())
        before.paste(after.crop(a),a[:2]);before.paste(after.crop(b),b[:2])
        self.assertEqual(before.tobytes(),after.tobytes())

    def test_complete_bundle(self):
        with zipfile.ZipFile(BASE) as main, zipfile.ZipFile(OUTPUT) as outer:
            self.assertIsNone(main.testzip());self.assertIsNone(outer.testzip())
            self.assertEqual(json.loads(main.read('manifest.json'))['header']['version'],[2,7,23])
            with zipfile.ZipFile(io.BytesIO(outer.read(RP))) as rp:
                for name in FILES|{SHIELD,'textures/blocks/lava_still.png','textures/blocks/coarse_dirt.png','textures/blocks/trapdoor.png'}:
                    self.assertEqual(main.read(name),rp.read(name),name)
                self.assertIn('textures/blocks/water_still_grey.png',rp.namelist())
            with zipfile.ZipFile(io.BytesIO(outer.read(BP))) as bp:self.assertIn(b'aegis:sand_footprint',bp.read('scripts/main.js'))

    def test_previous_pack_and_shield_swap(self):
        if BASELINE is None:self.skipTest('pass --baseline /path/to/v2.7.17.mcpack')
        with zipfile.ZipFile(BASELINE) as old,zipfile.ZipFile(BASE) as new:
            self.assertEqual(set(new.namelist()),set(old.namelist())|FILES)
            m=json.loads(old.read('manifest.json'));m['header']['version']=[2,7,23]
            for module in m['modules']:module['version']=[2,7,23]
            self.assertEqual(m,json.loads(new.read('manifest.json')))
            for name in set(old.namelist())-{'manifest.json',SHIELD}:
                self.assertEqual(old.read(name),new.read(name),name)
            before=Image.open(io.BytesIO(old.read(SHIELD))).convert('RGBA')
            after=Image.open(io.BytesIO(new.read(SHIELD))).convert('RGBA')
            a=(8,8,104,184);b=(112,8,208,184)
            self.assertEqual(before.crop(a).tobytes(),after.crop(b).tobytes())
            self.assertEqual(before.crop(b).tobytes(),after.crop(a).tobytes())
            before.paste(after.crop(a),a[:2]);before.paste(after.crop(b),b[:2])
            self.assertEqual(before.tobytes(),after.tobytes(),'other shield UVs must remain unchanged')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--baseline',type=Path)
    args,rest=p.parse_known_args();BASELINE=args.baseline
    unittest.main(argv=[__file__,*rest])
