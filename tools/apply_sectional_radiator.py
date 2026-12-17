"""Original 6-section iron kitchen radiator; no collision, light or window changes."""
import math, os, unreal as u
E=u.EditorLevelLibrary; A=u.EditorAssetLibrary; M=u.MaterialEditingLibrary; T=u.AssetToolsHelpers.get_asset_tools()
D='/Game/Rayon1992/Props/Kitchen/SectionalRadiator'
MAP='/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox'
assert 'rayon-radiator-day' in u.Paths.project_dir().lower()
DIR=r'C:/CityRunnerStudio/rayon-radiator-day/Source';os.makedirs(DIR,exist_ok=True)
PIVOT=(-141.,242.,317.)
LABEL='Galley - original sectional cast iron radiator'
OLD=('Galley - window radiator curved section','Galley - window radiator header','Galley - window radiator service pipe')
def props(o,**kw):
 for k,v in kw.items():o.set_editor_property(k,v)
 return o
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
   f.write('o RayonSectionalRadiator\ns 1\n')
   for x,y,z in vs:f.write('v %.6f %.6f %.6f\n'%(x,-y,z))
   for x,y,z in ns:f.write('vn %.6f %.6f %.6f\n'%(x,-y,z))
   for t in self.f:f.write('f '+' '.join('%d//%d'%(vs[t[i][0]],ns[t[i][1]]) for i in (0,2,1))+'\n')

def loft(m,c,profile,count,axis):
 # Shared analytical normals for ellipsoidal sections; bevels built in the profiles.
 def tr(x,y,z):return (z,x,y) if axis=='x' else (x,y,z)
 def v(x,y,z):return tuple(q+t for q,t in zip(c,tr(x,y,z)))
 rows=[]
 for i,(z,rx,ry) in enumerate(profile):
  lo,hi=profile[max(0,i-1)],profile[min(len(profile)-1,i+1)]
  dx=(hi[1]-lo[1])/(hi[0]-lo[0]);dy=(hi[2]-lo[2])/(hi[0]-lo[0])
  r=[]
  for j in range(count):
   t=math.tau*j/count; a,b=math.cos(t),math.sin(t)
   r.append((v(a*rx,b*ry,z),unit(tr(a/rx,b/ry,-a*a*dx/rx-b*b*dy/ry))))
  rows.append(r)
 for i in range(len(rows)-1):
  for j in range(count):
   k=(j+1)%count;t=math.tau*(j+.5)/count;n=tr(math.cos(t),math.sin(t),0)
   m.quad(rows[i][j],rows[i][k],rows[i+1][k],rows[i+1][j],n)
 for i,g in ((0,-1),(-1,1)):
  z=profile[i][0];n=tr(0,0,g);mid=(v(0,0,z),n)
  for j in range(count):
   a=(rows[i][j][0],n);b=(rows[i][(j+1)%count][0],n)
   e=cross(d(a[0],mid[0]),d(b[0],mid[0]))
   m.f.append((mid,a,b) if sum(q*t for q,t in zip(e,n))>0 else (mid,b,a))
