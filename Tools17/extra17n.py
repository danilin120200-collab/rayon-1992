"""Prevent accidentally shipping a partial set. Run inside the map editing commandlet."""
from pathlib import Path
import json
clips=json.loads((scratch/'baked17n.json').read_text('utf8'))
assert len(clips)==7
for name,item in clips.items():
    assert E.does_asset_exist(item['asset']),name
for name in ('/Game/Cast/Wardrobe17/MI_Denis17N_Top','/Game/Cast/Wardrobe17/MI_Denis17N_Leg','/Game/Courtyard/SM_Shell17N','/Game/Courtyard/SM_Column17N'):
    assert E.does_asset_exist(name),name
for rel in ('cab17n/horn.py','kit17n/lamp.py','fight17n/service.py'):
    assert (scratch/rel).is_file(),rel
source=(scratch/'start17n/YardDriver17.dsl').read_text('utf-8-sig')
import runpy
staged=runpy.run_path(str(scratch/'assemble17n.py'),run_name='preflight')['assemble'](source)
for name in clips:
    assert 'A17_'+name in staged,name
assert all(t in staged for t in ('17N.Horn.On','17N.Repair.PreservedFLBR','17N.Indicator.Cancelled','17N.Kit.Street','cabShift17N'))
print('All animation and geometry references ready')
