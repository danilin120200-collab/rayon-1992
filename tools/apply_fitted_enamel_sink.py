"""Original continuous counter & genuinely recessed enamel sink, preserving exact native collision."""
import math,os,tempfile,unreal as u
E=u.EditorLevelLibrary; A=u.EditorAssetLibrary; M=u.MaterialEditingLibrary; T=u.AssetToolsHelpers.get_asset_tools()
D='/Game/Rayon1992/Props/Kitchen/FittedEnamelSink'
MAP='/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox'
TAG='Galley - original fitted enamel sink / '
BODY='Galley - painted lower cabinet'
assert os.environ.get('RAYON_SINK_SCRATCH')=='rayon-integrated-sink-day' and 'rayon-integrated-sink-day' in u.Paths.project_dir().lower()
DIR=os.path.join(tempfile.gettempdir(),'RayonFittedEnamelSink')
os.makedirs(DIR,exist_ok=True)
Q=112
MID=(-3.,6.)
PIVOT=(-385.,203.,270.5)
def xyz(v):return (v.x,v.y,v.z)
def props(a,**kw):
 for k,v in kw.items():a.set_editor_property(k,v)
 return a
def log(v):u.log('RAYON_SINK '+str(v))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def norm(v):
 n=math.sqrt(sum(x*x for x in v))
 return tuple(x/max(n,1e-8) for x in v)
def rounded(p,h,rad):
 # Signed distance to a rounded rectangle centered at p=(0,0).
 a=abs(p[0])-h[0]+rad;b=abs(p[1])-h[1]+rad
 return math.hypot(max(0,a),max(0,b))+min(max(a,b),0)-rad
def ring(h,rad,z,center=MID,origin=MID):
 result=[]
 for i in range(Q):
  t=math.tau*i/Q; x=math.cos(t);y=math.sin(t)
  lo=0.;hi=100.
  for _ in range(25):
   k=(lo+hi)*.5
   p=(origin[0]+k*x-center[0],origin[1]+k*y-center[1])
   if rounded(p,h,rad)<0:lo=k
   else:hi=k
  xp=origin[0]+x*(hi+lo)/2.;yp=origin[1]+y*(hi+lo)/2.
  # The old rear rim clipped into tile; only the outer back half tapers in.
  # Keep the hole, all enamel rings, center drain, other faces and exterior top coherent.
  if center==MID and xp<MID[0] and h[0]>13:
   trim=max(0.,min(1.,(h[0]-13.)/5.)); sh=(MID[0]-xp)/h[0];xp+=3.2*trim*sh*sh
  result.append((xp,yp,z))
 return result
def circle(r,z):
 return [(MID[0]+r*math.cos(math.tau*i/Q),MID[1]+r*math.sin(math.tau*i/Q),z) for i in range(Q)]
class Mesh:
 def __init__(self):self.f=[]
 def tri(self,a,b,c):self.f.append((a,b,c))
 def quad(self,a,b,c,d):
  self.tri(a,b,c);self.tri(a,c,d)
 def ann(self,a,b):
  assert len(a)==len(b)==Q
  for i in range(Q):
   j=(i+1)%Q;self.quad(a[i],a[j],b[j],b[i])
 def box(self,c,s):
  x,y,z=c; hx,hy,hz=(i*.5 for i in s)
  a=[(x+ax*hx,y+ay*hy,z+az*hz) for cz in (-1,1) for ax,ay in ((-1,-1),(1,-1),(1,1),(-1,1)) for az in (cz,)]
  for i,j,k,l in ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):self.quad(a[i],a[j],a[k],a[l])
 def write(self,path,smooth):
  vs={}; ns={}
  for tri in self.f:
   n=cross(sub(tri[1],tri[0]),sub(tri[2],tri[0]))
   for p in tri:
    if p not in vs:vs[p]=len(vs)+1
    old=ns.get(p,(0,0,0));ns[p]=tuple(a+b for a,b in zip(n,old))
  normals={}
  face=[]
  for t in self.f:
   f=norm(cross(sub(t[1],t[0]),sub(t[2],t[0])))
   refs=[]
   for p in t:
    n=norm(ns[p]) if smooth else f
    if n not in normals:normals[n]=len(normals)+1
    refs.append((vs[p],normals[n]))
   face.append(refs)
  with open(path,'w',encoding='ascii') as f:
   f.write('o RayonFittedEnamelSink\ns 1\n')
   for p in vs:f.write('v %.6f %.6f %.6f\n'%(p[0],-p[1],p[2]))
   for n in normals:f.write('vn %.6f %.6f %.6f\n'%(n[0],-n[1],n[2]))
   for t in face:f.write('f '+' '.join('%d//%d'%t[i] for i in (0,2,1))+'\n')
