#!/usr/bin/env python3
"""Validate sand art, Bedrock particle schema and mocked movement, not the game."""
import hashlib
import json
from pathlib import Path
import subprocess
import unittest
from PIL import Image
from jsonschema import Draft7Validator
import prepare_sand_footprint as art

ROOT=Path('minecraft')
PARTICLE=ROOT/'sand-footprints/resources/particles/sand_footprint.json'
SCHEMA=ROOT/'snow-footprints/reference/mojang-particle-schema.json'
SNOW=ROOT/'snow-footprints/resources/particles/footprint.json'

class SandFootprintsTest(unittest.TestCase):
    def test_photo_art_and_transparent_edges(self):
        with Image.open(art.REFERENCE) as source:self.assertEqual(source.size,(1024,1024))
        expected=art.prepare()
        with Image.open(art.OUTPUT) as im:
            self.assertEqual((im.mode,im.size),('RGBA',(256,512)))
            self.assertEqual(im.tobytes(),expected.tobytes())
            alpha=im.getchannel('A')
            self.assertEqual(alpha.getextrema(),(0,245))
            for border in [alpha.crop((0,0,256,1)),alpha.crop((0,511,256,512)),alpha.crop((0,0,1,512)),alpha.crop((255,0,256,512))]:
                self.assertEqual(border.getextrema(),(0,0),'all four edges must fade to transparent')
            self.assertGreater(alpha.getpixel((128,256)),200)

    def test_vanilla_particle_schema_and_snow_parity(self):
        raw=SCHEMA.read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),'825bb454a5ebb2249114dc84b07be219bbc08ee200355d28b16964e723af9203')
        particle=json.loads(PARTICLE.read_text());snow=json.loads(SNOW.read_text())
        self.assertEqual(particle['particle_effect']['description']['identifier'],'aegis:sand_footprint')
        self.assertEqual(particle['particle_effect']['description']['basic_render_parameters']['texture'],'textures/particle/aegis_sand_footprint')
        particle['particle_effect']['description']['identifier']='aegis:snow_footprint'
        particle['particle_effect']['description']['basic_render_parameters']['texture']='textures/particle/aegis_snow_footprint'
        self.assertEqual(particle,snow,'size, material, one-minute life and fade must match snow')
        actual=json.loads(PARTICLE.read_text())
        errors=list(Draft7Validator(json.loads(raw)).iter_errors(actual['particle_effect']))
        self.assertEqual([f'{list(e.absolute_path)}: {e.message}' for e in errors],[])

    def test_logic_and_entrypoint(self):
        for path in ('test_sand_footprints.mjs','test_sand_footprints_runtime.mjs'):
            subprocess.run(['node',str(ROOT/'tools'/path)],check=True)
        for name in ('main.js','footsteps.js'):
            subprocess.run(['node','--check',str(ROOT/'sand-footprints/behavior/scripts'/name)],check=True)

if __name__=='__main__':unittest.main()
