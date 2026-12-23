"""Body seek before the attached face. Isolated BP_YardDriver17 change for a 17H baseline.
Dry-run in Python by passing project and writing neither the .dsl nor the .uasset.
To install in the project editor execute this file with scratch set to the work path.
"""
from pathlib import Path
import re
def compact(text):
 return ''.join(text.split())
def reorder(source):
 lines=source.splitlines(keepends=True)
 seek='@SkeletalMeshComponent.SetPosition@ (@self.HeroFace17@)'.replace('@',chr(96))
 body=seek.replace('HeroFace17','HeroMesh17')
 face_indices=[i for i,l in enumerate(lines) if seek in l]
 body_indices=[i for i,l in enumerate(lines) if body in l and 'WashTime134' in l]
 assert len(face_indices)==1 and len(body_indices)==2
 i=face_indices[0]
 if i==body_indices[-1]+1:return source
 assert i<body_indices[0] and 'WashTime134' in lines[i]
 assert 'FaceState17' in lines[i]
 assert body_indices[-1]==body_indices[0]+1
 line=lines.pop(i)
 lines.insert(body_indices[-1],line)
 result=''.join(lines)
 assert sorted(result.splitlines())==sorted(source.splitlines())
 assert result.rfind(body,0,result.index(seek))>result.index('A17_FaceBrushC')
 assert result.count('(')==result.count(')')
 return result
def validate(canonical):
 s=compact(canonical)
 seek='SkeletalMeshComponent.SetPosition'
 face=seek+'`(`self.HeroFace17`)'
 body=seek+'`(`self.HeroMesh17`)'
 assert s.count(face)==1 and s.count(body)>=12
 hits=[m.start() for m in re.finditer(re.escape(body),s) if 'WashTime134' in s[m.end():m.end()+52]]
 assert len(hits)==2 and max(hits)<s.index(face)
 for token in ('SetBlendSpacePosition','Hero17.Bound.Victor','NPC17.Viktor.Bound','NeighborActor17','BP_MH17','A17_Idle','/Game/Motion17/BS_Sample17','A17_Gasp_TurnL','A17_DriverC','A17_StairsUp','A17_FaceBrushC','A17_BrushC','A17_GiveC','A17_TakeC','A17_RadioC','A17_RefuelC','A17_BenchC','A17_SofaC','CashierHead17C','17F.Boris.Bound','17F.Sergey.Bound','Kit17F_Petrl'):
  assert token in s,token
def install17i(work):
 import unreal as ue
 here=Path(work)/'car17i'
 project=Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()))
 assert project.parent.name.lower()=='lab17' and project.name=='Rayon1992'
 path=project/'SourceArt'/'YardDriver17.dsl'
 original=path.read_text('utf-8-sig')
 updated=reorder(original)
 if updated==original:
  print('SYNC17I no source change needed')
  return
 validate(updated)
 assert compact(original)==compact((Path(work)/'actor17.dsl').read_text('utf-8-sig'))
 graph=ue.EditorAssetLibrary.load_asset('/Game/Logic/BP_YardDriver17')
 assert graph
 d=ue.get_default_object(ue.load_class(None,'/Script/BlueprintToolsets.BlueprintDslToolset'))
 def read():
  return str(d.call_method('Read',(graph.get_path_name(),'EventGraph',False)).dsl)
 before=read()
 assert compact(before)==compact((Path(work)/'canonicalActor17.dsl').read_text('utf-8-sig')), 'Driver graph diverged; no write'
 result=d.call_method('Write',(graph.get_path_name(),updated,'EventGraph'))
 summary=str(result)
 assert 'entry_fallbacks: 0' in summary and not ('error' in summary.lower() and 'diagnostic' in summary.lower()),summary[-1400:]
 ue.BlueprintEditorLibrary.compile_blueprint(graph)
 after=read()
 validate(after)
 scope={'__name__':'graph_compare'}
 exec((here/'verifygraph.py').read_text('utf8'),scope)
 print('verified',scope['verify'](before,after))
 assert ue.EditorAssetLibrary.save_loaded_asset(graph,False)
 path.write_text(updated,encoding='utf8',newline='\n')
 print('SYNC17I saved BP_YardDriver17; body before face')
if 'scratch' in globals():install17i(scratch)
