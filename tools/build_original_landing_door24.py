"""Original 1990s landing woodwork kit. UE4.27 editor-only. Outputs versionable assets, never a level."""
import math, os, random, struct, tempfile, zlib
import unreal as u
DIR='/Game/Rayon1992/Props/LandingDoor24'
AT=u.AssetToolsHelpers.get_asset_tools()
A=u.EditorAssetLibrary
M=u.MaterialEditingLibrary
TMP=os.path.join(tempfile.gettempdir(),'RayonDoor24Sources')
os.makedirs(TMP,exist_ok=True)
S=1024
def clamp(x,a=0,b=255):return max(a,min(b,x))
def write_png(path,data):
    def chunk(t,x):return struct.pack('>I',len(x))+t+x+struct.pack('>I',zlib.crc32(t+x)&0xffffffff)
    rows=b''.join(b'\x00'+data[i:i+S*3] for i in range(0,len(data),S*3))
    with open(path,'wb') as f:f.write(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>2I5B',S,S,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(rows,6))+chunk(b'IEND',b''))

def wood():
    """Warm stained birch: aligned grain, worn lock hand area and a modest 10 mm edge fade."""
    rng=random.Random(92024)
    fibers=[rng.uniform(-1,1) for _ in range(S)]
    wear=[0.0]*91
    for _ in range(160):
        u0=rng.random();v0=rng.random()
        if u0<.08 or u0>.90 or rng.random()<.30:
            wear[round(u0*90)]+=rng.random()*.14
    tint=bytearray(); normal=bytearray(); mask=bytearray()
    for j in range(S):
        z=1-j/(S-1)
        for i in range(S):
            y=i/(S-1); drift=3.0*math.sin(z*12+3*y)+2.0*math.sin(z*29.0+y*16.0)
            yy,zz=y*91,z*204
            rail=12<=yy<=79 and (zz<=15.2 or 77.5<=zz<=91.0 or zz>=189.3)
            basin=(12.5<=yy<=78.5 and (15.8<=zz<=76.9 or 91.65<=zz<=188.7))
            if rail:
                k=int(z*S+2.7*math.sin(y*17)+9)%S
                coarse=math.sin(z*120+drift*.61)*4.4+math.sin(z*282+drift*.37)*2.1
            else:
                k=int(i+drift+(4 if basin else 0))%S
                coarse=math.sin(y*105+drift*.51)*5.5+math.sin(y*260+drift*.38)*2.7
            f=fibers[k]
            knots=0.0
            for cy,cz,r in ((.27,.64,.055),(.63,.24,.051),(.44,.84,.042)):
                d=math.hypot((y-cy)*1.25,(z-cz)*.71)
                if d<r: knots+=(1-d/r)**2*(8.0+4*math.cos(d*450))
            v1=math.exp(-(((y-.89)/.10)**2+((z-.49)/.065)**2))*0.72
            seam=min(y,1-y); edge=max(0.0,1.0-seam/.025)*.29
            toe=math.exp(-(((y-.83)/.18)**2+((z-.024)/.039)**2))*.31
            weather=min(1.,v1+edge+toe)+wear[round(y*90)]*.20
            scuff=max(0,f-.74)*6.0*weather+2.0*rng.random()
            grain=coarse+f*3.5-knots+scuff+(-4.2 if basin else (2.1 if rail else 0.0))
            rgb=(77+grain+29*weather,51+.68*grain+23*weather,39+.45*grain+16*weather)
            tint.extend(round(clamp(t)) for t in rgb)
            nx=clamp((fibers[(k+1)%S]-fibers[(k-1)%S])*.041+math.cos(y*105+drift*.51)*.032,-.26,.26)
            ny=clamp(math.cos(z*13+2*y)*.017+(rng.random()-.5)*.045,-.20,.20)
            nz=math.sqrt(max(0.,1.0-nx*nx-ny*ny))
            normal.extend(round(127.5*(t+1.0)) for t in (nx,ny,nz))
            mask.extend((255,round(clamp(155+weather*51+4.0*f)),0))
    return (tint,normal,mask)

def request(name,src,options=None):
    task=u.AssetImportTask()
    for k,v in dict(filename=src,destination_path=DIR,destination_name=name,automated=True,replace_existing=True,save=False).items():task.set_editor_property(k,v)
    if options:task.set_editor_property('options',options)
    AT.import_asset_tasks([task])
    obj=u.load_asset(DIR+'/'+name);assert obj,name
    return obj

def texture(name,dat,kind):
    path=os.path.join(TMP,name+'.png');write_png(path,dat)
    o=request(name,path)
    assert (o.blueprint_get_size_x(),o.blueprint_get_size_y())==(S,S)
    o.set_editor_property('srgb',kind=='color')
    o.set_editor_property('compression_settings',{'color':u.TextureCompressionSettings.TC_DEFAULT,'normal':u.TextureCompressionSettings.TC_NORMALMAP,'mask':u.TextureCompressionSettings.TC_MASKS}[kind])
    o.set_editor_property('flip_green_channel',False)
    assert A.save_loaded_asset(o,False)
    return o

def material(name,maps=None,col=(.11,.087,.055),rough=.62,metallic=.0):
    p=DIR+'/'+name
    m=u.load_asset(p) if A.does_asset_exist(p) else AT.create_asset(name,DIR,u.Material,u.MaterialFactoryNew())
    M.delete_all_material_expressions(m)
    if maps:
        for i,(tex,sampler,prop,pin) in enumerate(zip(maps,('COLOR','NORMAL','MASKS'),('BASE_COLOR','NORMAL','ROUGHNESS'),('RGB','RGB','G'))):
            e=M.create_material_expression(m,u.MaterialExpressionTextureSample,-510,-320+i*340)
            e.set_editor_property('texture',tex)
            e.set_editor_property('sampler_type',getattr(u.MaterialSamplerType,'SAMPLERTYPE_'+sampler))
            assert M.connect_material_property(e,pin,getattr(u.MaterialProperty,'MP_'+prop))
    else:
        e=M.create_material_expression(m,u.MaterialExpressionConstant3Vector,-470,-220)
        e.set_editor_property('constant',u.LinearColor(*col,1.0))
        assert M.connect_material_property(e,'',u.MaterialProperty.MP_BASE_COLOR)
        for i,(value,prop) in enumerate(((rough,u.MaterialProperty.MP_ROUGHNESS),(metallic,u.MaterialProperty.MP_METALLIC))):
            e=M.create_material_expression(m,u.MaterialExpressionConstant,-420,i*160)
            e.set_editor_property('r',value)
            assert M.connect_material_property(e,'',prop)
    M.recompile_material(m);assert A.save_loaded_asset(m,False)
    return m

class Mesh:
    def __init__(self):self.f=[]
    @staticmethod
    def rectangular(y0,y1,z0,z1,r):
        return [(y0+r,z0),(y1-r,z0),(y1,z0+r),(y1,z1-r),(y1-r,z1),(y0+r,z1),(y0,z1-r),(y0,z0+r)]
    @staticmethod
    def circ(y,z,ry,rz,n=20):
        return [(y+ry*math.cos(a*2*math.pi/n),z+rz*math.sin(a*2*math.pi/n)) for a in range(n)]
    def shape(self,rings):
        n=len(rings[0][1])
        rr=[[(x,y,z) for y,z in ring] for x,ring in rings]
        for a,b in zip(rr,rr[1:]):
            for i in range(n):j=(i+1)%n;self.f.extend(((a[i],a[j],b[j]),(a[i],b[j],b[i])))
        for i in range(2,n):
            self.f.append((rr[0][0],rr[0][i],rr[0][i-1]))
            self.f.append((rr[-1][0],rr[-1][i-1],rr[-1][i]))
    def stick(self,x0,x1,y0,y1,z0,z1,b=.36):
        r=min(b,(y1-y0)*.20,(z1-z0)*.20)
        R=self.rectangular
        self.shape([(x0,R(y0+r,y1-r,z0+r,z1-r,r*.46)),(x0+r,R(y0,y1,z0,z1,r)),
                    (x1-r,R(y0,y1,z0,z1,r)),(x1,R(y0+r,y1-r,z0+r,z1-r,r*.46))])
    def outer_cap(self,x0,x1,y0,y1,z0,z1,inset,b):
        R=self.rectangular
        self.shape([(x0,R(y0,y1,z0,z1,b)),(x1,R(y0+inset,y1-inset,z0+inset,z1-inset,b*.63))])
    def write(self,path,skin):
        with open(path,'w',encoding='ascii') as f:
            f.write('o RayonOriginal\ns off\n')
            for tri in self.f:
                for x,y,z in tri:f.write('v %.6f %.6f %.6f\n'%(x,-y,z))
            for tri in self.f:
                for x,y,z in tri:
                    if skin=='leaf': a,b=(y/91,z/204)
                    elif skin=='frame': a,b=(.22 + (.14 if y>45 else 0)+x*.0014,z/274)
                    else:a,b=(y/91,z/204)
                    f.write('vt %.6f %.6f\n'%(a,b))
            for i in range(0,len(self.f)*3,3):f.write('f %d/%d %d/%d %d/%d\n'%(i+1,i+1,i+3,i+3,i+2,i+2))

def import_mesh(name,model,mat,skin,expected):
    path=os.path.join(TMP,name+'.obj')
    model.write(path,skin)
    ui=u.FbxImportUI()
    for k,v in dict(import_mesh=True,import_as_skeletal=False,import_materials=False,import_textures=False).items():ui.set_editor_property(k,v)
    src=ui.get_editor_property('static_mesh_import_data')
    src.set_editor_property('auto_generate_collision',False)
    src.set_editor_property('combine_meshes',True)
    src.set_editor_property('normal_import_method',u.FBXNormalImportMethod.FBXNIM_COMPUTE_NORMALS)
    mesh=request(name,path,ui)
    bb=mesh.get_bounding_box()
    coords=(bb.min.x,bb.min.y,bb.min.z,bb.max.x,bb.max.y,bb.max.z)
    assert all(abs(n-v)<.7 for n,v in zip(coords,expected)),name+' bbox '+str(coords)+' vs '+str(expected)
    mesh.set_material(0,mat)
    assert A.save_loaded_asset(mesh,False)
    u.log('RAYON_DOOR_MESH_OK '+name+' '+str(tuple(round(q,2) for q in coords)))
    return mesh

def build():
    maps=[texture('T_Door24_'+name,dat,kind) for name,dat,kind in zip(('StainedBirch','NormalDX','ARM'),wood(),('color','normal','mask'))]
    varnish=material('M_Door24_StainedBirch',maps)
    brass=material('M_Door24_DullBrass',col=(.21,.12,.064),rough=.63,metallic=.78)
    black=material('M_Door24_PeepholeGlassAndLock',col=(.017,.015,.013),rough=.34,metallic=.23)
    dark=material('M_Door24_HingeBlackenedSteel',col=(.088,.065,.052),rough=.74,metallic=.71)
    frame=Mesh()
    frame.stick(-5.3,5.3,-7.0,-.8,0,212,.45);frame.stick(-5.3,5.3,91.8,98.0,0,212,.45)
    frame.stick(-5.3,5.3,-7.0,98.0,205.0,212,.45)
    frame.stick(-3.1,-.55,-4.3,-.05,0,205,.21);frame.stick(-3.1,-.55,91.1,95.3,0,205,.21)
    frame.stick(-3.1,-.55,-4.3,95.3,204.3,207.5,.21)
    import_mesh('SM_Door24_Frame',frame,varnish,'frame',(-5.3,-7,0,5.3,98,212))

    leaf=Mesh()
    leaf.stick(-.86,.86,0,91,0,204,.37)
    for d in (-1,1):
        xa,xb=sorted((d*.80,d*2.15))
        for y0,y1 in ((.12,12.0),(79.0,90.88)):
            leaf.stick(xa,xb,y0,y1,.15,203.85,.29)
        for z0,z1 in ((.15,15.2),(77.5,91.0),(189.3,203.85)):
            leaf.stick(xa,xb,12,79,z0,z1,.29)
        for y0,y1,z0,z1 in ((12.5,78.5,15.8,76.9),(12.5,78.5,91.65,188.7)):
            ld=sorted((d*.85,d*1.20))
            leaf.outer_cap(ld[0],ld[1],y0,y1,z0,z1,1.25,.65)
    import_mesh('SM_Door24_Leaf_HingePivot',leaf,varnish,'leaf',(-2.15,0,0,2.15,91,204))

    hardware=Mesh()
    for d in (-1,1):
        lo,hi=sorted((d*2.05,d*2.87))
        hardware.stick(lo,hi,79.8,85.5,93.9,112.0,.39)
        hardware.shape([(d*2.8,hardware.circ(82.65,103.7,1.65,1.65)),(d*5.7,hardware.circ(82.65,103.7,1.35,1.35))][::d])
        l,h=sorted((d*5.2,d*7.7));hardware.stick(l,h,72.8,84.6,102.4,104.7,.58)
        hardware.shape([(q,hardware.circ(45.5,151.8,r,r)) for q,r in sorted(((d*2.00,1.17),(d*3.45,1.30),(d*3.60,1.0)))])
        for z in (96.2,109.9):
            hardware.shape([(q,hardware.circ(82.65,z,.40,.4,n=12)) for q in sorted((d*2.84,d*2.98))])
    import_mesh('SM_Door24_LeverPlateAndPeephole',hardware,brass,'metal',(-7.7,45.5-1.3,93.9,7.7,85.5,153.1))

    details=Mesh()
    for d in (-1,1):
        lo,hi=sorted((d*2.78,d*2.97));details.stick(lo,hi,82.22,83.08,98.2,99.78,.10)
        details.shape([(q,details.circ(45.5,151.8,.72,.72)) for q in sorted((d*3.57,d*3.84))])
    import_mesh('SM_Door24_LockAndLens',details,black,'metal',(-3.84,44.78,98.2,3.84,83.08,152.52))

    hinge=Mesh()
    # Vertical hinge barrel: local center exactly matches door pivot line.
    for h in (24.,101.,177.):
        hinge.stick(-.84,.84,-1.15,1.15,h-4.1,h+4.1,.30)
        hinge.stick(-1.78,-1.16,-.7,3.4,h-3.1,h+3.1,.19)
    import_mesh('SM_Door24_Hinges_LeafSide',hinge,dark,'metal',(-1.78,-1.15,19.9,.84,3.4,181.1))
    u.log('RAYON_DOOR24_KIT_OK')
build()
