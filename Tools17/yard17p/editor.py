from pathlib import Path
import math,json,struct
here=Path(__file__).resolve().parent
def run():
    import unreal as u
    E=u.EditorAssetLibrary
    edit=u.get_editor_subsystem(u.EditorActorSubsystem)
    by={a.get_actor_label():a for a in edit.get_all_level_actors()}
    assert 'FlatDoor_119' in by
    cube=E.load_asset('/Engine/BasicShapes/Cube')
    def prop(e,**k):
        for a,b in k.items(): e.set_editor_property(a,b)
        return e
    def actor(label,p,yaw,sm,tags,moving=False):
        rot=u.Rotator(yaw=yaw)
        if label not in by:
            a=edit.spawn_actor_from_class(u.StaticMeshActor,p,rot)
            a.set_actor_label(label)
            by[label]=a
        a=by[label];c=a.static_mesh_component
        a.modify();c.modify()
        c.set_mobility(u.ComponentMobility.MOVABLE if moving else u.ComponentMobility.STATIC)
        c.set_static_mesh(sm)
        a.set_actor_location(p,False,True)
        a.set_actor_rotation(rot,True)
        prop(a,tags=[u.Name(x) for x in tags])
        prop(c,generate_overlap_events=False)
        a.set_actor_hidden_in_game(True)
        c.set_collision_profile_name('NoCollision' if moving else 'BlockAll')
        if not moving:c.set_cast_shadow(False)
        a.set_actor_enable_collision(True)
        return a
    def blocker(label,p,scale,yaw=0,tags=()):
        a=actor(label,u.Vector(*p),yaw,cube,tags)
        a.set_actor_scale3d(u.Vector(*scale))
        return a
    # Cover the full width of the reveal including the sill beside the ashtray.
    blocker('LandingReturn17P',(1434.,0.,889.),(.31,2.966,10.76))
    # Centre the raised leaf within its existing stop. Move the pivot and
    # jamb lining together so the handle remains attached through the swing.
    leaf=by['FlatDoor_119']
    leaf.modify()
    leaf.set_actor_location(u.Vector(1829.42,171.7,74.6),False,True)
    leaf.set_actor_scale3d(u.Vector(1.,.839,.98))
    # Collision was missing on two remote entrances and the western row.
    refs=[]
    for a in list(by.values()):
        label=a.get_actor_label()
        if label in ['CityHull15_'+str(i) for i in [5,96,97,100,103,106,109,112,115]] or label=='Collision_388' or label.startswith('Porch_') or label=='Garage12_Roof':
            tags=list(map(str,a.get_editor_property('tags')))
            a.modify()
            prop(a,tags=[u.Name(v) for v in sorted(set(tags+['Porch','Climb']))])
            refs.append(label)
    for name in ['BlockWest_4','Block2_5','BlockSouth_6','WestHomes134_0','WestHomes134_1','WestHomes134_2']:
        base=by[name]
        for j in [-1,0,1]:
            if j==0 and name=='BlockSouth_6':continue
            p=base.get_actor_transform().transform_location(u.Vector(-86,j*1560,281.9))
            label='Eave17P_'+name+'_'+str(j+1)
            blocker(label,(p.x,p.y,p.z),(2.075,2.985*base.get_actor_scale3d().y,.218),base.get_actor_rotation().yaw,['Climb','Porch'])
            refs.append(label)
    print('17P contacts',len(refs))
    stem=here.parent/'props14'
    spec=json.loads((stem/'props14.json').read_text('utf8'))
    layers=spec['spec']['Bench_102']['pieces']['Fold14BenchBase']['layers']
    parts=[{} for _ in range(10)]
    with (stem/'Fold14BenchBase.bin').open('rb') as f:
        for slot,n,nt in layers:
            v=list(struct.iter_unpack('<11f',f.read(44*n)))
            ix=list(struct.iter_unpack('<3I',f.read(4*nt)))
            for t in ix:
                idx=t[0]//24 if slot=='0' else 7+int(v[t[0]][0]>0)
                assert idx<9
                parts[idx].setdefault(int(slot),[]).append([v[i] for i in t])
    with (stem/'Fold14BenchPost0.bin').open('rb') as f:
        v=list(struct.iter_unpack('<11f',f.read(44*24)))
        parts[9][0]=[[(v[i][0],v[i][1]+.232,v[i][2]+.912,*v[i][3:]) for i in t] for t in struct.iter_unpack('<3I',f.read(4*36))]
    mats=[by['Bench_102'].static_mesh_component.get_material(i) for i in range(3)]
    def fragment(j,part):
        pos=[v for ts in part.values() for tri in ts for v in tri]
        cx,cy,cz=[(min(q)+max(q))*50 for q in list(zip(*pos))[:3]]
        path='/Game/Courtyard/SM_Slat17P'+str(j)
        if u.find_object(None,path+'.SM_Slat17P'+str(j)):mesh=u.find_object(None,path+'.SM_Slat17P'+str(j))
        elif E.does_asset_exist(path):mesh=E.load_asset(path)
        else:
            dm=u.DynamicMesh()
            dm.enable_material_i_ds()
            for index,ts in enumerate(part.values()):
                b=u.GeometryScriptSimpleMeshBuffers()
                v=[x for t in ts for x in t]
                b.vertices=[u.Vector(x[1]*100-cy,x[0]*100-cx,x[2]*100-cz) for x in v]
                b.normals=[u.Vector(x[4],x[3],x[5]) for x in v]
                b.uv0=[u.Vector2D(x[6],x[7]) for x in v]
                b.vertex_colors=[u.LinearColor(*x[8:],1.) for x in v]
                b.triangles=[u.IntVector(k,k+1,k+2) for k in range(0,len(v),3)]
                dm.append_buffers_to_mesh(b,index)
            opt=u.GeometryScriptCreateNewStaticMeshAssetOptions()
            opt.enable_collision=False
            opt.enable_recompute_tangents=True
            mesh,ok=u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm,path,opt)
            assert mesh,(path,ok)
            prop(mesh,static_materials=[u.StaticMaterial(material_interface=mats[i],material_slot_name=u.Name('WoodMetal'+str(i))) for i in part])
        body=mesh.get_editor_property('body_setup')
        assert body
        dy,dx,dz=[(max(q)-min(q))*100 for q in list(zip(*pos))[:3]]
        if j in (7,8):
            # Leave open space under the seat. The actual steel end frame is not a solid slab.
            boxes=[(0.,0.,-2.,42.,4.,5.),(21.,0.,0.,5.,4.,91.),(-21.,0.,-19.,5.,4.,49.)]
        else:boxes=[(0.,0.,0.,dx,dy,dz)]
        boxlist=[prop(u.KBoxElem(),center=u.Vector(x,y,z),x=float(a),y=float(b),z=float(c)) for x,y,z,a,b,c in boxes]
        prop(body,agg_geom=prop(u.KAggregateGeom(),box_elems=boxlist),collision_trace_flag=u.CollisionTraceFlag.CTF_USE_SIMPLE_AND_COMPLEX)
        assert E.save_loaded_asset(mesh,False)
        return mesh,u.Vector(cy,cx,cz)
    bits=[fragment(i,part) for i,part in enumerate(parts)]
    for i,(seat,proxy) in enumerate(spec['benches'],1):
        a=by[seat]
        for j,(mesh,v) in enumerate(bits):
            actor('Slat17P_'+str(i)+'_'+str(j),a.get_actor_transform().transform_location(v),a.get_actor_rotation().yaw,mesh,['FractureP'+str(i)],True)
    print('17P benches',len(bits),len(spec['benches']))
    leaves(u,E,prop)
    (here/'installed.json').write_text(json.dumps(dict(ledges=refs,benches=spec['benches'],parts=len(bits)),indent=2),'utf8')


