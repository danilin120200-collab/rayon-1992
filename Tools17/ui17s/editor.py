"""Invoked only by build.py in an isolated project, under UE's Python."""
from pathlib import Path
import os
import json
import sys
import hashlib
import unreal as u

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import hud
import nav_places
import qa_audio

project=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
if project!=Path(os.environ['RAYON17S_PROJECT']).resolve() or (project/'.git').exists():
    raise RuntimeError("The active project is not the selected build copy")
if (project/'Content/UI17S').exists() or not (project/'Source/Rayon1992/RayonGameInstance.cpp').is_file():
    raise RuntimeError("Expected a fresh isolated copy")
profile=os.environ['RAYON17S_PROFILE']
src=(project/'SourceArt/Block16.dsl').read_text('utf-8-sig')
source=hud.make(src,profile)
U='/Game/UI17S'
E=u.EditorAssetLibrary
B=u.BlueprintEditorLibrary
T=u.AssetToolsHelpers.get_asset_tools()
D=u.get_default_object(u.load_class(None,'/Script/BlueprintToolsets.BlueprintDslToolset'))

def require(test,msg):
    if not test:raise RuntimeError(msg)
    return test

def write(obj):
    require(E.save_loaded_asset(obj,False),'Save failed for '+obj.get_path_name())

def import_media(path,kind):
    task=u.AssetImportTask()
    for key,value in dict(filename=str(path),destination_path=U,automated=True,save=False,replace_existing=False).items():
        task.set_editor_property(key,value)
    T.import_asset_tasks([task])
    item=E.load_asset(U+'/'+path.stem)
    require(isinstance(item,kind),'Could not import '+str(path))
    return item

report={'profile':profile,'source_sha256':hud.BASE,'verified':False}
result=project/'ui17s.checked.json'
require(not result.exists(),'Stale result')
world=u.EditorLoadingAndSavingUtils.load_map('/Game/Street/Block')
require(world and world.get_path_name()=='/Game/Street/Block.Block','Wrong map')
index=None
if os.environ.get('RAYON17S_INDEX')=='1':
    from startup_index import bake_index
    source,index=bake_index(source,u,world)
bp=require(E.load_asset('/Game/Logic/BP_BlockHUD'),'Missing HUD')
require(E.load_asset('/Game/Surface/Maps/NavPlan15'),'Missing game map')
for typ,names in hud.FIELDS.items():
    for field in names:
        require(B.add_member_variable(bp,field,B.get_basic_type_by_name(typ)),field)
B.compile_blueprint(bp)
receipt=str(D.call_method('Write',(bp.get_path_name(),source,'EventGraph')))
(project/'17S.import.txt').write_text(receipt,'utf8')
require('entry_fallbacks: 0' in receipt and not ('error' in receipt.lower() and 'diagnostic' in receipt.lower()),receipt[-1000:])
B.compile_blueprint(bp)
after=str(D.call_method('Read',(bp.get_path_name(),'EventGraph',False)).dsl)
for marker in ('ReceiveDrawHUD','World15.Visible','17S.Boot.Begin','Nav.Resume','Slot14.Saved.',
               'SetActorLocation','GetAllActorsWithTag','SaveGameToSlot','LoadGameFromSlot','SetGamePaused',
               'PlaySound2D','SpawnSound2D','DrawTexture','ExecuteConsoleCommand','Delay','PrintString',
               '17R.Side.Transfer','17R.Gate.BumperCm','Way.Arrived',
               *(item for fields in hud.FIELDS.values() for item in fields)):
    require(source.count(marker)>0 and source.count(marker)==after.count(marker),
            f'Graph change {marker}: {source.count(marker)} to {after.count(marker)}')
require('r.PostProcessAAQuality' not in after,'Old AA command')
report['delay_nodes']=after.count('KismetSystemLibrary.Delay')
report['cooked_graph_sha256']=hashlib.sha256(after.encode()).hexdigest()
report['places']=nav_places.find_places(u.get_editor_subsystem(u.EditorActorSubsystem))
# Keep location data in the map that owns it. The labels are never painted into a texture.
for i,(east,south,title,icon) in enumerate(report['places']):
    a=u.get_editor_subsystem(u.EditorActorSubsystem).spawn_actor_from_class(
        u.TargetPoint.static_class(),u.Vector(-south,east,100.),u.Rotator())
    require(a,'Could not attach a map point')
    a.set_actor_label('UI17S_POI_'+str(i))
    a.set_editor_property('tags',['UI17S.POI','UI17S.Icon.'+str(icon)])
    a.set_actor_enable_collision(False)
    a.set_actor_tick_enabled(False)
for name in ['Yard','Garages','Ring']:
    image=import_media(HERE/'art'/(name+'.png'),u.Texture2D)
    image.set_editor_property('lod_group',u.TextureGroup.TEXTUREGROUP_UI)
    image.set_editor_property('never_stream',True)
    image.set_editor_property('srgb',True)
    write(image)
# Use the original local audio. No music is synthesized or downloaded.
track=Path(os.environ['RAYON17S_MUSIC'])
require(track.name.lower()=='menu.wav','Select the approved Menu.wav')
theme=import_media(track,u.SoundWave)
theme.set_editor_property('looping',True)
classes={}
for n in ('Music','Radio','Speech','Fx','Ambient'):
    obj=require(T.create_asset('SC_'+n,U,u.SoundClass,u.SoundClassFactory()),n)
    classes[n]=obj
    write(obj)
mix=require(T.create_asset('MX_Menu',U,u.SoundMix,u.SoundMixFactory()),'Missing sound mix')
mix.set_editor_property('duration',-1.)
write(mix)
theme.set_editor_property('sound_class_object',classes['Music'])
write(theme)
for rel in qa_audio.audio_calls(project):
    asset=require(E.load_asset('/Game/'+rel.removesuffix('.uasset')),rel)
    name=asset.get_name()
    bus='Radio' if name=='Radio135' else 'Ambient' if name.startswith(
        ('Street','Room','Leaves','Workshop','VectorMill')) else 'Speech' if name.startswith(('Speech','Voice')) else 'Fx'
    asset.set_editor_property('sound_class_object',classes[bus])
    write(asset)
if index:write(index)
write(bp)
require(u.EditorLoadingAndSavingUtils.save_map(world,'/Game/Street/Block'),'Map failed to save')
report['audio']=qa_audio.check(project)
require(not report['audio']['missing_or_invalid_uasset'],'Missing or invalid local audio assets')
report['verified']=True
result.write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
u.log('17S.Editor.Verified')
