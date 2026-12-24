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
log=(scratch/'polish17q.log').open('w',encoding='utf8',buffering=1)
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
            retry=scratch/('retry17q-'+name+'-'+str(i)+'.flag')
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
    md=runpy.run_path(str(scratch/(name+'.py')),run_name='art17q')
    return md[fn](*args)
for module in ['plant17q','vaz17q','people17q','yard17q']:
    attempt(module,lambda:invoke(module+'/editor','run'))
report('ART READY')
def compile_both():
    unit17('install17q.py',globals().copy())
until=time.monotonic()+1200
flag=scratch/'graph17q.ready'
while not flag.is_file() and time.monotonic()<until:time.sleep(2.)
assert flag.exists()
attempt('graph',compile_both)
log.close()
