"""UE 5.9 builder unit. Make a production actor without a dependency on the Creator pawn.

The body owns the motion player. The independent stock face graph copies its attached
parent and still runs RigLogic. Clothes share the exact body pose buffer. Groom geometry
is made of cards, with each binding targeting the face mesh.
"""
def victor17_draw_clothes(comp,role):
    assigned={}
    for i,slot in enumerate(comp.get_skinned_asset().materials):
        src=slot.material_interface
        if not src: continue
        kind=src.get_name().rsplit('_',1)[-1]
        if kind not in ('Shirt','Short'): continue
        mi=E.load_asset('/Game/Cast/Wardrobe17/MI_17_'+role+'_'+kind)
        assert mi,(role,kind)
        comp.set_material(i,mi)
        assert comp.get_material(i)==mi,(role,kind,i)
        assigned[i]=mi.get_name()
    assert len(set(assigned.values()))==2,assigned
    return assigned

def victor17_check(actor):
    parts={}
    for c in actor.get_components_by_class(u.SceneComponent):
        for tag in list(c.get_editor_property('component_tags')):
            name=str(tag)
            if name in ('Body17','Outfit17','Face17','Hair17','Brows17','Stache17','Goatee17'):
                assert name not in parts,name
                parts[name]=c
    assert len(parts)==7,list(parts)
    for name,c in parts.items():
        parent=c.get_attach_parent()
        if name!='Body17':
            expect=parts['Body17' if name in ('Face17','Outfit17') else 'Face17']
            assert parent==expect,(name,parent,expect)
        if isinstance(c,u.GroomComponent):
            assert c.get_editor_property('groom_asset') and c.get_editor_property('binding_asset'),name
            assert c.get_editor_property('use_cards'),name
        else:
            assert c.get_skinned_asset(),name
            assert c.get_num_bones()>15,(name,c.get_num_bones())
            if name=='Face17':
                assert 'ABP_Face' in str(c.get_editor_property('anim_class')),c.get_editor_property('anim_class')
        assert c.get_num_materials() and all(c.get_material(i) for i in range(c.get_num_materials())),name
        assert all('LiveLink' not in str(c.get_material(i)) for i in range(c.get_num_materials()))
    print('Victor17 assembled',actor.get_name(),[(k,v.get_num_materials()) for k,v in parts.items()])
    return parts

