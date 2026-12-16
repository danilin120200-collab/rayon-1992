"""Original 72 x 45 cm floor mat. Generator produces procedural weave, pattern and compression-safe maps."""
import math, os, random, struct, tempfile, zlib
import unreal as u

DIR='/Game/Rayon1992/Props/Stairwell'
A=u.EditorAssetLibrary
M=u.MaterialEditingLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
W,H=512,256

def png(path, data):
    def chunk(t,data):
        return struct.pack('>I',len(data))+t+data+struct.pack('>I',zlib.crc32(t+data)&0xffffffff)
    rows=b''.join(b'\x00'+data[i:i+W*3] for i in range(0,len(data),W*3))
    with open(path,'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>2I5B',W,H,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(rows,8))+chunk(b'IEND',b''))

def patterns():
    r=random.Random(92173)
    pixels=bytearray(); normal=bytearray()
    for y in range(H):
        for x in range(W):
            a,b=(x+.5)/W,(y+.5)/H
            edge=min(a,1-a,b,1-b)
            threads=math.sin(.69*x+1.6*math.sin(y*.17))*.32+math.cos(y*1.63)*.28
            fuzz=r.random()-.5
            old=max(0.,1.0-((a-.49)*2.55)**2-((b-.62)*2.15)**2)
            ridge=min(abs(a-.13),abs(a-.87),abs(b-.16),abs(b-.84))
            shape=abs(a-.5)*1.1+abs(b-.5)*.81
            if edge<.035: base=(61,47,37)
            elif .047<edge<.071: base=(152,118,76)
            elif ridge<.011 or abs(shape-.245)<.008: base=(96,70,53)
            else: base=(124,91,64)
            fleck=(old*16)+18*threads+fuzz*28
            pixels.extend(max(0,min(255,round(h+fleck))) for h in base)
            nx=math.cos(x*.69+1.6*math.sin(y*.17))*.13+fuzz*.17
            ny=math.sin(y*1.63)*.16+fuzz*.11
            nz=math.sqrt(max(0,1.0-nx*nx-ny*ny))
            normal.extend(round(127.5*(q+1.0)) for q in (nx,ny,nz))
    return pixels,normal

def read(name,file,normal=False):
    task=u.AssetImportTask()
    for k,v in dict(filename=file,destination_path=DIR,destination_name=name,automated=True,replace_existing=True,save=False).items():
        task.set_editor_property(k,v)
    tools.import_asset_tasks([task])
    tex=u.load_asset(DIR+'/'+name)
    assert tex and tex.blueprint_get_size_x()==W and tex.blueprint_get_size_y()==H
    tex.set_editor_property('srgb',not normal)
    if normal: tex.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_NORMALMAP)
    assert A.save_loaded_asset(tex,False)
    return tex

def mat_mesh(temp,mat):
    out=os.path.join(temp,'SM_WovenThresholdMat.obj')
    ring=[]
    for cx,cy,k in ((33,19.5,0),(-33,19.5,1),(-33,-19.5,2),(33,-19.5,3)):
        for i in range(6):
            t=(k*90+i*18)*math.pi/180.0
            ring.append((cx+3*math.cos(t),cy+3*math.sin(t)))
    N=len(ring)
    with open(out,'w',encoding='ascii') as f:
        f.write('o OriginalWovenThresholdMat\n')
        for s,z in ((.987,0.0),(1.0,.38),(.975,1.05)):
            for x,y in ring:f.write('v %.4f %.4f %.4f\n'%(s*x,s*y,z))
        for _ in range(3):
            for x,y in ring:f.write('vt %.5f %.5f\n'%((x+36)/72,(y+22.5)/45))
        f.write('s 1\n')
        def face(a,b,c):
            f.write('f %d/%d %d/%d %d/%d\n'%(a,a,b,b,c,c))
        for k in range(2):
            for i in range(N):
                a=k*N+i+1; b=k*N+(i+1)%N+1
                face(a,b,b+N); face(a,b+N,a+N)
        f.write('s off\n')
        for i in range(2,N):
            face(1,i+1,i)
            face(2*N+1,2*N+i,2*N+i+1)
    task=u.AssetImportTask()
    for k,val in dict(filename=out,destination_path=DIR,destination_name='SM_WovenThresholdMat',automated=True,replace_existing=True,save=False).items():task.set_editor_property(k,val)
    ui=u.FbxImportUI()
    for k,val in dict(import_mesh=True,import_as_skeletal=False,import_materials=False,import_textures=False).items():ui.set_editor_property(k,val)
    imp=ui.get_editor_property('static_mesh_import_data')
    imp.set_editor_property('auto_generate_collision',False)
    imp.set_editor_property('combine_meshes',True)
    task.set_editor_property('options',ui)
    tools.import_asset_tasks([task])
    mesh=u.load_asset(DIR+'/SM_WovenThresholdMat')
    assert mesh, 'Mesh import failed'
    bb=mesh.get_bounding_box()
    ext=bb.max-bb.min
    assert abs(ext.x-72)<1.2 and abs(ext.y-45)<1.2 and abs(ext.z-1.05)<.2, str(ext)
    mesh.set_material(0,mat)
    assert A.save_loaded_asset(mesh,False)
    u.log('RAYON_ORIGINAL_MAT_MESH_OK '+str(ext))


def make():
    tmp=os.path.join(tempfile.gettempdir(),'Rayon1992OriginalMat')
    os.makedirs(tmp,exist_ok=True)
    imgs=patterns()
    tt=[]
    for i,name in enumerate(('T_WovenThresholdMat_Color','T_WovenThresholdMat_NormalDX')):
        path=os.path.join(tmp,name+'.png'); png(path,imgs[i]); tt.append(read(name,path,i==1))
    path=DIR+'/M_WovenThresholdMat'
    mat=u.load_asset(path) if A.does_asset_exist(path) else tools.create_asset('M_WovenThresholdMat',DIR,u.Material,u.MaterialFactoryNew())
    M.delete_all_material_expressions(mat)
    for i,tex in enumerate(tt):
        n=M.create_material_expression(mat,u.MaterialExpressionTextureSample,-510,-230+330*i)
        n.set_editor_property('texture',tex)
        n.set_editor_property('sampler_type',u.MaterialSamplerType.SAMPLERTYPE_NORMAL if i else u.MaterialSamplerType.SAMPLERTYPE_COLOR)
        assert M.connect_material_property(n,'RGB',u.MaterialProperty.MP_NORMAL if i else u.MaterialProperty.MP_BASE_COLOR)
    r=M.create_material_expression(mat,u.MaterialExpressionConstant,-390,400)
    r.set_editor_property('r',.92)
    assert M.connect_material_property(r,'',u.MaterialProperty.MP_ROUGHNESS)
    M.recompile_material(mat)
    assert A.save_loaded_asset(mat,False)
    mat_mesh(tmp,mat)
    u.log('RAYON_ORIGINAL_MAT_OK')

make()