def material(name,color,rough,spec,metal):
 a=A.load_asset(D+'/'+name) if A.does_asset_exist(D+'/'+name) else T.create_asset(name,D,u.Material,u.MaterialFactoryNew())
 M.delete_all_material_expressions(a)
 n=props(M.create_material_expression(a,u.MaterialExpressionConstant3Vector,-375,-180),constant=u.LinearColor(*color,1.0))
 assert M.connect_material_property(n,'',u.MaterialProperty.MP_BASE_COLOR)
 for i,(v,k) in enumerate([(rough,'ROUGHNESS'),(spec,'SPECULAR'),(metal,'METALLIC')]):
  s=props(M.create_material_expression(a,u.MaterialExpressionConstant,-320,60+i*90),r=v)
  assert M.connect_material_property(s,'',getattr(u.MaterialProperty,'MP_'+k))
 M.recompile_material(a);assert A.save_loaded_asset(a,False)
 return a
def native(n,mesh,mat,smooth=True):
 path=os.path.join(DIR,n+'.obj');mesh.write(path,smooth)
 o=props(u.FbxImportUI(),import_mesh=True,import_as_skeletal=False,import_materials=False,import_textures=False)
 props(o.static_mesh_import_data,auto_generate_collision=False,combine_meshes=True,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
 t=props(u.AssetImportTask(),filename=path,destination_path=D,destination_name=n,automated=True,replace_existing=True,save=False,options=o)
 T.import_asset_tasks([t]);assert len(t.imported_object_paths)==1
 m=A.load_asset(t.imported_object_paths[0]);m.set_material(0,mat)
 sm=u.EditorStaticMeshLibrary;sm.remove_collisions(m);assert sm.get_simple_collision_count(m)==0
 s=sm.get_lod_build_settings(m,0);props(s,recompute_normals=False,recompute_tangents=False);sm.set_lod_build_settings(m,0,s)
 assert A.save_loaded_asset(m,False)
 b=m.get_bounding_box();log('MESH '+n+' '+str((xyz(b.min),xyz(b.max),len(mesh.f))))
 return m
NAMES=['ContinuousWorktop','LaminateEdge','RecessedEnamelBowl','DrainFlange','DrainDepth','CabinetWell']
def build():
 formica=material('M_SinkFormicaWarm',(.436,.349,.249),.56,.29,0.)
 edge=material('M_SinkLaminateEdge',(.240,.174,.112),.59,.23,0.)
 ceramic=material('M_SinkOldIvoryEnamel',(.698,.678,.594),.51,.32,0.)
 metal=material('M_SinkDrainBrushedSteel',(.296,.282,.242),.43,.34,.58)
 dark=material('M_SinkDrainDepth',(.026,.024,.021),.79,.15,0.)
 # The hidden stock collider would occlude the recessed bowl if its old top were rendered.
 # Only the visible cabinet skin is consequently reconstructed as a genuine open-top box.
 paint=A.load_asset('/Game/Rayon1992/Materials/WalkupArt/M_Art_galley_oilpaint_joinery');assert paint
 # Original sideboard-size-in-game envelope: 54 x 90 cm, top z=359.0.
 o0=ring((26.35,44.30),1.22,88.50,(0,0))
 o1=ring((27.00,45.00),1.35,87.85,(0,0))
 o2=ring((27.00,45.00),1.35,84.32,(0,0))
 o3=ring((26.36,44.34),1.22,83.50,(0,0))
 hole=ring((19.18,23.14),5.78,88.50)
 top=Mesh();top.ann(o0,hole);top.ann(o1,o0)
 lam=Mesh();lam.ann(o3,o2);lam.ann(o2,o1)
 # No flat fill or water sheet: radius decreases into sloped sides and true well.
 bowl=Mesh()
 r0=ring((19.93,24.1),5.87,88.50)
 r1=ring((19.96,24.07),5.83,89.25)
 r2=ring((19.60,23.75),5.80,89.72)
 r3=ring((18.55,22.62),5.72,89.68)
 r4=ring((17.86,21.94),5.64,88.75)
 r5=ring((17.54,21.62),5.60,86.05)
 r6=ring((15.87,19.40),5.47,80.40)
 r7=ring((14.54,17.92),5.45,77.35)
 r8=ring((12.75,16.56),5.50,76.54)
 r9=ring((10.18,13.43),5.18,76.30)
 r10=circle(2.40,76.00)
 r11=circle(1.40,75.88)
 rs=[r0,r1,r2,r3,r4,r5,r6,r7,r8,r9,r10,r11]
 for a,b in zip(rs,rs[1:]):bowl.ann(a,b)
 flange=Mesh()
 fr=[circle(2.42,76.01),circle(2.28,76.24),circle(1.60,76.26),circle(1.41,76.03),circle(1.35,75.63),circle(1.31,74.77)]
 for a,b in zip(fr,fr[1:]):flange.ann(a,b)
 drain=Mesh(); rec=circle(1.31,74.72)
 ctr=(MID[0],MID[1],74.66)
 for i in range(Q):drain.tri(rec[i],rec[(i+1)%Q],ctr)
 case=Mesh()
 # Exact sides fit behind the original cabinet fronts; no visible sheet crossing the sink opening.
 for c,s in [((-25.70,0,42.15),(1.6,86,84.3)),((25.70,0,42.15),(1.6,86,84.3)),((0,-42.25,42.15),(51.2,1.5,84.3)),((0,42.25,42.15),(51.2,1.5,84.3)),((0,0,1.0),(51.2,83.6,2.0))]:case.box(c,s)
 return [native('SM_FittedSink_'+n,m,a,s) for n,m,a,s in [
  ('ContinuousWorktop',top,formica,True),('LaminateEdge',lam,edge,True),('RecessedEnamelBowl',bowl,ceramic,True),
  ('DrainFlange',flange,metal,True),('DrainDepth',drain,dark,True),('CabinetWell',case,paint,False)]]
def reloaded():return [A.load_asset(D+'/SM_FittedSink_'+n) for n in NAMES]
def dress(meshes):
 assert len(meshes)==6 and all(meshes)
 body=None;remove=[];k=0
 for a in E.get_all_level_actors():
  n=a.get_actor_label()
  if n.startswith(TAG):E.destroy_actor(a)
  elif n==BODY:body=a
  elif n=='GalleyEnamelSink' or n.startswith('Galley - Formica sink surround '):remove.append(a)
 assert body and len(remove)==5,[a.get_actor_label() for a in remove]
 c=body.static_mesh_component;b,e=body.get_actor_bounds(True)
 assert xyz(b)==(-385.,203.,312.25) and xyz(e)==(26.5,43.,42.25) and str(c.get_collision_profile_name())=='BlockAll'
 for a in remove:
  assert str(a.static_mesh_component.get_collision_profile_name())=='NoCollision'
  E.destroy_actor(a)
 c.set_visibility(False,True);props(c,cast_shadow=False)
 for m,n in zip(meshes,NAMES):
  a=E.spawn_actor_from_class(u.StaticMeshActor,u.Vector(*PIVOT),u.Rotator(),False);a.set_actor_label(TAG+n)
  s=a.static_mesh_component;s.set_static_mesh(m);s.set_collision_profile_name('NoCollision')
  b,e=a.get_actor_bounds(False);log('ACTOR '+n+' '+str((xyz(b),xyz(e))))
 assert str(c.get_collision_profile_name())=='BlockAll' and not c.get_editor_property('visible')
if __name__=='__main__':
 if os.environ.get('RAYON_SINK_BUILD_MODE')=='assets':build();log('ASSETS_PASS')
 else:
  assert E.load_level(MAP)
  dress(reloaded());assert E.save_current_level();log('SAVE_PASS')

