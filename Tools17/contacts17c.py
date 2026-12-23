from pathlib import Path
import json,re,sys,statistics
root=Path(__file__).parent
version=sys.argv[1]
def vec(text):
    return [float(x) for x in re.findall(r'[XYZ]=\s*([-0-9.]+)',text)]
report={}
for file in sorted(root.glob('run17_'+version+'*.log')):
    route=file.stem[len('run17_'+version):]
    raw=file.read_text('utf8',errors='replace')
    notes=[s.split('] ',1)[-1] for s in raw.splitlines() if 'LogBlueprintUserMessages: [' in s]
    shots=sorted((file.with_suffix('')/'Saved/Screenshots/Windows').glob('*.png'))
    states=[]
    row=report[route]={}
    events=[]
    observations=[]
    state='None'
    for index,line in enumerate(notes):
        if line.startswith("Hero17.Anim."):
            state=line[12:]
            states.append(state)
        if re.match(r'^(17E\.|17C\.|Fruit\.|Test|Pump14\.|FM135\.|NPC17\.Viktor\.|Wash134\.|Sofa\.|Bench\.|Climb\.)',line):
            events.append(line)
        if line=='Contact17C' and index+3<len(notes):
            triplets=[vec(s) for s in notes[index+1:index+4]]
            if all(len(row)==3 for row in triplets):observations.append([state,*sum(triplets,[])])
    row.update(states=states,signals=events,images=len(shots))
    row['errors']=re.findall(r'^(?:LogScript: Warning|Log\w+: Error:|Fatal error|Assertion failed).*',raw,re.M)[:4]
    row['exit']='LogExit: Exiting' in raw
    row['sockets']={}
    def stats(key,values):
        if values:row['sockets'][key]=[len(values),round(min(values),2),round(statistics.median(values),2),round(max(values),2)]
    stats('lower_lip_to_bristles_cm',[x[5] for x in observations if 2.3<x[2]<3.72])
    stats('lip_gap_brush_cm',[x[4] for x in observations if 2.3<x[2]<3.72])
    stats('lip_gap_before_cm',[x[4] for x in observations if 0.1<x[2]<1.6])
    stats('radio_finger_to_key_cm',[x[6] for x in observations if 'RadioC' in x[0]])
    stats('refuel_nozzle_to_hand_cm',[x[7] for x in observations if 1.65<x[3]<4.9])
    stats('held_apple_cm',[x[8] for x in observations if ('BuyC' in x[0] and x[9]>.53) or ('GiveC' in x[0] and x[9]<.28)])
    print(route,len(shots),len(observations),list(dict.fromkeys(states))[:14],row['sockets'],row['errors'][:1])
    if observations:(root/('run17_'+version+route+'.sockets.json')).write_text(json.dumps(observations,indent=1))
(root/('check_'+version+'.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
