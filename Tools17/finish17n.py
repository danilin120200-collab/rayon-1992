"""One isolated UE pass. Load the live level, verify editable components, save only on graph success."""
from pathlib import Path
import unreal as u,runpy,sys,time,json,traceback,hashlib
project=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
src=project/'SourceArt'/'YardDriver17.dsl'
scratch=project.parent.parent/'work'
assert project.parent.name=='lab17'
E=u.EditorAssetLibrary
B=u.BlueprintEditorLibrary
D=u.get_default_object(u.load_class(None,'/Script/BlueprintToolsets.BlueprintDslToolset'))
log=(scratch/'finish17n.log').open('w',encoding='utf8',buffering=1)
def report(*args):print(*args,file=log,flush=True)
def unit17(path,ns=None):
    f=scratch/path
    env={'__name__':'editor_unit','__file__':str(f),'scratch':scratch,'u':u,'E':E,'B':B,'print':report}
    if ns:env.update(ns)
    exec(compile(f.read_text('utf8'),str(f),'exec'),env)
    return env
def attempt(name,callback):
    for i in range(5):
        try:
            report('START',name,i)
            result=callback()
            report('PASS',name)
            return result
        except Exception as e:
            report('FAILED',name,traceback.format_exc())
            # Retain this already loaded world briefly for a corrected pass, never save a failed graph.
            retry=scratch/('review17n-'+name+'-'+str(i)+'.flag')
            report('Waiting up to 210s for',retry.name)
            until=time.monotonic()+210
            while not retry.is_file() and time.monotonic()<until:time.sleep(2.)
            if not retry.is_file() or i==4:raise
            retry.unlink()
report('Opening',project)
world=u.EditorLoadingAndSavingUtils.load_map('/Game/Street/Block')
assert world and world.get_path_name()=='/Game/Street/Block.Block'
report('Loaded Block')
driver=E.load_asset('/Game/Logic/BP_YardDriver17')
initial=(scratch/'start17n/YardDriver17.dsl').read_text('utf-8-sig')
assert src.read_text('utf-8-sig') in (initial,(scratch/'combined17n.dsl').read_text('utf-8-sig'))
attempt('clothing',lambda:unit17('kit17n/install.py'))
attempt('steering',lambda:unit17('cab17n/mesh_ue.py'))
attempt('clips',lambda:unit17('bake17n.py'))
attempt('extra',lambda:unit17('extra17n.py',dict(driver=driver)))
def graph():
    renderer=unit17('assemble17n.py')
    updated=renderer['assemble'](initial)
    (scratch/'combined17n.dsl').write_text(updated,encoding='utf8',newline='\n')
    for path in ('kit17n/patch.py','kit17n/lamp.py','cab17n/horn.py','fight17n/service.py'):
        if (scratch/path).exists():
            unit17(path).get('install_fields',lambda x:None)(driver)
    B.compile_blueprint(driver)
    report('Compiling',len(updated))
    result=str(D.call_method('Write',(driver.get_path_name(),updated,'EventGraph')))
    (scratch/'compilation17n.txt').write_text(result,'utf8')
    report('Written',result[:720])
    assert 'entry_fallbacks: 0' in result and not ('error' in result.lower() and 'diagnostic' in result.lower()),result[-1000:]
    after=str(D.call_method('Read',(driver.get_path_name(),'EventGraph',False)).dsl)
    (scratch/'after17n.dsl').write_text(after,'utf8')
    renderer['loader']('car17i/sync17i.py')['validate'](after)
    renderer['loader']('kit17n/patch.py')['validate'](after)
    for token in ('SetPosition','PlayAnimation','SetPlayRate','SetAnimInstanceClass','SetHiddenInGame','SetBlendSpacePosition','PrintString','SetActorLocation','AttachToComponent','/Game/Motion17/','A17_LockerN','A17_GloveRoundN','A17_GloveRopesN','A17_GlovePartnerN'):
        assert after.count(token)==updated.count(token),(token,updated.count(token),after.count(token))
    for token in ('A17_LockerN','A17_GloveRoundN','A17_GloveRopesN','A17_GlovePartnerN','17N.Kit.Street','17N.Kit.Boxing'):
        assert token in after,token
    report('Graph verified',len(after))
    return updated
updated=attempt('graph',graph)
assert E.save_loaded_asset(driver,False)
assert u.EditorLoadingAndSavingUtils.save_map(world,'/Game/Street/Block')
src.write_text(updated,encoding='utf8',newline='\n')
report('SAVED',hashlib.sha256(src.read_bytes()).hexdigest())
log.close()
