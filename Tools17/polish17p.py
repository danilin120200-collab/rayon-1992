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
log=(scratch/'polish17p.log').open('w',encoding='utf8',buffering=1)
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
            retry=scratch/('retry17p-'+name+'-'+str(i)+'.flag')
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
initial=(scratch/'baseline17p/YardDriver17.dsl').read_text('utf-8-sig')

sys.path.insert(0,str(scratch))
assert src.read_text('utf-8-sig')==initial or (scratch/'combined17p2.dsl').exists()
def task():
    unit17('install17p2.py',globals().copy())
attempt('apply',task)
log.close()
