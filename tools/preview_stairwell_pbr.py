"""Transient Unreal swatch test in the existing stairwell. Never saves the project map."""
import math
import os
import time
import traceback
import unreal as u

MATERIALS = {
    'M_StairwellPaint': 'M_LandingOilPaint',
    'M_StairwellConcrete': 'M_WornStairConcrete',
    'M_StairwellPlaster': 'M_UpperWallPlaster',
}
ROOT = '/Game/Rayon1992/Materials/StairwellPBR/'
OUT = os.environ['RAYON_PBR_PREVIEW']
MAP = '/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox'
VIEWS = [
    ('01-Landing-Textured', (585,117,280), (690,109,252), 72),
    ('02-Stair-Close-Textured', (160,162,444), (175,289,477), 68),
    ('03-Material-Swatches', (9420,0,6040), (10000,0,6000), 57),
]

def aim(a,b):
    x,y,z = (b[i]-a[i] for i in range(3))
    return u.Rotator(0, math.degrees(math.atan2(z, math.hypot(x,y))), math.degrees(math.atan2(y,x)))

def run():
    assert u.EditorLevelLibrary.load_level(MAP)
    world = u.EditorLevelLibrary.get_editor_world()
    mats = {k:u.load_asset(ROOT+v) for k,v in MATERIALS.items()}
    assert all(mats.values()), 'Material load missing'
    count = {k:0 for k in mats}
    for actor in u.EditorLevelLibrary.get_all_level_actors():
        for comp in actor.get_components_by_class(u.StaticMeshComponent):
            for i in range(comp.get_num_materials()):
                mat = comp.get_material(i)
                key = mat.get_name() if mat else ''
                if key in mats:
                    comp.set_material(i,mats[key])
                    count[key] += 1
    assert min(count.values()) > 0, 'No mapped slots: ' + str(count)
    u.log('RAYON_PBR_TEMPORARY_SLOTS ' + str(count))
    # Equal-scale panels isolated above the existing level, not saved.
    cube = u.load_asset('/Engine/BasicShapes/Cube.Cube')
    for i, key in enumerate(('M_StairwellPaint', 'M_StairwellPlaster', 'M_StairwellConcrete')):
        actor = u.EditorLevelLibrary.spawn_actor_from_class(u.StaticMeshActor, u.Vector(10000, 190*(i-1), 6000), u.Rotator(), True)
        actor.set_actor_scale3d(u.Vector(.14,1.76,2.52))
        comp = actor.get_component_by_class(u.StaticMeshComponent)
        comp.set_static_mesh(cube)
        comp.set_material(0,mats[key])
    light = u.EditorLevelLibrary.spawn_actor_from_class(u.PointLight, u.Vector(9750,-180,6180), u.Rotator(), True)
    lc = light.get_component_by_class(u.PointLightComponent)
    lc.set_editor_property('attenuation_radius',1100.0)
    lc.set_editor_property('intensity_units',u.LightUnits.LUMENS)
    lc.set_intensity(560.0)
    light2 = u.EditorLevelLibrary.spawn_actor_from_class(u.PointLight, u.Vector(9730,260,5950), u.Rotator(), True)
    lc2 = light2.get_component_by_class(u.PointLightComponent)
    lc2.set_editor_property('attenuation_radius',1100.0)
    lc2.set_editor_property('intensity_units',u.LightUnits.LUMENS)
    lc2.set_intensity(240.0)
    camera = u.EditorLevelLibrary.spawn_actor_from_class(u.SceneCapture2D, u.Vector(*VIEWS[0][1]), aim(VIEWS[0][1], VIEWS[0][2]), True)
    sc = camera.get_component_by_class(u.SceneCaptureComponent2D)
    sc.set_editor_property('capture_every_frame', False)
    sc.set_editor_property('capture_on_movement', False)
    sc.set_editor_property('always_persist_rendering_state', True)
    sc.set_editor_property('capture_source', u.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    rt = u.RenderingLibrary.create_render_target2d(world, 1120,700,u.TextureRenderTargetFormat.RTF_RGBA8)
    rt.set_editor_property('target_gamma',2.2)
    sc.set_editor_property('texture_target',rt)
    os.makedirs(OUT,exist_ok=True)
    data = {'index':0,'ready':time.monotonic()+26.0}
    def tick(_):
        if time.monotonic() < data['ready']: return
        try:
            name,p,q,fov = VIEWS[data['index']]
            camera.set_actor_location(u.Vector(*p),False,True)
            camera.set_actor_rotation(aim(p,q),True)
            sc.set_editor_property('fov_angle', fov)
            if data['index'] == 2:
                settings = u.PostProcessSettings()
                for key,val in {
                    'override_auto_exposure_method':True,'auto_exposure_method':u.AutoExposureMethod.AEM_MANUAL,
                    'override_auto_exposure_apply_physical_camera_exposure':True,'auto_exposure_apply_physical_camera_exposure':False,
                    'override_auto_exposure_bias':True,'auto_exposure_bias':-1.6,
                    'override_bloom_intensity':True,'bloom_intensity':0.0}.items():
                    settings.set_editor_property(key,val)
                sc.set_editor_property('post_process_settings',settings)
                sc.set_editor_property('post_process_blend_weight',1.0)
            sc.capture_scene()
            sc.capture_scene()
            u.RenderingLibrary.export_render_target(world,rt,OUT,name+'.png')
            assert os.stat(os.path.join(OUT,name+'.png')).st_size > 6000, 'Unexpected blank capture'
            data['index']+=1
            if data['index']==len(VIEWS):
                u.log('RAYON_PBR_RENDER_PASS')
                u.unregister_slate_post_tick_callback(data['cb'])
                u.SystemLibrary.execute_console_command(world,'QUIT_EDITOR')
            else:
                data['ready']=time.monotonic()+1.0
        except Exception:
            u.log_error(traceback.format_exc())
            u.unregister_slate_post_tick_callback(data['cb'])
            u.SystemLibrary.execute_console_command(world,'QUIT_EDITOR')
    data['cb']=u.register_slate_post_tick_callback(tick)

run()