def leaves(u,E,prop):
    """Use a coherent side vector per plant rather than dilating each vertex radially."""
    M=u.MaterialEditingLibrary
    for name in ('Hedge','Stick'):
        mat=E.load_asset('/Game/Surface/M_Flora16'+name)
        stage=u.MaterialProperty.MP_WORLD_POSITION_OFFSET
        root=M.get_material_property_input_node(mat,stage)
        assert root
        mat.modify()
        if 'Custom' in root.get_name() and 'Yard17P' in root.get_editor_property('code'):
            assert E.save_loaded_asset(mat,False)
            continue
        def node(kind,x,y,**attrs):
            return prop(M.create_material_expression(mat,getattr(u,'MaterialExpression'+kind),x,y),**attrs)
        srcs={'PlaceP':node('WorldPosition',-2270,4050),
              'RootP':node('ObjectPositionWS',-2270,4240),
              'HeroP':node('CollectionParameter',-2270,4420,collection=E.load_asset('/Game/Surface/MPC_Yard133'),parameter_name=u.Name('Runner133')),
              'ClockP':node('Time',-2270,4620)}
        shader="""// Yard17P, bend both stem and canopy by the same angle around their roots.
float3 p=PlaceP.xyz;
float3 anchor=RootP.xyz;
float3 runner=HeroP.xyz;
float h=saturate((p.z-4.0)/76.);
float2 rel=anchor.xy-runner.xy;
float2 side=rel+float2(7.5,-4.);
side*=rsqrt(dot(side,side)+220.);
float2 local=p.xy-runner.xy;
float r=saturate(1.-dot(local,local)/7225.);
float hit=r*r*(3.-2.*r)*saturate((147.-abs(runner.z-anchor.z))*.025);
float2 away=side*16.5+local*.116;
float2 wind=float2(1.37,.64)*sin(dot(p.xy,float2(.013,.009))+1.74*ClockP)+float2(.42,-.33)*sin(dot(p.xyz,float3(.027,-.023,.020))+3.28*ClockP);
return float3(h*(wind+away*hit),-hit*h*h*6.8);"""
        custom=node('Custom',-1630,4050,inputs=[prop(u.CustomInput(),input_name=u.Name(a)) for a in srcs],output_type=u.CustomMaterialOutputType.CMOT_FLOAT3,code=shader)
        for tag,n in srcs.items(): assert M.connect_material_expressions(n,'',custom,tag)
        assert M.connect_material_property(custom,'',stage)
        assert M.get_material_property_input_node(mat,stage)==custom
        # The null-RHI editor saves the graph; the Win64 cook compiles the shaders.
        assert E.save_loaded_asset(mat,False)
        print('17P plant bend',name)
