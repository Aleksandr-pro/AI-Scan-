#!/usr/bin/env python3
"""Build the full Bedrock pack with the prepared photographic block textures.

Run after prepare_mud_concrete.py, prepare_stripped_oak.py,
prepare_stained_glass_panes.py, prepare_andesite.py, prepare_pot_shelf.py,
prepare_snow_normal.py, prepare_copper_block.py, prepare_ordinary_ice.py and
optimize_png_lossless.py as needed. Preserves all
other archive paths and replaces existing entries from the source tree. The
archive inventory is the source of the omission list; no prior archive is needed.
"""
import json
import os
from pathlib import Path
import tempfile
import zipfile

ROOT=Path('minecraft')
SOURCE=ROOT/'realistic-dirt'
PACK=ROOT/'realistic-dirt.mcpack'
VERSION=[2,7,24]
COLORS=('black','white','pink')
NEW=('textures/blocks/sculk.png','textures/blocks/door_iron_upper.png','textures/blocks/door_iron_lower.png','textures/blocks/iron_trapdoor.png','textures/items/door_iron.png', *(f'textures/blocks/photo_carpet_{color}.png' for color in ('white','gray','red','blue','black')), 'textures/blocks/magma.png', *(f'textures/models/armor/gold_{name}.png' for name in ('1','2')), *(f'textures/items/gold_{name}.png' for name in ('helmet','chestplate','leggings','boots')), *(f'textures/blocks/{name}.png' for name in ('barrel_side','barrel_bottom','barrel_top','barrel_top_open')), *(f'textures/models/armor/{name}.png' for name in ('iron_1','iron_2')), *(f'textures/items/iron_{name}.png' for name in ('helmet','chestplate','leggings','boots')), *(f'textures/blocks/{name}.png' for name in ('trapdoor','spruce_trapdoor','birch_trapdoor','jungle_trapdoor','acacia_trapdoor','dark_oak_trapdoor','mangrove_trapdoor')), 'textures/blocks/coarse_dirt.png','textures/blocks/dirt_with_roots.png','textures/blocks/packed_mud.png','textures/blocks/concrete_white.png',
     'textures/blocks/concrete_red.png','textures/blocks/stripped_oak_log.png',
     'textures/blocks/stone_andesite.png','textures/blocks/flower_pot.png',
     'textures/blocks/oak_shelf.png','textures/blocks/copper_block.png',
     'textures/blocks/ice.png', 'textures/blocks/lava_still.png', 'textures/blocks/lava_flow.png',
     *(f'textures/blocks/{name}.png' for name in ('piston_side','piston_bottom','piston_inner','piston_top_normal','piston_top_sticky')),
     'textures/entity/pistonarm/pistonArm.png','textures/entity/pistonarm/pistonArmSticky.png',
     'textures/entity/shield.png', 'textures/items/wood_sword.png', 'textures/items/iron_sword.png',
     'textures/models/armor/elytra.png', 'textures/items/elytra.png',
     'textures/items/broken_elytra.png',
     *(f'textures/blocks/photo_stained_glass_{c}_pane_edge.png' for c in COLORS))


