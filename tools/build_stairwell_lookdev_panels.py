"""Generate the temporary two wall-surface samples for the second-floor renderer check."""
import os,tempfile,unreal as u
tmp=tempfile.gettempdir()
d='/Game/Rayon1992/Props/Stairwell/LandingFinish'
at=u.AssetToolsHelpers.get_asset_tools()
for name,height in (('SM_WallSampleLower',124.0),('SM_WallSampleUpper',172.0)):
    path=os.path.join(tmp,name+'.obj')
    with open(path,'w',encoding='ascii') as f:
        f.write('o Sample\n')
        for x,y,z in ((-257.5,0,0),(257.5,0,0),(257.5,0,height),(-257.5,0,height)):
            f.write('v %.4f %.4f %.4f\n'%(x,y,z))
        f.write('vt 0 0\nvt 2.575 0\nvt 2.575 %.5f\nvt 0 %.5f\n'%(height/200,height/200))
        f.write('vn 0 -1 0\nvn 0 1 0\nf 1/1/1 2/2/1 3/3/1\nf 1/1/1 3/3/1 4/4/1\nf 3/3/2 2/2/2 1/1/2\nf 4/4/2 3/3/2 1/1/2\n')
    task=u.AssetImportTask()
    for k,val in dict(filename=path,destination_path=d,destination_name=name,automated=True,replace_existing=True,save=False).items():task.set_editor_property(k,val)
    ui=u.FbxImportUI()
    for k,val in dict(import_mesh=True,import_as_skeletal=False,import_materials=False,import_textures=False).items():ui.set_editor_property(k,val)
    imp=ui.get_editor_property('static_mesh_import_data')
    imp.set_editor_property('auto_generate_collision',False)
    imp.set_editor_property('normal_import_method',u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    task.set_editor_property('options',ui)
    at.import_asset_tasks([task])
    mesh=u.load_asset(d+'/'+name);assert mesh
    bb=mesh.get_bounding_box()
    ext=bb.max-bb.min
    assert abs(ext.x-515)<.5 and abs(ext.z-height)<.5
    assert u.EditorAssetLibrary.save_loaded_asset(mesh,False)
    u.log('RAYON_PBR_PROOF_PANEL_OK '+str(ext))