def build():
 a=T.create_asset('M_SectionalIronPaint',D,u.Material,u.MaterialFactoryNew()) if not A.does_asset_exist(D+'/M_SectionalIronPaint') else A.load_asset(D+'/M_SectionalIronPaint')
 M.delete_all_material_expressions(a)
 n=props(M.create_material_expression(a,u.MaterialExpressionConstant3Vector,-340,0),constant=u.LinearColor(.49,.446,.357,1.))
 assert M.connect_material_property(n,'',u.MaterialProperty.MP_BASE_COLOR)
 for i,(k,v) in enumerate([('ROUGHNESS',.62),('METALLIC',0.),('SPECULAR',.29)]):
  n=props(M.create_material_expression(a,u.MaterialExpressionConstant,-340,140+i*90),r=v)
  assert M.connect_material_property(n,'',getattr(u.MaterialProperty,'MP_'+k))
 M.recompile_material(a);assert A.save_loaded_asset(a,False)
 m=Mesh()
 # Two smooth front/back channels per cast section, visually joined at the narrow
 # upper and lower ports. Keep original six 12cm center spacings.
 for x in (-35,-23,-11,1,13,25):
  for y in (-2.9,2.9):
   loft(m,(x,y,0),[(-37.9,.85,.67),(-37,2.30,1.50),(-34,3.55,2.27),(-30,4.27,2.57),(-25,4.01,2.47),(-20,2.95,2.15),(-13,2.65,2.06),(13,2.65,2.06),(20,2.95,2.15),(25,4.01,2.47),(30,4.27,2.57),(34,3.55,2.27),(37,2.30,1.50),(37.9,.85,.67)],12,'z')
  for z in (-30,30):
   loft(m,(x,0,z),[(-4.25,2.5,2.53),(-2.2,3.50,3.25),(2.2,3.50,3.25),(4.25,2.5,2.53)],12,'x')
 for z in (-30,30):
  loft(m,(0,0,z),[(x,r,r) for x,r in [(-41.8,1.77),(-41.1,2.33),(-38.3,2.35),(-37.9,1.88),(30.0,1.88),(30.4,2.36),(33.5,2.36),(34.5,1.6)]],12,'x')
 # The existing narrow vertical service run stays within its old extents.
 loft(m,(33,2,0),[(z,r,r) for z,r in [(-43.8,1.54),(-32.8,1.54),(-32.15,1.79),(-28.5,1.79),(-27.9,1.54),(27.9,1.54),(28.5,1.79),(32.15,1.79),(32.8,1.54),(43.8,1.54)]],12,'z')
 path=os.path.join(DIR,'SM_RayonSectionalRadiator.obj');m.write(path)
 o=props(u.FbxImportUI(),import_mesh=True,import_as_skeletal=False,import_materials=False,import_textures=False)
 props(o.static_mesh_import_data,auto_generate_collision=False,combine_meshes=True,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
 t=props(u.AssetImportTask(),filename=path,destination_path=D,destination_name='SM_RayonSectionalRadiator',automated=True,replace_existing=True,save=False,options=o)
 T.import_asset_tasks([t]);assert len(t.imported_object_paths)==1
 mesh=A.load_asset(t.imported_object_paths[0]);mesh.set_material(0,a)
 sm=u.EditorStaticMeshLibrary;sm.remove_collisions(mesh);assert sm.get_simple_collision_count(mesh)==0
 s=sm.get_lod_build_settings(mesh,0);props(s,recompute_normals=False,recompute_tangents=False);sm.set_lod_build_settings(mesh,0,s)
 assert A.save_loaded_asset(mesh,False)
 u.log('RADIATOR_ASSET_PASS {} triangles, one static mesh and one opaque constant paint material'.format(len(m.f)))
 return mesh
def dress(mesh):
 old=[a for a in E.get_all_level_actors() if a.get_actor_label().startswith(OLD)]
 assert len(old)==9,[(a.get_actor_label(),xyz(a.get_actor_location())) for a in old]
 mins=[];maxs=[]
 for a in old:
  c=a.static_mesh_component;center,extent=a.get_actor_bounds(False)
  lo=tuple(s-t for s,t in zip(xyz(center),xyz(extent))); hi=tuple(s+t for s,t in zip(xyz(center),xyz(extent)))
  mins.append(lo);maxs.append(hi)
  u.log('RADIATOR_ORIG {} {} {} {}'.format(a.get_actor_label(),lo,hi,c.get_collision_profile_name()))
 lo=tuple(min(e[i] for e in mins) for i in range(3));hi=tuple(max(e[i] for e in maxs) for i in range(3))
 b=mesh.get_bounding_box()
 assert all(PIVOT[i]+xyz(b.min)[i]>=lo[i]-.07 and PIVOT[i]+xyz(b.max)[i]<=hi[i]+.07 for i in range(3)),(lo,hi,xyz(b.min),xyz(b.max))
 for a in old:
  c=a.static_mesh_component;c.set_visibility(False,True);props(c,cast_shadow=False)
 n=E.spawn_actor_from_class(u.StaticMeshActor,u.Vector(*PIVOT),u.Rotator(),False)
 n.set_actor_label(LABEL);c=n.static_mesh_component;c.set_static_mesh(mesh);c.set_collision_profile_name('NoCollision')
 assert str(c.get_collision_profile_name())=='NoCollision'
 u.log('RADIATOR_DRESS_PASS old actors unchanged except hidden/no shadows; single visual mesh within old envelope')
 return n
if __name__=='__main__':build()
