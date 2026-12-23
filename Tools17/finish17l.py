"""End independent face playback when the brush is put down.
Normal MetaHuman face animation inherits the spine from the body during the rise.
"""
from pathlib import Path
import unreal as u
project=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
src=project/'SourceArt'/'YardDriver17.dsl'
scratch=project.parent.parent/'work'
assert project.parent.name=='lab17'
initial=src.read_text('utf-8-sig')
assert initial==(scratch/'backup17kStart'/'YardDriver17.dsl').read_text('utf-8-sig')
graph=u.EditorAssetLibrary.load_asset('/Game/Logic/BP_YardDriver17')
dsl=u.get_default_object(u.load_class(None,'/Script/BlueprintToolsets.BlueprintDslToolset'))
def read():return str(dsl.call_method('Read',(graph.get_path_name(),'EventGraph',False)).dsl)
mask='(@/Game/Logic/BP_BlockHUD.Washing134@ session)'.replace('@',chr(96))
gate=('(and '+mask+' (< (@/Game/Logic/BP_BlockHUD.WashTime134@ session) 4.2))').replace('@',chr(96))
lines=initial.splitlines(keepends=True)
touched=[]
for i,l in enumerate(lines):
    if mask in l and 'FaceState17' in l:
        lines[i]=l.replace(mask,gate)
        touched.append(i)
assert len(touched)==3
updated=''.join(lines)
assert updated.replace(gate,mask)==initial
with (scratch/'finish17l.log').open('w',encoding='utf8',buffering=1) as stream:
    before=read()
    (scratch/'driverBefore17l.dsl').write_text(before,'utf8')
    helpers={'__name__':'audit'}
    exec((scratch/'car17i/sync17i.py').read_text('utf8'),helpers)
    helpers['validate'](before)
    print('checking',touched,len(before),file=stream)
    result=str(dsl.call_method('Write',(graph.get_path_name(),updated,'EventGraph')))
    assert 'entry_fallbacks: 0' in result and not ('error' in result.lower() and 'diagnostic' in result.lower()),result[-1000:]
    # Write already compiles the Blueprint. The readback below verifies the compiled graph.
    after=read()
    (scratch/'driverAfter17l.dsl').write_text(after,'utf8')
    helpers['validate'](after)
    import difflib
    delta=list(difflib.unified_diff(before.splitlines(),after.splitlines(),n=0))
    print(len(delta),*delta[:20],sep='\n',file=stream)
    # Check round-trip, including all animation graph calls and state bindings.
    for token in ('SetPosition','PlayAnimation','SetPlayRate','SetAnimInstanceClass','SetHiddenInGame','SetBlendSpacePosition','PrintString','SetActorLocation','AttachToComponent','/Game/Motion17/'):
        assert before.count(token)==after.count(token),token
    assert after.count('WashTime134')==before.count('WashTime134')+3
    canon_gate=gate.replace(' session)',' _asbp_block_hud)')
    canon_mask=mask.replace(' session)',' _asbp_block_hud)')
    assert after.count(canon_gate)==3
    reverted=after.replace(canon_gate,canon_mask)
    check={'__name__':'graph_verification'}
    exec((scratch/'car17i/verifygraph.py').read_text('utf8'),check)
    norm=check['normalize']
    a,b=norm(before)
    c,d=norm(reverted)
    print('normalized',len(a),len(c),len(b),len(d),a==c,b==d,file=stream)
    if a!=c: print(list(set(a)-set(c))[:3],list(set(c)-set(a))[:3],file=stream)
    if b!=d: print(list(difflib.unified_diff(b,d,n=0))[:12],file=stream)
    assert a==c and b==d
    assert u.EditorAssetLibrary.save_loaded_asset(graph,False)
    src.write_text(updated,encoding='utf8',newline='\n')
    print('17L face handoff saved',file=stream)
