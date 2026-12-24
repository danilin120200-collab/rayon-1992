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
log=(scratch/'polish17r.log').open('w',encoding='utf8',buffering=1)
def report(*args):print(*args,file=log,flush=True)
def unit17(path,ns=None):
    f=scratch/path
    env={'__name__':'editor_unit','__file__':str(f),'scratch':scratch,'u':u,'E':E,'B':B,'print':report}
    if ns:env.update(ns)
    exec(compile(f.read_text('utf-8-sig'),str(f),'exec'),env)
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
            retry=scratch/('retry17r-'+name+'-'+str(i)+'.flag')
            report('Waiting up to 600s for',retry.name)
            until=time.monotonic()+600
            while not retry.is_file() and time.monotonic()<until:time.sleep(2.)
            if not retry.is_file() or i==4:raise
            retry.unlink()
report('Opening',project)
world=u.EditorLoadingAndSavingUtils.load_map('/Game/Street/Block')
assert world and world.get_path_name()=='/Game/Street/Block.Block'
report('Loaded Block')
driver=E.load_asset('/Game/Logic/BP_YardDriver17')
hud=E.load_asset('/Game/Logic/BP_BlockHUD')
sys.path.insert(0,str(scratch))
def invoke(name,fn,*args):
    md=runpy.run_path(str(scratch/(name+'.py')),run_name='art17r')
    return md[fn](*args)

actors=u.get_editor_subsystem(u.EditorActorSubsystem)
by={a.get_actor_label():a for a in actors.get_all_level_actors()}
report('ACTORS',len(by))
def probe():
    with (scratch/'inspect17r.txt').open('w',encoding='utf8') as fp:
        for label,a in by.items():
            tags=[str(t) for t in a.get_editor_property('tags')]
            if ('Denis' in tags or any('MH17.' in t for t in tags) or isinstance(a,u.SpotLight) or any(t.endswith(('L14','R14')) for t in tags) or 'FlatDoor' in label):
                print(label,a.get_class().get_name(),tags,a.get_actor_location(),file=fp)
                for c in a.get_components_by_class(u.LightComponent):
                    print(c.get_name(),[(k,str(c.get_editor_property(k))) for k in ('intensity','cast_shadows','cast_dynamic_shadows','mobility')],file=fp)
        print([i for i in dir(B) if 'variable' in i or 'rename' in i],file=fp)
        print([i for i in dir(u.StaticMeshComponent) if 'shadow' in i or 'stream' in i],file=fp)
        print([i for i in dir(u.Texture2D) if 'size' in i or 'stream' in i],file=fp)
try:probe()
except Exception:report(traceback.format_exc())
def waitstage(name):
    until=time.monotonic()+2500
    sig=scratch/(name+'17r.ready')
    report('WAIT',name)
    while not sig.exists():
        if time.monotonic()>until:raise RuntimeError('No stage '+name)
        time.sleep(2.)
    attempt(name,lambda:unit17(name+'17r.py',globals().copy()))
for stage in ('world','cast','graph'):waitstage(stage)
report('COMPLETE')
log.close()
