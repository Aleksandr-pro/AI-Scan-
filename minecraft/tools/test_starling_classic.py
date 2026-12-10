#!/usr/bin/env python3
"""Structural checks for the standalone classic atmosphere pack, not a game test."""
import json
import math
from pathlib import Path
from uuid import UUID
from zipfile import ZipFile
from PIL import Image, ImageChops, ImageStat

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / 'starling-classic'
archive_path = ROOT / 'starling-classic.mcpack'
expected = {p.relative_to(PACK).as_posix() for p in PACK.rglob('*') if p.is_file()}
with ZipFile(archive_path) as z:
    assert set(z.namelist()) == expected
    assert z.testzip() is None
    for name in expected:
        assert z.read(name) == (PACK / name).read_bytes(), name
    manifest = json.loads(z.read('manifest.json'))
    assert manifest['format_version'] == 2 and 'pbr' not in manifest.get('capabilities', [])
    assert len({UUID(manifest['header']['uuid']), UUID(manifest['modules'][0]['uuid'])}) == 2
    assert manifest['modules'][0]['type'] == 'resources'
    fog = json.loads(z.read('fogs/default_fog_setting.json'))['minecraft:fog_settings']
    assert fog['description']['identifier'] == 'minecraft:fog_default'
    for kind in ('air', 'weather', 'water', 'lava', 'lava_resistance'):
        value = fog['distance'][kind]
        assert value['fog_start'] <= value['fog_end'] and value['render_distance_type'] in ('fixed', 'render')
    assert fog['distance']['water']['transition_fog']['max_seconds'] == 30
    assert not any(s.startswith(('shaders/', 'lighting/', 'atmospherics/', 'biomes/')) or s.endswith('.texture_set.json') for s in expected)

for name, size, alpha in [('water_still_grey.png', 32, 240), ('water_flow_grey.png', 64, 255)]:
    img = Image.open(PACK / 'textures/blocks' / name).convert('RGBA')
    assert img.size == (size, 32*size) and img.getchannel('A').getextrema() == (alpha, alpha)
    frames = [img.crop((0, t*size, size, (t+1)*size)).convert('RGB') for t in range(32)]
    differences = [sum(ImageStat.Stat(ImageChops.difference(frames[i], frames[(i+1)%32])).mean)/3 for i in range(32)]
    assert min(differences) > 0 and differences[-1] < max(differences) * 1.5
    # Opposing border texels represent adjacent samples on a torus; difference
    # should be comparable to ordinary adjacent texels, not an arbitrary seam.
    for im in frames:
        edge = sum(abs(im.getpixel((0,y))[0]-im.getpixel((size-1,y))[0]) for y in range(size))/size
        step = sum(abs(im.getpixel((1,y))[0]-im.getpixel((0,y))[0]) for y in range(size))/size
        assert edge < 2.5*max(step, 1)
    print(name, img.size, 'loop mean change', round(differences[-1], 2))
sun = Image.open(PACK / 'textures/environment/sun.png').convert('RGBA')
assert sun.size == (128,128) and sun.getpixel((0,0))[3] == 0 and sun.getpixel((64,64))[3] >= 240
print('Archive, manifest, fog, textures and animation checks passed. No in-game test performed.')
