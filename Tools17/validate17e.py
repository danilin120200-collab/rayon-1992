"""Cross-check runtime evidence after contacts17c.py e1 and the Win64 launch test."""
from pathlib import Path
import json,re,hashlib,zipfile
w=Path(__file__).parent
out=w.parent/'outputs'
r=json.loads((w/'check_e1.json').read_text('utf8'))
required={'Apple17C':'BuyC GiveC','Wash134':'WashC BrushC','Cockpit':'DriverC RadioC BoardC','Pump14':'RefuelC',
          'Climb135':'ClimbC','Parkour132':'ClimbC','Stride133':'BenchC SofaC StairsUp StairsDown',
          'Move134':'CrouchC CrouchWalkC','Fitting':'JumpC FallC LandC BoardRC BoardC',
          'Shop':'','City15':'','Gym132':'','Works14':'','Look16':''}
signals={'Apple17C':['Fruit.Taken','Fruit.Given','Test17C.Transfer'],'Cockpit':['17C.Face.Off','17C.Face.On','FM135.Off'],
         'Move134':['Move134.Down','Move134.Stand','Move134.Ceiling'],'Wash134':['17C.Face.Restored'],
         'Pump14':['Pump14.Begin','Pump14.End'],'Parkour132':['Climb.Start','Climb.Land','Test.Parkour132']}
for key,names in required.items():
    row=r[key]
    assert row['exit'] and not row['errors'] and row['images']>0,key
    assert all('A17_'+n in row['states'] for n in names.split()),(key,row['states'])
    log=(w/('run17_e1'+key+'.log')).read_text('utf8',errors='replace')
    notes=[s.split('] ',1)[-1] for s in log.splitlines() if 'LogBlueprintUserMessages: [' in s]
    for event in ['Hero17.Bound.Victor','NPC17.Viktor.Bound','NPC17C.Nina.Ready','17E.Neighbor.Optical','17C.Fuel.Seam']+signals.get(key,[]):
        assert event in notes,(key,event)
    assert 'LogScript: Warning' not in log and 'Fatal error:' not in log
radio=r['Cockpit']['sockets']['radio_finger_to_key_cm']
assert radio[0]>=3 and radio[1]<.2
assert r['Pump14']['sockets']['refuel_nozzle_to_hand_cm'][3]<.1
wash=r['Wash134']['sockets']
assert wash['lip_gap_brush_cm'][2]>wash['lip_gap_before_cm'][2]+.35
assert r['Apple17C']['sockets']['held_apple_cm'][3]<.1
samples=json.loads((w/'Film17E.json').read_text('utf8'))
for key,clip in samples.items():
    assert clip['firstFrame']+clip['frames']==r[key[2:]]['images']
poses=json.loads((w/'fit17e/allPosesE.json').read_text('utf8'))['poses']
assert all(p[k]['E']==0 for p in poses for k in ('nape','sleeve','collar'))
print('PASS',len(required),'Win64 routes,',sum(r[k]['images'] for k in required),'PNGs,',sum(d['frames'] for d in samples.values()),'video frames,',len(poses),'Blender poses')
