"""Assert events from actual Win64 runs. Keep only the markers required for regression evidence."""
from pathlib import Path
import sys,re,json,hashlib
w=Path(__file__).parent
checks={
'Duel':'17N.Kit.Boxing 17N.Gloves.On Practice.Ready Hit.HeavyBag Ropes.Enter Pair.Begin Pair.Finish Pair.Return Test.Duel',
'Ropes':'Ropes.NeedKit Ropes.Enter Ropes.Leave Ropes.Enter Ropes.Leave Test.Ropes',
'Repair':'17N.Repair.TestFLBR Repair.Begin 17N.Repair.KeepLenses Repair.Done 17N.Repair.LensesRestored 17N.Repair.PreservedFLBR 17N.Repair.PanelsFLBR Test.Repair',
'Pilot14':'Turn15.Left 17N.Input.Right Turn15.Right 17N.Indicator.LtoR.BothPanels 17N.Input.Right Turn15.Right 17N.Indicator.Cancelled Test.Pilot14',
'Cockpit':'17N.Horn.On 17N.Horn.Release 17N.Horn.On 17N.Horn.Release Test.Rim',
'Locker133':'17N.Kit.Boxing 17N.Gloves.On 17N.Gloves.Off 17N.Kit.Street Test.Locker133',
'Gym132':'17N.Kit.Boxing 17N.Gloves.On 17N.Gloves.Off 17N.Kit.Street Test.Gym132',
'Workout':'Practice.NeedKit 17N.Kit.Boxing Practice.Ready Hit.HeavyBag Hit.LightBag Locker133.Tucked Test.Workout'}
main_cases=list(checks)
checks.update({
 'Board':'Board.Left Hero17.Anim.A17_BoardC Car.Drive Car.Parked Board.Right Hero17.Anim.A17_BoardRC Car.Drive Car.Parked Test.Board',
 'Wash134':'Wash134.Start Hero17.Anim.A17_WashC Hero17.Anim.A17_BrushC Wash134.End Test.Wash134',
 'Pump14':'Car.Drive Pump14.Begin Hero17.Anim.A17_RefuelC Pump14.End',
 'Apple17C':'Sale.Apple3 Hero17.Anim.A17_BuyC Fruit.Taken Hero17.Anim.A17_GiveC Fruit.Given Test17C.Transfer',
 'Parkour132':'Climb.Start Hero17.Anim.A17_ClimbC Climb.Land Hero17.Anim.A17_BenchC Test.Parkour132',
 'Stride133':'Hero17.Anim.A17_BenchC Bench.Standing Hero17.Anim.A17_SofaC Bench.Standing Test.Stride133',
 'Balcony134':'Motion134.SideStart Balcony133.Catch Motion134.Grip Motion134.Pull Motion134.Over Motion134.Release Climb.Land Motion134.Inside Motion134.Perched Motion134.Tuck Motion134.Recovered Test.Balcony134',
 'Balcony133':'Deck133.Roof Balcony133.Catch Climb.Land Deck133.In Deck133.Guarded Balcony133.Leave Balcony133.Free Deck133.Outside Test.Balcony133'})
def inspect(tag,case):
 name='run17_'+tag+case
 txt=(w/(name+'.log')).read_text('utf-8-sig',errors='replace')
 events=re.findall(r'LogBlueprintUserMessages: \[[^]]+\] ([^\r\n]+)',txt)
 issues=re.findall(r'(?im)^(?:LogScript: Warning|Log\w+: Error:|Fatal error|Assertion failed|.*?Blueprint Runtime Error|.*?Accessed None).*',txt)
 if 'LogExit: Exiting' not in txt:issues.append('Incomplete')
 audio='all audio being disabled' not in txt
 visual=case=='Cockpit' and '-benchmark' in txt and not audio
 if case=='Cockpit' and not visual and not audio:issues.append('disabled sound in real-time test')
 want=(['Hero17.Anim.A17_RadioC','Test.Rim'] if visual else checks.get(case,'').split())
 timeline=iter(events)
 for e in want:
  if e not in timeline:issues.append('missing or out of order '+e);break
 for e in ('17N.Glove17N_L.Bound','17N.Glove17N_R.Bound','Hero17.Bound.Victor'):
  if e not in events:issues.append(e)
 if case=='Cockpit' and not visual and (events.count('17N.Horn.On'),events.count('17N.Horn.Release'))!=(2,2):issues.append('horn count')
 if case=='Pilot14' and events.count('Turn15.Right')!=2:issues.append('indicator count')
 keys=set(want)
 clips=sorted(set(e.split('Hero17.Anim.')[1] for e in events if e.startswith('Hero17.Anim.')))
 shots=len(list((w/name/'Saved/Screenshots/Windows').glob('*.png')))
 points={}
 for marker in ('17N.Repair.SocketTimeSideGapCm','17N.Pull.TimeCm'):
  coords=[tuple(map(float,re.findall(r'[-+]?\d*\.?\d+',events[i+1]))) for i,x in enumerate(events[:-1]) if x==marker]
  if coords:
   sample=[round(x,3) for _,_,x in coords]
   points[marker]=[len(coords),min(sample),max(sample)]
   if '--details' in sys.argv:print(marker,coords[::max(1,len(coords)//12)])
 reduced=[e for e in events if e in keys or e.startswith(('17N.','Test.','Test17','Pair.','Ropes.','Repair.','Turn15.')) and e not in points]
 if case=='Repair' and not any('A17_Service' in clip for clip in clips): issues.append('Missing repair animation')
 if case=='Repair' and (not points or points['17N.Repair.SocketTimeSideGapCm'][2]>3.0): issues.append('Check socket timing')
 if case in ('Workout','Duel') and 'A17_GloveRoundN' not in clips:issues.append('Boxing not animated')
 if case in ('Duel','Ropes') and 'A17_GloveRopesN' not in clips:issues.append('Entry not animated')
 if case in ('Locker133','Gym132') and 'A17_LockerN' not in clips:issues.append('Locker not animated')
 if case not in checks and not any(e.startswith(('Test.','Test17')) for e in events):issues.append('no completion marker')
 print(case,shots,'PASS' if not issues else issues[:3],','.join(clips),points)
 if issues or '--details' in sys.argv: print(' '.join(reduced)[:1350])
 return dict(case=case,tag=tag,audio=audio,sha256=hashlib.sha256((w/(name+'.log')).read_bytes()).hexdigest(),frames=shots,clips=clips,sequence=reduced,tracked=points,issues=issues[:5])
if __name__=='__main__':
 tag=sys.argv[1]
 cases=[arg for arg in sys.argv[2:] if not arg.startswith('--')] or main_cases
 rows=[inspect(tag,c) for c in cases]
 if '--save' in sys.argv:
  assert not any(r['issues'] for r in rows)
  (w/('events17n_'+tag+'.json')).write_text(json.dumps(rows,ensure_ascii=False,indent=1)+'\n','utf8')
 sys.exit(int(any(r['issues'] for r in rows)))