def victor17_make():
    from pathlib import Path
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).parent.name.lower()=='lab17'
    base='/Game/MetaHumans/VictorEpic132/'
    path='/Game/Logic/BP_MH17'
    ss=u.get_engine_subsystem(u.SubobjectDataSubsystem)
    lib=u.SubobjectDataBlueprintFunctionLibrary
    bp=E.load_asset(path) if E.does_asset_exist(path) else B.create_blueprint_asset_with_parent(path,u.Actor)
    assert bp and bp.get_path_name()==path+'.BP_MH17'
    bp.modify()
    def tree():
        return list(ss.k2_gather_subobject_data_for_blueprint(bp))
    def data(handle):
        return lib.get_data(handle)
    def obj(handle):
        return lib.get_object_for_blueprint(data(handle),bp)
    def find(name):
        return next((h for h in tree()[1:] if str(lib.get_variable_name(data(h)))==name),None)
    def make(name,typ,parent):
        h=find(name)
        if h is None:
            owner=find(parent) if parent else tree()[0]
            assert owner,(name,parent)
            h,reason=ss.add_new_subobject(u.AddNewSubobjectParams(parent_handle=owner,new_class=typ,blueprint_context=bp))
            assert obj(h),(name,str(reason))
            ok=ss.rename_subobject(h,u.Text(name))
            assert ok or str(lib.get_variable_name(data(h)))==name,(name,str(reason),ok)
            h=find(name)
        assert h is not None, name
        c=obj(h)
        assert isinstance(c,typ),(name,type(c))
        c.modify()
        c.set_mobility(u.ComponentMobility.MOVABLE)
        c.set_collision_profile_name('NoCollision')
        c.set_editor_property('component_tags',[u.Name(name)])
        c.set_editor_property('relative_location',u.Vector(0,0,0))
        c.set_editor_property('relative_rotation',u.Rotator())
        c.set_editor_property('relative_scale3d',u.Vector(1,1,1))
        c.set_editor_property('cast_shadow',True)
        print('Victor17 component',name,c.get_name(),'parent target',parent)
        return c
    def load(s):
        asset=E.load_asset(base+s)
        assert asset,base+s
        return asset
    for name,ref in [('Body17','Body/SKM_VictorEpic132_BodyMesh'),
                     ('Face17','Face/SKM_VictorEpic132_FaceMesh'),
                     ('Outfit17','Clothing/VictorEpic132_Outfits')]:
        c=make(name,u.SkeletalMeshComponent,None if name=='Body17' else 'Body17')
        mesh=load(ref)
        c.set_skinned_asset_and_update(mesh,True)
        assert c.get_skinned_asset()==mesh
        c.set_editor_property('per_bone_motion_blur',False)
        # Victor is already assembled for the optimized game tier. Keep its top
        # cooked LOD on these two key characters to prevent facial seam flicker.
        c.set_editor_property('forced_lod_model',1)
        if name=='Face17':
            face=E.load_blueprint_class('/Game/MetaHumans/Common/Face/ABP_Face')
            assert face
            c.set_editor_property('animation_mode',u.AnimationMode.ANIMATION_BLUEPRINT)
            c.set_editor_property('anim_class',face)
        elif name=='Body17':
            c.set_editor_property('animation_mode',u.AnimationMode.ANIMATION_SINGLE_NODE)
            idle='/Game/Motion17/A17_Idle'
            if E.does_asset_exist(idle):
                one=c.get_editor_property('animation_data')
                one.set_editor_property('anim_to_play',E.load_asset(idle))
                one.set_editor_property('saved_looping',True)
                one.set_editor_property('saved_playing',True)
                c.set_editor_property('animation_data',one)
        else:
            slots=victor17_draw_clothes(c,'Hero')
            print('Victor17 default outfit',slots)
    hair='Grooms/'
    for name,model in [('Hair17','Hair_S_BrushCut'),('Brows17','Eyebrows_M_Dense'),
                       ('Stache17','Mustache_M_Curly'),('Goatee17','Goatee_M_Soulpatch')]:
        c=make(name,u.GroomComponent,'Face17')
        asset=load(hair+('GroomAsset_0' if name=='Hair17' else model))
        binding=load(hair+(model if name=='Hair17' else model+'_Binding'))
        c.set_editor_property('groom_asset',asset)
        c.set_editor_property('binding_asset',binding)
        c.set_editor_property('use_cards',True)
        overrides=[]
        keys=['Hair','Facial_Hair' if name in ('Brows17','Stache17') else 'Hair_Cards']
        if name!='Brows17':keys.append('Hair_Helmet')
        for i,key in enumerate(keys):
            target=load(hair+'MI_WI_'+model+'_'+key)
            c.set_material(i,target)
            overrides.append(target.get_name())
        print('Victor17 groom',name,c.get_num_materials(),overrides)
    B.compile_blueprint(bp)
    graph="""(event `self.ReceiveBeginPlay`
        (`SkinnedMeshComponent.SetLeaderPoseComponent` (`self.Outfit17`) (`self.Body17`) true false))"""
    answer=D.call_method('Write',(bp.get_path_name(),graph,'EventGraph'))
    print('Victor17 graph',str(answer)[:1000])
    B.compile_blueprint(bp)
    canon=D.call_method('Read',(bp.get_path_name(),'EventGraph',False)).dsl
    assert 'SetLeaderPoseComponent' in canon and 'Body17' in canon and 'Outfit17' in canon,canon[:650]
    editor=u.get_editor_subsystem(u.EditorActorSubsystem)
    temp=editor.spawn_actor_from_class(B.generated_class(bp),u.Vector(0,0,-2000),u.Rotator(),True)
    assert temp
    try:
        parts=victor17_check(temp)
        for k in ('Body17','Face17','Outfit17'):
            c=parts[k]
            print('Victor17 reference',k,c.get_num_bones(),[(b,str(c.get_socket_location(b)-c.get_world_location())) for b in ('head','pelvis','foot_l','ball_l') if c.get_bone_index(b)>=0])
    finally:
        editor.destroy_actor(temp)
    save(bp)
    print('Victor17 saved',bp.get_path_name())
    return bp
victor17_bp=victor17_make()
