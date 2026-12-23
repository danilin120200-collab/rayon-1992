def loadunit(name,stop=None):
    f=src/(name+'.py')
    if not f.exists():f=scratch/(name+'.py')
    code=f.read_text(encoding="utf-8-sig")
    if stop:code=code[:code.index(stop)]
    exec(compile(code,str(f),'exec'),globals())
loadunit('context_ue')
w=u.EditorLoadingAndSavingUtils.load_map('/Game/Street/Block')
print('Map loaded',w, len(actors.get_all_level_actors()))
assert len(actors.get_all_level_actors())>160
loadunit('logic_ue','def gameplay()')
loadunit('materials_ue','mats={}')
mats={k:E.load_asset('/Game/Surface/M_'+k) for k in data['materials']}
loadunit('meshes_ue','meshes={}')
meshes={}
for a in actors.get_all_level_actors():
    if isinstance(a,u.StaticMeshActor):
        k=a.get_actor_label().split('_')[0]
        if k in data['meshes']:meshes[k]=a.static_mesh_component.static_mesh
print('mesh count',len(meshes))
loadunit('change','\nnewmaterials()')
loadunit('block_ue','def make_scene():')
loadunit('cast_ue')
print('Ready', hud, player, mode)
