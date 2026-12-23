from pathlib import Path
import sys,json,re,struct,hashlib
w=Path(__file__).parent
modes='Wash134 Move134 Trees16 Works14 ForgeF Cockpit Pump14 Stair16 Climb135 ClubF Route Street City15 Gym132 Stride133 Shop Parkour132 Board Demo Plant134 Train Fleet15 Grass16 Balcony134'.split()
prefix=sys.argv[1] if len(sys.argv)>1 else 'i1'
if prefix in ('k1','j1','l1'):modes=['Wash134']
report={}
for m in modes:
 d=w/('run17_'+prefix+m)
 path=d.with_suffix('.log')
 if not path.is_file():
  print('pending',m)
  continue
 log=path.read_text('utf8',errors='ignore')
 if 'LogExit: Exiting' not in log:
  print('unfinished',m)
  continue
 assert '-dx11' in log and 'GTX 1650' in log and 'Video.Preset3' in log,m
 assert not re.search('LogScript: Warning|^Log[^:]+: Error:|Fatal error:|Failed to compile Material|Failed to load /Game/|Can.t find file for asset|Assertion failed',log,re.M),m
 if prefix in ('k1','j1','l1'):
  assert 'Set CVar [[r.CreateShadersOnLoad:1]]' in log
 n=len(re.findall(r'17F\.\w+\.Bound',log))
 a=len(re.findall(r'17F\.Kit17F_\w+\.Equipped',log))
 assert (n,a)==(12,24),m
 assert all(tag in log for tag in ('Hero17.Bound.Victor','NPC17.Viktor.Bound','NPC17C.Nina.Ready')),m
 def flags(t):
  return set(re.findall(r'LogBlueprintUserMessages: [^\]]+\] ((?:Test|Test16|Hero17\.Anim|Move134|Wash134|Temp)\.[\w.]+)',t))
 current=flags(log)
 ref=next((x for x in ('ih','h1') if (w/('run17_'+x+m+'.log')).exists()),None)
 pics=sorted((d/'Saved/Screenshots/Windows').glob('ScreenShot*.png'))
 gaps=[]
 base_count=None
 if ref:
  old=w/('run17_'+ref+m)
  gaps=sorted(flags(old.with_suffix('.log').read_text('utf8',errors='ignore'))-current)
  base_count=len(list((old/'Saved/Screenshots/Windows').glob('ScreenShot*.png')))
  if gaps or base_count!=len(pics):print('Review',m,base_count,len(pics),gaps)
 for i,p in enumerate(pics):
  with p.open('rb') as f:
   top=f.read(24);f.seek(-12,2);end=f.read(12)
  assert top.startswith(b'\x89PNG\r\n\x1a\n') and struct.unpack('>II',top[16:])==(1280,720) and end[4:8]==b'IEND',p
  assert p.name==f'ScreenShot{i:05d}.png'
 report[m]=dict(run=d.name,captures=len(pics),baseline=ref,baselineCaptures=base_count,missingMarkers=gaps,npcBindings=n,attachments=a,markers=sorted(current))
print('verified logs',len(report),'shots',sum(r['captures']for r in report.values()))
(w/('Routes17'+prefix[0].upper()+'.json')).write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n','utf8')
if '--complete' in sys.argv:assert len(report)==len(modes) and all(not row['missingMarkers'] and (row['baselineCaptures'] is None or row['baselineCaptures']==row['captures']) for row in report.values())
