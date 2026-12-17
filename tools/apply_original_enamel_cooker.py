"""Original counter-height enamel cooker art; no functional gas or changes to original collision."""
import math,os,tempfile,unreal as u
E=u.EditorLevelLibrary; A=u.EditorAssetLibrary; M=u.MaterialEditingLibrary; T=u.AssetToolsHelpers.get_asset_tools()
D='/Game/Rayon1992/Props/Kitchen/OriginalEnamelCooker'
MAP='/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox'
TAG='Galley - original enamel cooker / '
BODY='Galley - narrow enamel stove'
OLD=('Galley - black metal oven frame','Galley - oven inset glass','Galley - horizontal oven handle','Galley - stove selector knob','Galley - cast gas burner','Galley - burner ring support')
assert os.environ.get('RAYON_COOKER_SCRATCH')=='rayon-kitchen-day' and 'rayon-kitchen-day' in u.Paths.project_dir().lower()
DIR=os.path.join(tempfile.gettempdir(),'RayonOriginalEnamelCooker')
os.makedirs(DIR,exist_ok=True)
def props(a,**kw):
 for k,v in kw.items():a.set_editor_property(k,v)
 return a
def log(v):u.log('RAYON_ENAMEL '+str(v))
def xyz(v):return (v.x,v.y,v.z)
def d(a,b):return tuple(x-y for x,y in zip(a,b))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def unit(a):
 l=math.sqrt(sum(x*x for x in a))
 return tuple(x/max(1e-8,l) for x in a)
class Mesh:
 def __init__(self):self.f=[]
 def quad(self,a,b,c,d,n):
  e=cross(globals()['d'](b[0],a[0]),globals()['d'](c[0],a[0]))
  self.f.extend([(a,b,c),(a,c,d)] if sum(a*b for a,b in zip(e,n))>0 else [(a,c,b),(a,d,c)])
 def box(self,center,size,r):
  h=[v/2 for v in size]; r=min(r,min(h)*.78); inner=[v-r for v in h]
  grid=[((-v,v) if r<.13 else (-v,-v+r,v-r,v) if min(size)<2.4 else (-v,-v+r*.45,-v+r,v-r,v-r*.45,v)) for v in h]
  for axis in range(3):
   i,j=[a for a in range(3) if a!=axis]
   for g in (-1,1):
    points=[];face=[0,0,0];face[axis]=g
    for v in grid[i]:
     row=[]
     for w in grid[j]:
      p=[0,0,0];p[axis]=g*h[axis];p[i]=v;p[j]=w
      if r<.13:
       row.append((tuple(x+y for x,y in zip(p,center)),tuple(face)))
      else:
       b=[max(-s,min(s,q)) for q,s in zip(p,inner)];n=unit(d(p,b));row.append((tuple(m+c+n0*r for m,c,n0 in zip(b,center,n)),n))
     points.append(row)
    for k in range(len(grid[i])-1):
     for l in range(len(grid[j])-1):self.quad(points[k][l],points[k+1][l],points[k+1][l+1],points[k][l+1],face)
 def ring(self,c,axis,profile,count=24,flutes=0):
  def tr(a,b,w):return (a,w,-b) if axis=='y' else (a,b,w)
  points=[]
  for i,(z,r) in enumerate(profile):
   lo,hi=profile[max(0,i-1)],profile[min(len(profile)-1,i+1)]
   s=(hi[1]-lo[1])/max(.05,hi[0]-lo[0]); row=[]
   for j in range(count):
    t=math.tau*j/count; a,b=math.cos(t),math.sin(t)
    rr=r+(.07*math.cos(flutes*t) if flutes and r>2 else 0)
    pos=tr(a*rr,b*rr,z); row.append((tuple(x+y for x,y in zip(c,pos)),unit(tr(a,b,-s))))
   points.append(row)
  for i in range(len(points)-1):
   for j in range(count):
    a=math.tau*(j+.5)/count;n=tr(math.cos(a),math.sin(a),0)
    k=(j+1)%count;self.quad(points[i][j],points[i][k],points[i+1][k],points[i+1][j],n)
  for i,sgn in ((0,-1),(-1,1)):
   depth=profile[i][0];n=tr(0,0,sgn);mid=(tuple(x+y for x,y in zip(c,tr(0,0,depth))),n)
   row=[(p,n) for p,_ in points[i]]
   for j in range(count):
    a,b=row[j],row[(j+1)%count]
    angle=sum(x*y for x,y in zip(cross(d(a[0],mid[0]),d(b[0],mid[0])),n))
    self.f.append((mid,a,b) if angle>0 else (mid,b,a))
 def write(self,path):
  vs={}; ns={}
  for tri in self.f:
   for p,n in tri:
    if p not in vs:vs[p]=len(vs)+1
    if n not in ns:ns[n]=len(ns)+1
  with open(path,'w',encoding='ascii') as f:
   f.write('o OriginalEnamelCooker\ns 1\n')
   for x,y,z in vs:f.write('v %.6f %.6f %.6f\n'%(x,-y,z))
   for x,y,z in ns:f.write('vn %.6f %.6f %.6f\n'%(x,-y,z))
   for t in self.f:f.write('f '+' '.join('%d//%d'%(vs[t[i][0]],ns[t[i][1]]) for i in (0,2,1))+'\n')
