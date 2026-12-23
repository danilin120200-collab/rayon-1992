"""Dry checks on the authoring data. The parent Win64 passes validate the actual game separately."""
from author import *
import runpy
def clip(n):return json.loads((outP/('keys_'+n+'.json')).read_text('utf8'))
def check():
 report={}
 base=(work.parent/'lab17/Rayon1992/SourceArt/YardDriver17.dsl').read_text('utf-8-sig')
 patched=runpy.run_path(str(outP/'patch.py'))['patch'](base)
 for src in ('car17i/sync17i.py','kit17n/patch.py'):
  runpy.run_path(str(work/src))['validate'](patched)
 f=clip('Gasp_Rest')
 for s,d in sides:
  def minElbow(frames):return min(abs(fk(a,'lowerarm_'+s)[0][0]) for a in frames)
  before=minElbow(read('keys_Gasp_Rest'))
  after=minElbow(f)
  assert after>22>before
  report['minElbowOffset'+s]=roundvec([before,after])
 a=clip('LowerP')
 def match(x,y):return all(length(sub(x[b][:3],y[b][:3]))<1e-4 and abs(dot(x[b][3:7],y[b][3:7]))>.99999 for b in bones)
 assert match(a[-1],clip('CrouchP')[0]) and match(a[0],f[0])
 assert all(y['pelvis'][2]<x['pelvis'][2] for x,y in zip(a,a[1:]))
 report['maxAnkleDriftCm']=max(length(sub(fk(fr,'foot_'+s)[0],fk(a[0],'foot_'+s)[0])) for fr in a for s,d in sides)
 assert report['maxAnkleDriftCm']<.5
 report['hipDepthBeforeAfterCm']=roundvec([62.4,a[-1]['pelvis'][2]])
 a,b=clip('WashCP'),clip('BrushCP')
 assert max(length(sub(fk(a[-1],k)[0],fk(b[0],k)[0]))for k in bones)<.001
 report['brushPickupReturnOffsetCm']=[length(sub(add([2074.3,782.4,74.7],socket(b[i],'hand_l',BRUSH)),[2096.7,854.1,200.6]))for i in [2,71]]
 assert max(report['brushPickupReturnOffsetCm'])<.1
 assert match(clip('ThanksP')[0],clip('ThanksP')[-1])
 print(report)
 (outP/'Integrity17P.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
if __name__=='__main__':check()
