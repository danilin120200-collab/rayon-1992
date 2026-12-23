r"""Rebuild the eight Game Animation Sample clips in a NEW isolated editor project.

Keep Calibration17.json, rig.py, bake17.py and source17.py beside this file.
Run with a standalone Python 3 interpreter, for example on the authoring machine:
    python RebakeGasp17.py --check
    python RebakeGasp17.py --out C:\workspace\Motion17Fresh
Options --sample and --rayon take either a .uproject file or its parent folder.
--editor accepts an UnrealEditor-Cmd.exe from the same UE 5.9 installation.
Without --sample, the installed project is preferred, followed by Epic's unpacked
5.9 data directory. No temporary download file names or listing IDs are used.
Only the new output directory is written. The caller integrates Content/Motion17.
"""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess
here=Path(__file__).resolve().parent
def project(path):
    path=Path(path).expanduser().resolve()
    return path.parent if path.suffix=='.uproject' else path
def asset(pkg):
    if not pkg.startswith('/Game/') or '..' in pkg or '\\' in pkg or ':' in pkg:
        raise ValueError(pkg)
    return Path('Content')/(pkg[6:]+'.uasset')
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def load():
    return json.loads((here/'Calibration17.json').read_text(encoding='utf8'))
def run(args):
    record=load()
    clips={k[9:]:v for k,v in record['clips'].items() if k.startswith('A17_Gasp_')}
    assert len(clips)==8 and {'Idle','Walk','Run'}<=clips.keys()
    paths={k:info['source'] for k,info in clips.items()}
    files={asset(info['source']):info['sourceSHA256'] for info in clips.values()}
    files[asset(record['sourceSkeleton'])]=record['sourceSkeletonSHA256']
    candidates=[project(args.sample)] if args.sample else [
        Path.home()/'Documents/Unreal Projects/GameAnimationSample',
        Path(os.getenv('PROGRAMDATA','C:/ProgramData'))/'Epic/EpicGamesLauncher/VaultCache/GameAnimationSample_5.9/data']
    sample=next((x for x in candidates if all((x/f).is_file() for f in files)),None)
    if not sample:raise FileNotFoundError('Provide a complete Game Animation Sample 5.9 project with --sample.')
    for f,sha in files.items():
        if digest(sample/f)!=sha:raise ValueError('Different source revision: '+str(sample/f))
    target=project(args.rayon)
    for f in [asset(record['targetSkeleton']),asset(record['targetMesh'])]:
        if not (target/f).is_file():raise FileNotFoundError(target/f)
    scripts=('rig.py','source17.py','bake17.py')
    for f in scripts:compile((here/f).read_text(encoding='utf8'),str(here/f),'exec')
    editor=Path(args.editor).resolve()
    if not editor.is_file():raise FileNotFoundError(editor)
    print('Verified eight clips, source skeleton, target mesh and scripts.',sample)
    if args.check:return
    if not args.out:raise ValueError('Choose a new project directory using --out.')
    work=Path(args.out).resolve()
    if any(d==work or d in work.parents for d in [sample,target,editor.parents[2]]):
        raise ValueError('Output must be outside the original projects and engine.')
    work.mkdir(parents=True,exist_ok=False)
    for d in ('Config','Temp','Cache','Saved/Worker'):(work/d).mkdir(parents=True)
    for f in files:
        (work/f).parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(sample/f,work/f)
        if digest(work/f)!=files[f]:raise OSError(str(f))
    shutil.copytree(target/'Content/MetaHumans',work/'Content/MetaHumans')
    for s in scripts:shutil.copyfile(here/s,work/s)
    (work/'staged17.json').write_text(json.dumps(paths),encoding='utf8')
    (work/'jobs17.json').write_text('[]',encoding='utf8')
    proj=work/'Motion17.uproject'
    proj.write_text(json.dumps({'FileVersion':3,'EngineAssociation':'5.9','Category':'Games','Plugins':[
        dict(Name=k,Enabled=True,TargetAllowList=['Editor']) for k in ('PythonScriptPlugin','MetaHumanCharacter','EditorScriptingUtilities')]}),encoding='utf8')
    rebuild=work/'rebuild.py'
    rebuild.write_text(ENTRY,encoding='utf8')
    env=dict(os.environ)
    env.update({'UE-LocalDataCachePath':str(work/'Cache'),'UE-SharedDataCachePath':'None',
                'UE-CloudDataCachePath':'None','UE_DISABLE_AUTOSDK':'1','TMP':str(work/'Temp'),
                'TEMP':str(work/'Temp'),'DOTNET_CLI_HOME':str(work/'Temp')})
    cmd=[str(editor),str(proj),'-run=pythonscript','-script='+str(rebuild),'-userdir='+str(work/'Saved/Worker'),
         '-DDC=(Local)','-LocalDataCachePath='+str(work/'Cache'),'-abslog='+str(work/'rebuild.log'),
         '-NoAssetRegistryCache','-unattended','-NoShaderCompile','-NoSound','-nosplash','-nop4','-NoLiveCoding',
         '-NullRHI','-NoCrashDialog','-NoCrashReportClient','-NoAutoSDK','-NoZenAutoLaunch','-NoPythonPipInstall',
         '-NoUba','-NoSteam','-stdout','-fullstdoutlogoutput']
    with (work/'rebuild.stdout').open('wb') as log:
        subprocess.run(cmd,cwd=editor.parent,env=env,stdout=log,stderr=subprocess.STDOUT,check=True,
                       creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    for k in paths:
        f=work/'Content/Motion17'/('A17_Gasp_'+k+'.uasset')
        if not f.is_file() or record['targetSkeleton'].encode() not in f.read_bytes():
            raise RuntimeError('Missing target asset '+str(f))
    print('Rebuilt all eight target clips.',work/'Content/Motion17')
ENTRY="""
from pathlib import Path
import json,sys,unreal as u
w=Path(__file__).resolve().parent
sys.path.insert(0,str(w))
model=u.EditorAssetLibrary.load_asset('/Game/MetaHumans/VictorEpic132/Body/SKM_VictorEpic132_BodyMesh')
mod=u.SkeletonModifier()
assert mod.set_skeletal_mesh(model)
ref=model.get_editor_property('skeleton').get_reference_pose()
bones=list(map(str,mod.get_all_bone_names()))
def vector(t):
    p,q,s=t.translation,t.rotation,t.scale3d
    return [p.x,p.y,p.z,q.x,q.y,q.z,q.w,s.x,s.y,s.z]
rig=dict(bones=bones,parents={b:str(mod.get_parent_name(b)) for b in bones},
         mesh={b:vector(mod.get_bone_transform(b)) for b in bones},
         skeleton={b:vector(ref.get_bone_pose(b)) for b in bones})
(w/'rig17.json').write_text(json.dumps(rig),encoding='utf8')
import bake17
"""
if __name__=='__main__':
    p=argparse.ArgumentParser(description='Rebuild just the eight GASP body clips into a fresh output project.')
    p.add_argument('--check',action='store_true',help='Only check inputs. No Unreal invocation or writes.')
    p.add_argument('--sample')
    p.add_argument('--rayon',default=str(here.parents[1]/'lab17/Rayon1992'))
    p.add_argument('--editor',default=str(here.parent/'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'))
    p.add_argument('--out')
    run(p.parse_args())
