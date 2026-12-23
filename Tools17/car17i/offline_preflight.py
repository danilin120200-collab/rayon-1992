"""Dry run only. Does not launch Unreal, persist any asset or simulate animation playback."""
from pathlib import Path
import math,json,sys
from types import SimpleNamespace
home=Path(__file__).resolve().parent
scratch=home.parent
sources={p.name:p for p in home.glob('bake*.py')}
assert set(sources)=={'bake.py','bakefuel.py'}
durations={'BoardC':1.,'BoardRC':1.,'RadioC':17/30,'DriverC':2.,'RefuelC':6.4}
rig=json.loads((scratch/'motion17'/'rig17.json').read_text('utf8'))['skeleton']
batch={}
class Sim:
 def __init__(self,path):
  self.path=path
  self.name=path.split('A17_')[-1]
  self.locked=False
  self.tracks={}
 def get_editor_property(self,k):
  return {'skeleton':rig,'controller':self}[k]
 def get_play_length(self):return durations[self.name]
 def open_bracket(self,*args):assert not self.locked;self.locked=True
 def close_bracket(self,*args):assert self.locked;self.locked=False
 def set_bone_track_keys(self,b,p,r,s,_):
  assert self.locked and b in rig and b not in self.tracks
  assert len(p)==len(r)==len(s)==round(self.get_play_length()*(60 if self.name.startswith('Board') else 30))+1
  assert all(t==(1.,1.,1.) for t in s) and all(t==tuple(rig[b][:3])for t in p)
  self.tracks[b]=r
  return True
 def get_anim_pose_at_frame(self,i,settings):
  assert not self.locked
  return SimpleNamespace(get_bone_pose=lambda b: SimpleNamespace(rotation=self.tracks[b][i]))
 def get_path_name(self):return self.path
def record(seq,_):
 assert seq.name not in batch
 batch[seq.name]=len(seq.tracks)
 return True
ue=SimpleNamespace(EditorAssetLibrary=SimpleNamespace(load_asset=Sim,save_loaded_asset=record),AnimPoseEvaluationOptions=SimpleNamespace,Paths=SimpleNamespace(get_project_file_path=lambda:'Rayon1992'),Vector=lambda *a:a,Quat=lambda x,y,z,w:SimpleNamespace(x=x,y=y,z=z,w=w))
sys.modules['unreal']=ue
for name,p in sources.items():
 code=p.read_text('utf8').split(" (here/'Baked")[0]
 scope={}
 exec(compile(code,name,'exec'),scope)
 fn=scope['bake_car17i' if name=='bake.py'else 'bake_fuel17i']
 fn(scratch,lambda *a:None)
assert sum(batch.values())==57 and batch.keys()==durations.keys()
print('Offline preflight only. Curve counts:',batch)