def material(name,color,rough,metal):
 a=A.load_asset(D+'/'+name) if A.does_asset_exist(D+'/'+name) else T.create_asset(name,D,u.Material,u.MaterialFactoryNew())
 M.delete_all_material_expressions(a)
 n=props(M.create_material_expression(a,u.MaterialExpressionConstant3Vector,-375,-180),constant=u.LinearColor(*color,1.0))
 assert M.connect_material_property(n,'',u.MaterialProperty.MP_BASE_COLOR)
 for i,(v,k) in enumerate([(rough,'ROUGHNESS'),(metal,'METALLIC')]):
  s=props(M.create_material_expression(a,u.MaterialExpressionConstant,-320,60+i*90),r=v)
  assert M.connect_material_property(s,'',getattr(u.MaterialProperty,'MP_'+k))
 M.recompile_material(a);assert A.save_loaded_asset(a,False)
 return a
def native(n,mesh,mat):
 path=os.path.join(DIR,n+'.obj');mesh.write(path)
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
def build():
 ivory=material('M_EnamelIvory',(.72,.646,.515),.37,0.)
 dark=material('M_CastIronAndBakelite',(.048,.038,.032),.58,.14)
 silver=material('M_BrushedPeriodTrim',(.35,.326,.276),.38,.67)
 inset=material('M_OvenObservationDark',(.028,.023,.020),.26,.08)
 ink=material('M_OvenMarkingsCream',(.62,.54,.39),.72,0.)
 body=Mesh()
 body.box((0,.15,41.95),(44.8,42.6,83.9),2.15)
 body.box((0,0,83.85),(44.9,42.7,2.1),1.2) # rounded enameled top lip
 body.box((0,-22.05,69.0),(42.5,2.45,14.5),1.4) # recessed fascia
 body.box((0,-22.4,36.3),(41.1,3.8,46.6),2.60)
 body.box((0,-21.65,8.5),(40.2,2.5,11.1),1.4)
 controls=Mesh()
 controls.box((0,-24.30,35.6),(30.0,1.7,25.9),2.6) # dark gasket, not whole door
 controls.box((0,-27.9,52.9),(29.2,3.1,3.2),1.2)
 for x in (-12.5,12.5):controls.box((x,-25.5,52.9),(3.25,4.0,2.8),.9)
 for x in (-14,-4,5,14):
  controls.ring((x,-25.0,69.5),'y',[(-2.2,2.19),(-1.85,2.53),(.6,2.58),(1.2,2.42)],28,7)
 for x,s in [(-9,6.12),(8,5.43)]:
  for y in (-10,10):
   controls.ring((x,y,84.8),'z',[(.02,s-.3),(.35,s),(.85,s),(1.05,s-.34),(1.5,s-1.10)],26)
   controls.ring((x,y,86.55),'z',[(0,s-1.48),(.3,s-1.44),(.49,s-1.73)],24)
   for xx,yy in ((5.1,0),(-5.1,0),(0,5.1),(0,-5.1)):
    controls.box((x+xx,y+yy,87.70),(5.5,1.45,1.38) if xx else (1.45,5.5,1.38),.43)
    controls.box((x+xx*1.35,y+yy*1.35,86.30),(2.0,1.8,1.7),.67)
 chrome=Mesh()
 chrome.box((0,-23.32,61.05),(40.2,.52,.62),.22)
 chrome.box((0,-23.12,12.2),(32.4,.53,.74),.23)
 for x in (-17.4,17.4):chrome.box((x,-24.05,17.2),(2.35,.8,4.8),.35)
 for x in (-14,-4,5,14):chrome.ring((x,-23.64,69.5),'y',[(-.21,2.55),(.12,2.78),(.48,2.78)],26)
 chrome.box((17,-23.41,74),(7.0,.38,1.1),.18)
 glass=Mesh();glass.box((0,-25.20,35.6),(26.5,1.01,22.0),2.25)
 numbers=Mesh()
 for x in (-14,-4,5,14):
  numbers.box((x,-27.33,70.78),(.45,.19,.81),.09)
  for dx,dz in ((-3.1,1.0),(0,3.75),(3.0,1.05)):numbers.box((x+dx,-23.51,69.5+dz),(.35,.16,.50),.06)
 for x in (-3.15,-1.89,-.63,.63,1.89,3.15): numbers.box((x,-25.74,32.2),(.48,.11,.41),.04)
 return [native('SM_OriginalCooker_'+n,m,a) for n,m,a in [('Shell',body,ivory),('ControlsAndGrates',controls,dark),('Trim',chrome,silver),('ObservationWindow',glass,inset),('Markers',numbers,ink)]]