def main():
    manifest_path=SOURCE/'manifest.json'
    manifest=json.loads(manifest_path.read_text(encoding='utf-8'))
    manifest['header']['version']=VERSION
    for module in manifest['modules']:module['version']=VERSION
    manifest_path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    terrain_path=SOURCE/'textures/terrain_texture.json'
    terrain=json.loads(terrain_path.read_text(encoding='utf-8'))
    terrain['texture_data']['packed_mud']={'textures':'textures/blocks/packed_mud'}
    terrain['texture_data']['white_concrete']={'textures':'textures/blocks/concrete_white'}
    terrain['texture_data']['red_concrete']={'textures':'textures/blocks/concrete_red'}
    terrain['texture_data']['stripped_oak_log_side']={'textures':'textures/blocks/stripped_oak_log'}
    # Vanilla assigns this path to ordinary and waxed, unoxidized copper.
    terrain['texture_data']['copper_block']={'textures':'textures/blocks/copper_block'}
    # Ordinary ice only; packed, blue and frosted ice use different paths.
    terrain['texture_data']['ice']={'textures':'textures/blocks/ice'}
    # Distinct vanilla atlas keys: ordinary dirt and grass remain unchanged.
    for name in ('coarse_dirt','dirt_with_roots'):
        terrain['texture_data'][name]={'textures':f'textures/blocks/{name}'}
    # Vanilla trapdoor identifiers use the full texture on a thin vanilla slab.
    for name in ('trapdoor','spruce_trapdoor','birch_trapdoor','jungle_trapdoor','acacia_trapdoor','dark_oak_trapdoor','mangrove_trapdoor'):
        terrain['texture_data'][name]={'textures':f'textures/blocks/{name}'}
    # Vanilla barrel slots use two variants for closed/open state, and the
    # engine rotates the barrel block's north-facing lid with its direction.
    for name,paths in (('barrel_side',['barrel_side','barrel_side']),
                       ('barrel_bottom',['barrel_bottom','barrel_bottom']),
                       ('barrel_top',['barrel_top','barrel_top_open'])):
        terrain['texture_data'][name]={'textures':[f'textures/blocks/{p}' for p in paths]}
    # Give modern carpet blocks independent atlas slots; do not alter wool.
    for color in ('white','gray','red','blue','black'):
        terrain['texture_data'][f'photo_carpet_{color}']={'textures':f'textures/blocks/photo_carpet_{color}'}
    # Ordinary sculk only; its vanilla 4-frame flipbook is not overridden.
    terrain['texture_data']['sculk']={'textures':'textures/blocks/sculk'}
    # Vanilla magma flipbook uses this slot and three 10-tick frames.
    terrain['texture_data']['magma']={'textures':'textures/blocks/magma'}
    # Iron trapdoor's vanilla slot; the door uses vanilla upper/lower arrays.
    terrain['texture_data']['iron_trapdoor']={'textures':'textures/blocks/iron_trapdoor'}
    # Vanilla fluid UV mapping; existing vanilla flipbook entries animate them.
    terrain['texture_data']['still_lava']={'textures':'textures/blocks/lava_still'}
    terrain['texture_data']['flowing_lava']={'quad':1,'textures':'textures/blocks/lava_flow'}
    # Explicit Bedrock sample stage arrays: retain the client's growth indices.
    for key,prefix,count in (('wheat','wheat',8),('carrots','carrots',4),('potatoes','potatoes',4),('beetroot','beetroots',4)):
        terrain['texture_data'][key]={'textures':[f'textures/blocks/{prefix}_stage_{i}' for i in range(count)]}
    # Piston base is shared; the visible moving head comes from the entity atlas.
    for key,path in (('piston_top','piston_inner'),('piston_top_normal','piston_top_normal'),
                     ('piston_top_sticky','piston_top_sticky'),('piston_side','piston_side'),('piston_bottom','piston_bottom')):
        terrain['texture_data'][key]={'textures':[f'textures/blocks/{path}']}
    # Vanilla uses the same texture for natural andesite, its slabs, stairs
    # and wall. The polished-andesite texture remains untouched.
    for key in ('andesite','andesite_slab','andesite_wall'):
        terrain['texture_data'][key]={'textures':'textures/blocks/stone_andesite'}
    terrain['texture_data']['flower_pot']={'textures':'textures/blocks/flower_pot'}
    terrain['texture_data']['oak_shelf']={'textures':['textures/blocks/oak_shelf']}
    for color in COLORS:
        key=f'photo_stained_glass_{color}_pane_edge'
        terrain['texture_data'][key]={'textures':f'textures/blocks/{key}'}
    terrain_path.write_text(json.dumps(terrain,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    blocks_path=SOURCE/'blocks.json'
    blocks=json.loads(blocks_path.read_text(encoding='utf-8'))
    # Preserve the vanilla iron-door half/face mapping and trapdoor sound.
    blocks['iron_door']={'sound':'iron','textures':{'down':'door_lower','side':'door_upper','up':'door_lower'}}
    blocks['iron_trapdoor']={'sound':'iron','textures':'iron_trapdoor'}
    # Modern colored carpets: only the texture key changes, not sound or shape.
    for color in ('white','gray','red','blue','black'):
        blocks[f'{color}_carpet']={'sound':'cloth','textures':f'photo_carpet_{color}'}
    # Preserve vanilla sculk sound and isotropic face orientation.
    blocks['sculk']={'isotropic':True,'sound':'sculk','textures':'sculk'}
    # Keep vanilla magma sound and isotropic block rendering.
    blocks['magma']={'isotropic':True,'sound':'stone','textures':'magma'}
    # Preserve the vanilla directional assignment; north is the unrotated lid.
    blocks['barrel']={'sound':'wood','textures':{'down':'barrel_side','east':'barrel_side',
        'north':'barrel_top','south':'barrel_bottom','up':'barrel_side','west':'barrel_side'}}
    for color in COLORS:
        face=f'photo_stained_glass_{color}'
        edge=f'{face}_pane_edge'
        # Preserve Bedrock samples' pane face assignment, including the
        # special east slot. Change only the three modern coloured panes.
        blocks[f'{color}_stained_glass_pane']={
            'sound':'glass', 'textures':{
                'down':face, 'east':edge, 'north':face, 'south':face,
                'up':face, 'west':face}}
    blocks_path.write_text(json.dumps(blocks,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    names=json.loads((ROOT/'realistic-dirt-archive-inventory.json').read_text(encoding='utf-8'))
    expected=set(names)
    if len(names)!=len(expected) or not set(NEW)<=expected:
        raise ValueError('Invalid archive inventory or missing required additions')
    for name in expected:
        if not (SOURCE/name).is_file():raise FileNotFoundError(name)
    with tempfile.NamedTemporaryFile(dir=ROOT,delete=False,suffix='.tmp') as tmp:
        tmp_name=tmp.name
    try:
        with zipfile.ZipFile(tmp_name,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as out:
            for name in sorted(expected):out.write(SOURCE/name,name)
        with zipfile.ZipFile(tmp_name) as check:
            if check.testzip() is not None or set(check.namelist())!=expected:raise ValueError('archive validation failed')
        os.replace(tmp_name,PACK)
    finally:
        if os.path.exists(tmp_name):os.unlink(tmp_name)
    print(f'{PACK}: {PACK.stat().st_size} bytes')

if __name__=='__main__':main()
