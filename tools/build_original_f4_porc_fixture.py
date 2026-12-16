"""Original fourth-floor period wall light: native UE meshes and calibrated materials, no map writes."""
import math,os,tempfile
import unreal as u
DIR='/Game/Rayon1992/Props/Stairwell/F4Fixture'
A=u.EditorAssetLibrary
M=u.MaterialEditingLibrary
AS=u.AssetToolsHelpers.get_asset_tools()
TMP=os.path.join(tempfile.gettempdir(),'RayonOriginalF4Porcelain')
os.makedirs(TMP,exist_ok=True)

class Mesh:
    def __init__(self):self.f=[]
    def lathe(self,center,axis,profile,count=24):
        ring=[]
        def transform(a,b,h):return (a,h,-b) if axis=='y' else (a,b,h)
        def unit(p):
            length=math.sqrt(sum(q*q for q in p))
            return tuple(q/length for q in p)
        for i,(h,r) in enumerate(profile):
            lo,hi=profile[max(0,i-1)],profile[min(len(profile)-1,i+1)]
            rise=max(.025,hi[0]-lo[0]); slope=(hi[1]-lo[1])/rise
            pts=[]
            for j in range(count):
                theta=2*math.pi*j/count
                a,b=math.cos(theta),math.sin(theta)
                off=transform(a*r,b*r,h)
                pts.append((tuple(center[k]+off[k] for k in range(3)),unit(transform(a,b,-slope))))
            ring.append(pts)
        for left,right in zip(ring,ring[1:]):
            for j in range(count):
                k=(j+1)%count
                self.f.extend([(left[j],left[k],right[k]),(left[j],right[k],right[j])])
        for r,flip in ((ring[0],True),(ring[-1],False)):
            cap_normal=transform(0,0,-1 if flip else 1)
            cap=[(q,cap_normal) for q,_ in r]
            for j in range(2,count):self.f.append((cap[0],cap[j],cap[j-1]) if flip else (cap[0],cap[j-1],cap[j]))
    def write(self,path):
        table={}; normals={}
        for tri in self.f:
            for vertex,normal in tri:
                if vertex not in table:table[vertex]=len(table)+1
                if normal not in normals:normals[normal]=len(normals)+1
        with open(path,'w',encoding='ascii') as f:
            f.write('o Rayon_Original_F4_Porcelain\ns 1\n')
            for x,y,z in table:f.write('v %.6f %.6f %.6f\n'%(x,-y,z))
            for x,y,z in normals:f.write('vn %.6f %.6f %.6f\n'%(x,-y,z))
            for tri in self.f:
                tokens=['%d//%d'%(table[tri[i][0]],normals[tri[i][1]]) for i in (0,2,1)]
                f.write('f '+' '.join(tokens)+'\n')
def constant(mat,xyz,index,prop):
    p=M.create_material_expression(mat,u.MaterialExpressionConstant3Vector,-470,145*index)
    p.set_editor_property('constant',u.LinearColor(*xyz,1.0))
    assert M.connect_material_property(p,'',prop)
def scalar(mat,value,index,prop):
    p=M.create_material_expression(mat,u.MaterialExpressionConstant,-470,145*index)
    p.set_editor_property('r',value)
    assert M.connect_material_property(p,'',prop)
def material(name,base,rough,metal,glow=None):
    path=DIR+'/'+name
    m=u.load_asset(path) if A.does_asset_exist(path) else AS.create_asset(name,DIR,u.Material,u.MaterialFactoryNew())
    M.delete_all_material_expressions(m)
    constant(m,base,0,u.MaterialProperty.MP_BASE_COLOR)
    scalar(m,rough,1,u.MaterialProperty.MP_ROUGHNESS)
    scalar(m,metal,2,u.MaterialProperty.MP_METALLIC)
    if glow:constant(m,glow,3,u.MaterialProperty.MP_EMISSIVE_COLOR)
    M.recompile_material(m);assert A.save_loaded_asset(m,False)
    return m
def native(name,mesh,mat,expected):
    path=os.path.join(TMP,name+'.obj');mesh.write(path)
    task=u.AssetImportTask()
    for k,v in dict(filename=path,destination_path=DIR,destination_name=name,automated=True,replace_existing=True,save=False).items():task.set_editor_property(k,v)
    ui=u.FbxImportUI()
    for k,v in dict(import_mesh=True,import_as_skeletal=False,import_materials=False,import_textures=False).items():ui.set_editor_property(k,v)
    d=ui.get_editor_property('static_mesh_import_data')
    d.set_editor_property('auto_generate_collision',False);d.set_editor_property('combine_meshes',True)
    d.set_editor_property('normal_import_method',u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    task.set_editor_property('options',ui)
    AS.import_asset_tasks([task])
    obj=u.load_asset(DIR+'/'+name);assert obj
    bb=obj.get_bounding_box();s=bb.max-bb.min
    assert all(abs(n-v)<.8 for n,v in zip((s.x,s.y,s.z),expected)),name+' bounds '+str(s)
    settings=u.EditorStaticMeshLibrary.get_lod_build_settings(obj,0)
    settings.set_editor_property('recompute_normals',False)
    settings.set_editor_property('recompute_tangents',False)
    u.EditorStaticMeshLibrary.set_lod_build_settings(obj,0,settings)
    obj.set_material(0,mat);assert A.save_loaded_asset(obj,False)
    u.log('RAYON_F4_FIXTURE_MESH '+name+' extent='+str(s)+' triangles='+str(len(mesh.f)))
def run():
    ceramic=material('M_F4_OldGlazedPorcelain',(.68,.604,.467),.49,.0)
    metal=material('M_F4_OxidizedClamps',(.133,.087,.047),.57,.51)
    glass=material('M_F4_FrostedGlass',(.78,.677,.516),.53,.0,(.035,.021,.010))
    base=Mesh()
    base.lathe((0,0,0),'y',[(-4.3,3.8),(-4.05,4.0),(-3.4,4.0),(-2.9,5.25),(-2.55,5.45),(-1.7,6.32),(-.6,6.60),(0,6.52)],28)
    # Smaller down-facing porcelain socket, molded into the rosette.
    base.lathe((0,-6.15,0),'z',[(-4.45,2.25),(-4.17,2.57),(-2.5,2.65),(-1.6,2.98),(0.1,3.05),(1.2,2.65)],22)
    native('SM_F4_PorcelainRosette',base,ceramic,(13.2,9.20,13.2))
    brass=Mesh()
    brass.lathe((0,-6.15,0),'z',[(-5.4,2.25),(-5.2,2.48),(-4.4,2.52),(-4.09,2.23)],24)
    for x in (-4.65,4.65):brass.lathe((x,0,0),'y',[(-2.77,.46),(-2.61,.62),(-2.26,.62),(-2.10,.49)],12)
    native('SM_F4_BulbCollarAndScrews',brass,metal,(10.54,6.57,6.02))
    globe=Mesh()
    globe.lathe((0,-6.15,0),'z',[(-13.65,.18),(-13.60,1.15),(-13.25,2.03),(-12.72,2.67),
        (-11.96,3.04),(-10.84,3.13),(-9.8,2.98),(-8.6,2.39),(-7.3,1.75),(-6.3,1.5),(-5.25,1.53)],28)
    native('SM_F4_FrostedPearGlobe',globe,glass,(6.26,6.26,8.4))
    u.log('RAYON_F4_FIXTURE_ASSETS_OK')
run()
