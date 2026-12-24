"""Recessed crown roots for the main player's BrushCut. Units are centimetres.

The centre profile follows FaceMesh LOD3 in reference space. Its vertex rows
sit inside the card envelope. The border turns back into the scalp. Bind to
the face rather than the body so animated head rotations follow Face17.
"""
import math

ASSET = '/Game/Courtyard/SM_DenisRoots17P'
MATERIAL = '/Game/Surface/M_DenisRoots17P'
TAG = 'DenisRoots17P'


def geometry():
    # y, z, transverse curvature. Raise central roots 1.8-2.6 mm above skin.
    arc = [(-7.93,180.60,.182),(-7.22,182.89,.165),(-5.94,184.86,.119),
           (-4.14,186.29,.096),(-1.79,187.26,.078),(.50,187.63,.068),
           (2.59,187.65,.070),(4.59,187.32,.074),(6.44,186.82,.094),
           (8.05,186.16,.101),(9.51,185.35,.124),(10.79,184.25,.148)]
    vertices, triangles = [], []
    for i, (y,z,k) in enumerate(arc):
        hi, lo = arc[min(i+1,len(arc)-1)],arc[max(i-1,0)]
        slope = (hi[1]-lo[1])/(hi[0]-lo[0])
        for j in range(13):
            x = (j-6)*.5
            lift = -.34 if i in (0,len(arc)-1) else .247
            inset = z+lift-k*x*x-.34*(x/3)**4
            # Inverse of the Victor head reference transform, to 0.001 cm.
            point = (inset-169.75021, y-1.09240, .106-x)
            n = (1.,-slope,-2*k*x)
            norm = tuple(v/math.sqrt(sum(t*t for t in n)) for v in n)
            vertices.append((point,norm,(j/12.,i/(len(arc)-1.))))
            if i and j:
                a = len(vertices)-1
                triangles.extend(((a-14,a-1,a-13),(a-13,a-1,a)))
    return vertices, triangles


def run(driver):
    import unreal as u
    E, M, B = u.EditorAssetLibrary,u.MaterialEditingLibrary,u.BlueprintEditorLibrary
    assert driver.get_name() == 'BP_YardDriver17'
    assert u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world().get_path_name()=='/Game/Street/Block.Block'
    if 'Roots17P' not in set(map(str,B.list_member_variable_names(driver))):
        assert B.add_member_variable(driver,'Roots17P',B.get_object_reference_type(u.Actor))
    pending=u.find_object(None,MATERIAL+'.M_DenisRoots17P')
    if pending:
        mat=pending
    elif E.does_asset_exist(MATERIAL):
        mat = E.load_asset(MATERIAL)
    else:
        mat = u.AssetToolsHelpers.get_asset_tools().create_asset('M_DenisRoots17P','/Game/Surface',u.Material,u.MaterialFactoryNew())
        assert mat
        mat.set_editor_property('two_sided',True)
        color = M.create_material_expression(mat,u.MaterialExpressionConstant3Vector,-430,0)
        color.set_editor_property('constant',u.LinearColor(.019,.009,.006,1.))
        assert M.connect_material_property(color,'',u.MaterialProperty.MP_BASE_COLOR)
        for i,(prop,v) in enumerate(((u.MaterialProperty.MP_ROUGHNESS,.82),(u.MaterialProperty.MP_SPECULAR,.11))):
            value = M.create_material_expression(mat,u.MaterialExpressionConstant,-430,(i+1)*130)
            value.set_editor_property('r',v)
            assert M.connect_material_property(value,'',prop)
    # Compile shaders during cooking in the Windows target.
    assert E.save_loaded_asset(mat,False)
    if E.does_asset_exist(ASSET):
        mesh = E.load_asset(ASSET)
    else:
        verts,tris = geometry()
        dm=u.DynamicMesh()
        dm.enable_material_i_ds()
        buf=u.GeometryScriptSimpleMeshBuffers()
        buf.vertices=[u.Vector(*v) for v,n,t in verts]
        buf.normals=[u.Vector(*n) for v,n,t in verts]
        buf.uv0=[u.Vector2D(*t) for v,n,t in verts]
        buf.vertex_colors=[u.LinearColor(1.,1.,1.,1.) for v in verts]
        buf.triangles=[u.IntVector(*t) for t in tris]
        dm.append_buffers_to_mesh(buf,0)
        opt=u.GeometryScriptCreateNewStaticMeshAssetOptions()
        opt.enable_recompute_tangents=True
        opt.enable_collision=False
        mesh,ok=u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm,ASSET,opt)
        assert mesh,ok
        mesh.set_editor_property('static_materials',[u.StaticMaterial(material_interface=mat,material_slot_name=u.Name('Roots'))])
        assert E.save_loaded_asset(mesh,False)
    edit=u.get_editor_subsystem(u.EditorActorSubsystem)
    items=[a for a in edit.get_all_level_actors() if a.get_actor_label()==TAG]
    assert len(items)<=1
    actor=items[0] if items else edit.spawn_actor_from_class(u.StaticMeshActor,u.Vector(0,0,-1700),u.Rotator())
    actor.modify()
    actor.set_actor_label(TAG)
    actor.set_editor_property('tags',[u.Name(TAG)])
    actor.set_actor_hidden_in_game(True)
    actor.set_actor_enable_collision(False)
    comp=actor.static_mesh_component
    comp.modify()
    comp.set_mobility(u.ComponentMobility.MOVABLE)
    comp.set_static_mesh(mesh)
    comp.set_collision_profile_name('NoCollision')
    comp.set_cast_shadow(False)
    assert comp.get_material(0)==mat
    print('17P crown fitted',actor.get_name())


def patch(s):
    if '17P.Roots.Bound' in s:
        return s
    def prepend(target,block):
        nonlocal s
        target=target.replace('@',chr(96))
        assert s.count(target)==1,target
        s=s.replace(target,block.replace('@',chr(96))+target,1)
    prepend('        (@KismetSystemLibrary.PrintString@ "Hero17.Bound.Victor"', '''        (bind crownList17P (@GameplayStatics.GetAllActorsWithTag@ "DenisRoots17P"))
        (if (== (@KismetArrayLibrary.Array_Length@ crownList17P) 1)
           (bind crown17P (@KismetArrayLibrary.Array_Get@ crownList17P 0))
           (if (@Actor.K2_AttachToComponent@ crown17P (@self.HeroFace17@) "head" "SnapToTarget" "SnapToTarget" "SnapToTarget" false)
              (set @self.Roots17P@ crown17P)
              (@KismetSystemLibrary.PrintString@ "17P.Roots.Bound" false true)))
''')
    prepend('       (if (!= interior17 (@self.Inside17@))', '''       (if (@KismetSystemLibrary.IsValid@ (@self.Roots17P@))
          (@Actor.SetActorHiddenInGame@ (@self.Roots17P@) (or interior17 (and (not (@/Game/Logic/BP_BlockHUD.Cabin@ session)) (@/Game/Logic/BP_BlockHUD.TightCam@ session) (not (@self.Reel17@))))))
''')
    assert s.count('(')==s.count(')')
    return s
