"""Original gathered printed-linen curtains for the living room. UE4.27 editor only."""
import math,os,random,struct,tempfile,zlib,unreal as u
E=u.EditorLevelLibrary; A=u.EditorAssetLibrary; M=u.MaterialEditingLibrary; T=u.AssetToolsHelpers.get_asset_tools()
D='/Game/Rayon1992/Props/GlazedSideboardRoom'
MAP='/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox'
TAG='Apartment - original printed linen curtain / '
S=os.path.join(tempfile.gettempdir(),'RayonOriginalLinen')
assert os.environ.get('RAYON_LINEN_SCRATCH')=='rayon-curtains-day' and 'rayon-curtains-day' in u.Paths.project_dir().lower()
os.makedirs(S,exist_ok=True)
def log(s):u.log('RAYON_LINEN '+str(s))
def props(o,**kw):
 for k,v in kw.items():o.set_editor_property(k,v)
 return o
def import_file(p,n,o=None):
 t=props(u.AssetImportTask(),filename=p,destination_name=n,destination_path=D,automated=True,replace_existing=True,save=False)
 if o:props(t,options=o)
 T.import_asset_tasks([t]);assert len(t.imported_object_paths)==1,(p,t.imported_object_paths)
 return A.load_asset(t.imported_object_paths[0])
def linen_pattern(path,N=512):
 rng=random.Random(9217)
 ink=bytearray(N*N*3)
 for y in range(N):
  for x in range(N):
   soft=2.1*math.sin(y*.19)+1.2*math.cos(x*.17)+((x%4)<2)*3+((y%4)<2)*2+rng.uniform(-3,3)
   at=(y*N+x)*3; ink[at:at+3]=bytes(int(v+soft) for v in (179,148,114))
 def oval(cx,cy,rx,ry,angle,color,opacity):
  cs=math.cos(angle);sn=math.sin(angle);rad=int(max(rx,ry)+2)
  for y in range(int(cy)-rad,int(cy)+rad+1):
   for x in range(int(cx)-rad,int(cx)+rad+1):
    a=x-cx;b=y-cy;d=((a*cs+b*sn)/rx)**2+((-a*sn+b*cs)/ry)**2
    if d>1.12:continue
    blend=opacity*max(0,min(1,(1.10-d)/.22))*(.9+.08*math.sin(.4*x+.8*y))
    at=((y%N)*N+x%N)*3
    for i,c in enumerate(color):ink[at+i]=max(0,min(255,round(ink[at+i]*(1-blend)+c*blend)))
 def stem(a,b,col,w):
  length=math.hypot(b[0]-a[0],b[1]-a[1]);angle=math.atan2(b[1]-a[1],b[0]-a[0])
  for i in range(max(1,round(length/3))+1):
   t=i/max(1,round(length/3));oval(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t,w+1,w,angle,col,.68)
 def flower(x,y,r,rot,variant):
  colors=((135,70,62),(140,82,62),(121,68,64));col=colors[variant]
  for j in range(7):
   a=rot+j*2*math.pi/7
   oval(x+math.cos(a)*r*.58,y+math.sin(a)*r*.58,r*.60,r*.32,a,col,.86)
   oval(x+math.cos(a)*r*.70,y+math.sin(a)*r*.70,r*.43,r*.19,a,(170,103,84),.59)
  oval(x,y,r*.25,r*.27,rot,(128,90,54),.9)
  for j in range(6):
   a=rot+j*2*math.pi/6;oval(x+math.cos(a)*r*.19,y+math.sin(a)*r*.19,1.2,1.0,a,(204,152,83),.73)
 for q in range(4):
  for p in range(4):
   x=57+p*128+((q%2)*37)+rng.randint(-11,11);y=54+q*128+rng.randint(-9,9)
   s=(-1)**(p+q);k=.84+rng.random()*.23
   a=(x-19*s*k,y+40*k); b=(x+3*s*k,y+12*k); c=(x+8*s*k,y-15*k); d=(x+31*s*k,y-2*k)
   for lo,hi in [(a,b),(b,c),(b,d),((x-9*s*k,y+29*k),(x-28*s*k,y+9*k))]:stem(lo,hi,(100,96,59),1.25)
   for i,(dx,dy) in enumerate([(-15,26),(12,17),(-15,4),(24,9)]):
    xx=x+dx*s*k;yy=y+dy*k;ang=(.5 if i%2 else -.65)*s
    oval(xx,yy,(9+2*(i%2))*k,4.2*k,ang,(105,106,65),.74)
    oval(xx,yy,7*k,1.1*k,ang,(137,132,82),.57)
   flower(c[0],c[1],16*k,rng.random()*6,p%3)
   flower(d[0],d[1],10*k,rng.random()*6,(q+1)%3)
   oval(x-28*s*k,y+9*k,4*k,6*k,.4*s,(156,83,66),.82)
 def ch(n,buf):
  return struct.pack('>I',len(buf))+n+buf+struct.pack('>I',zlib.crc32(n+buf)&0xffffffff)
 dat=b''.join(b'\x00'+bytes(ink[y*N*3:(y+1)*N*3]) for y in range(N))
 with open(path,'wb') as f:f.write(b'\x89PNG\r\n\x1a\n'+ch(b'IHDR',struct.pack('>IIBBBBB',N,N,8,2,0,0,0))+ch(b'IDAT',zlib.compress(dat,7))+ch(b'IEND',b''))
