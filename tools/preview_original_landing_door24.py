"""Calibrated Unreal QA for the isolated original door kit; absolutely no level saves."""
import math,os,time,traceback
import unreal as u
E=u.EditorLevelLibrary
DIR='/Game/Rayon1992/Props/LandingDoor24/'
PBR='/Game/Rayon1992/Materials/StairwellPBR/'
OUT=os.environ['RAYON_DOOR24_PREVIEW']
ORIGIN=(10000.,0.,6000.)
MESHES=('SM_Door24_Frame','SM_Door24_Leaf_HingePivot','SM_Door24_LeverPlateAndPeephole','SM_Door24_LockAndLens','SM_Door24_Hinges_LeafSide')
VIEWS=(('01-door-closed',(9625,53,6148),(10000,46,6103),65,0),
       ('02-handle-and-insets',(9840,143,6155),(10000,74,6112),57,0),
       ('03-leaf-pivot-25deg',(9700,105,6140),(9990,46,6103),68,25))

def v(p):return u.Vector(*p)
def aim(a,b):
    x,y,z=(b[i]-a[i] for i in range(3))
    return u.Rotator(0,math.degrees(math.atan2(z,math.hypot(x,y))),math.degrees(math.atan2(y,x)))
def box(mesh,p,scale=(1,1,1),mat=None):
    a=E.spawn_actor_from_class(u.StaticMeshActor,v(p),u.Rotator(),True)
    a.set_actor_scale3d(v(scale))
    c=a.static_mesh_component;c.set_static_mesh(mesh);c.set_collision_profile_name('NoCollision')
    c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    if mat:c.set_material(0,mat)
    return a
def light(world,p,lm):
    a=E.spawn_actor_from_class(u.PointLight,v(p),u.Rotator(),True)
    c=a.get_component_by_class(u.PointLightComponent)
    c.set_editor_property('intensity_units',u.LightUnits.LUMENS)
    c.set_editor_property('attenuation_radius',800.0)
    c.set_intensity(lm)
def run():
    world=E.get_editor_world()
    meshes=[u.load_asset(DIR+name) for name in MESHES];assert all(meshes)
    arts=[box(m,ORIGIN) for m in meshes]
    cube=u.load_asset('/Engine/BasicShapes/Cube.Cube')
    wall=u.load_asset(PBR+'M_UpperWallPlaster')
    floor=u.load_asset(PBR+'M_WornStairConcrete')
    box(cube,(10001,-52,6114),(.18,.90,2.29),wall)
    box(cube,(10001,142.5,6114),(.18,.89,2.29),wall)
    box(cube,(10001,45.5,6225),(.18,1.05,.26),wall)
    box(cube,(9972,44,5998),(4.1,3.8,.04),floor)
    light(world,(9830,148,6210),590.0)
    light(world,(9725,-48,6085),210.0)
    # Back light reveals silhouette if the leaf swings and doesn't mimic gameplay lighting.
    light(world,(10083,55,6174),150.0)
    if os.environ.get('RAYON_DOOR24_PREVIEW_VALIDATE')=='1':
        for a in arts[1:]:
            a.set_actor_rotation(u.Rotator(0,0,25),True)
            assert abs(a.get_actor_location().x-ORIGIN[0])<.01 and abs(a.get_actor_location().y-ORIGIN[1])<.01
        u.log('RAYON_DOOR24_PREVIEW_DRY_OK')
        u.SystemLibrary.execute_console_command(world,'QUIT_EDITOR')
        return
    a=E.spawn_actor_from_class(u.SceneCapture2D,v(VIEWS[0][1]),aim(VIEWS[0][1],VIEWS[0][2]),True)
    c=a.get_component_by_class(u.SceneCaptureComponent2D)
    c.set_editor_property('capture_every_frame',False);c.set_editor_property('capture_on_movement',False)
    c.set_editor_property('always_persist_rendering_state',True)
    c.set_editor_property('capture_source',u.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    pp=u.PostProcessSettings()
    for k,value in dict(override_auto_exposure_method=True,auto_exposure_method=u.AutoExposureMethod.AEM_MANUAL,
        override_auto_exposure_apply_physical_camera_exposure=True,auto_exposure_apply_physical_camera_exposure=False,
        override_auto_exposure_bias=True,auto_exposure_bias=-1.05,override_bloom_intensity=True,bloom_intensity=0.).items():
        pp.set_editor_property(k,value)
    c.set_editor_property('post_process_settings',pp);c.set_editor_property('post_process_blend_weight',1.0)
    rt=u.RenderingLibrary.create_render_target2d(world,1344,756,u.TextureRenderTargetFormat.RTF_RGBA8)
    rt.set_editor_property('target_gamma',2.2);c.set_editor_property('texture_target',rt)
    os.makedirs(OUT,exist_ok=True)
    data={'i':0,'when':time.monotonic()+14.0}
    def tick(_):
        if time.monotonic()<data['when']:return
        try:
            name,p,q,fov,yaw=VIEWS[data['i']]
            for art in arts[1:]:
                art.set_actor_rotation(u.Rotator(0,0,yaw),True)
                assert abs(art.get_actor_location().x-ORIGIN[0])<.01 and abs(art.get_actor_location().y-ORIGIN[1])<.01
            a.set_actor_location(v(p),False,True);a.set_actor_rotation(aim(p,q),True)
            c.set_editor_property('fov_angle',fov)
            c.capture_scene();c.capture_scene()
            u.RenderingLibrary.export_render_target(world,rt,OUT,name+'.png')
            assert os.stat(os.path.join(OUT,name+'.png')).st_size>10000,name
            u.log('RAYON_DOOR24_PREVIEW_FRAME '+name)
            data['i']+=1;data['when']=time.monotonic()+1.2
            if data['i']==len(VIEWS):
                u.log('RAYON_DOOR24_PREVIEW_PASS')
                u.unregister_slate_post_tick_callback(data['cb'])
                u.SystemLibrary.execute_console_command(world,'QUIT_EDITOR')
        except Exception:
            u.log_error(traceback.format_exc());u.unregister_slate_post_tick_callback(data['cb'])
            u.SystemLibrary.execute_console_command(world,'QUIT_EDITOR')
    data['cb']=u.register_slate_post_tick_callback(tick)
run()