NAMES=['Shell','ControlsAndGrates','Trim','ObservationWindow','Markers']
def dress(meshes):
 assert len(meshes)==5 and all(meshes)
 body=None; remove=[]
 for a in E.get_all_level_actors():
  n=a.get_actor_label()
  if n.startswith(TAG):E.destroy_actor(a)
  elif n==BODY:body=a
  elif n in OLD:remove.append(a)
 assert body and len(remove)==19,len(remove)
 c=body.static_mesh_component; raw_pos=body.get_actor_location()
 assert xyz(raw_pos)==(-96.,226.,313.) and str(c.get_collision_profile_name())=='BlockAll'
 for a in remove:
  assert str(a.static_mesh_component.get_collision_profile_name())=='NoCollision'
  E.destroy_actor(a)
 c.set_visibility(False,True);props(c,cast_shadow=False)
 for m,name in zip(meshes,NAMES):
  a=E.spawn_actor_from_class(u.StaticMeshActor,u.Vector(-96,226,270.5),u.Rotator(),False);a.set_actor_label(TAG+name)
  s=a.static_mesh_component;s.set_static_mesh(m);s.set_collision_profile_name('NoCollision')
  b,e=a.get_actor_bounds(False);log('ACTOR '+name+' '+str((xyz(b),xyz(e))))
 if str(c.get_collision_profile_name())!='BlockAll':
  raise RuntimeError('Original collision changed')
 return body
if __name__=='__main__':
 if os.environ.get('RAYON_COOKER_BUILD_MODE')=='assets':build();log('ASSETS_PASS')
 else:
  assert E.load_level(MAP)
  dress([A.load_asset(D+'/SM_OriginalCooker_'+n) for n in NAMES]);assert E.save_current_level();log('SAVE_PASS')