def fab(side,path):
 # Attach the densely-gathered top right below the existing rod, let cloth fall
 # to an uneven stitched hem above the original sill. Both edges face the room.
 steps=54; rows=28; q=[]
 def shape(a,t):
  w=33+16*t**1.45
  center=(39 if side>0 else -39)+(1.5 if side>0 else -1.5)*t
  y=center+(a-.5)*w
  phase=math.tau*(4.4*a+.07*math.sin(3*t+a*.53)+.07*t)
  envelope=.60+.40*math.sin(math.pi*a)**.65
  x=(0.8-8.5*t**.82)+(1.4+3.1*t)*math.sin(phase)*envelope+1.4*math.sin(math.tau*a+t*7)*t*t
  z=-143*t+(1.6*math.sin(phase+.3)+.9*math.sin(math.tau*a))*t**8
  return (x,y,z)
 for j in range(rows+1):
  for i in range(steps+1):
   a,t=i/steps,j/rows
   eps=.0001
   py=shape(a+eps,t) if a<1 else shape(a,t); my=shape(a-eps,t) if a>0 else shape(a,t)
   pz=shape(a,t+eps) if t<1 else shape(a,t); mz=shape(a,t-eps) if t>0 else shape(a,t)
   b=tuple(e-f for e,f in zip(py,my));c=tuple(e-f for e,f in zip(pz,mz))
   n=(c[1]*b[2]-c[2]*b[1],c[2]*b[0]-c[0]*b[2],c[0]*b[1]-c[1]*b[0]);f=math.sqrt(sum(i*i for i in n));n=tuple(i/f for i in n)
   x,y,z=shape(a,t)
   # UV stretch across a gathered fold approximates material arc length.
   u0=1.12*a+(0 if side==-1 else .27);v0=3.0*(1-t)+(0 if side==-1 else .31)
   q.append(((x,y,z),n,(u0,v0)))
 with open(path,'w',encoding='ascii') as f:
  f.write('o Rayon_Original_PrintedLinen\ns 1\n')
  for (x,y,z),n,uv in q:f.write('v %.6f %.6f %.6f\n'%(x,-y,z))
  for pos,(x,y,z),uv in q:f.write('vn %.6f %.6f %.6f\n'%(x,-y,z))
  for pos,n,uv in q:f.write('vt %.6f %.6f\n'%uv)
  for j in range(rows):
   for i in range(steps):
    a=j*(steps+1)+i+1;b=a+1;c=a+steps+2;d=a+steps+1
    for triangle in [(a,b,c),(a,c,d)]:
     f.write('f '+' '.join('%d/%d/%d'%(a,a,a) for a in triangle)+'\n')
def assets():
 p=os.path.join(S,'T_OriginalLinenBotanical.png');linen_pattern(p)
 tex=import_file(p,'T_OriginalLinenBotanical');assert tex.blueprint_get_size_x()==512
 props(tex,srgb=True,compression_settings=u.TextureCompressionSettings.TC_DEFAULT)
 assert A.save_loaded_asset(tex,False)
 n='M_OriginalLinenBotanical';m=A.load_asset(D+'/'+n) if A.does_asset_exist(D+'/'+n) else T.create_asset(n,D,u.Material,u.MaterialFactoryNew())
 props(m,two_sided=True);M.delete_all_material_expressions(m)
 t=props(M.create_material_expression(m,u.MaterialExpressionTextureSample,-525,-200),texture=tex,sampler_type=u.MaterialSamplerType.SAMPLERTYPE_COLOR)
 assert M.connect_material_property(t,'RGB',u.MaterialProperty.MP_BASE_COLOR)
 for i,(v,k) in enumerate([(.86,'ROUGHNESS'),(.20,'SPECULAR')]):
  s=props(M.create_material_expression(m,u.MaterialExpressionConstant,-320,40+i*90),r=v)
  assert M.connect_material_property(s,'',getattr(u.MaterialProperty,'MP_'+k))
 M.recompile_material(m);assert A.save_loaded_asset(m,False)
 meshes=[]
 for side in (-1,1):
  n='SM_PrintedLinen_'+('Left' if side<0 else 'Right');path=os.path.join(S,n+'.obj')
  fab(side,path)
  ui=props(u.FbxImportUI(),import_mesh=True,import_as_skeletal=False,import_materials=False,import_textures=False)
  props(ui.static_mesh_import_data,auto_generate_collision=False,combine_meshes=True,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
  mesh=import_file(path,n,ui);mesh.set_material(0,m)
  sm=u.EditorStaticMeshLibrary;sm.remove_collisions(mesh)
  b=mesh.get_bounding_box();s=b.max-b.min
  assert abs(s.y-49)<1.5 and 140<s.z<149 and 8<s.x<21,(n,str(s))
  log('MESH '+n+' '+str(s)+' '+str(b.min)+' '+str(b.max))
  assert A.save_loaded_asset(mesh,False);meshes.append(mesh)
 return meshes
def dress(meshes):
 prev=[]
 for a in E.get_all_level_actors():
  if a.get_actor_label().startswith(TAG):E.destroy_actor(a)
  elif a.get_actor_label().startswith('Apartment - gathered curtain pleat'):prev.append(a)
 assert len(prev)==20,len(prev)
 for a in prev:E.destroy_actor(a)
 for m in meshes:
  side=m.get_name().rsplit('_',1)[1]
  pos=u.Vector(-603,-49 if side=='Left' else 89,516.6)
  a=E.spawn_actor_from_class(u.StaticMeshActor,pos,u.Rotator(),False);a.set_actor_label(TAG+side)
  c=a.static_mesh_component;c.set_static_mesh(m);c.set_collision_profile_name('NoCollision')
  b,e=a.get_actor_bounds(False);log('ACTOR '+side+' '+str(b)+' '+str(e))
 return meshes
if __name__=='__main__':
 assert E.load_level(MAP)
 dress(assets());assert E.save_current_level();log('BUILD_PASS')



