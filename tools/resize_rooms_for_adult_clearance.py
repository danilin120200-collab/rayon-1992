"""Bolder grown-up room layout after d45523f; no exterior moves or animated fixtures."""
import math,os,sys,traceback,unreal
sys.dont_write_bytecode=True
sys.path.insert(0,os.path.dirname(os.path.realpath(__file__)))
import refine_feedback_finish as F
E=unreal.EditorLevelLibrary;V=unreal.Vector;R=unreal.Rotator
MP=unreal.MaterialProperty.MP_BASE_COLOR
def need(v,m):return F.need(v,m)
def move(a,p):a.set_actor_location(V(*p),False,True)
def shift(a,dx=0,dy=0,dz=0):
 p=a.get_actor_location();move(a,(p.x+dx,p.y+dy,p.z+dz))
def scale(a,x=None,y=None,z=None):
 s=a.get_actor_scale3d()
 a.set_actor_scale3d(V(s.x if x is None else x/100.,s.y if y is None else y/100.,s.z if z is None else z/100.))
def bounds(a):
 c,e=a.get_actor_bounds(False);return c-e,c+e
def rep(m,subs):
 a=F.load(m);c=F.ED.get_material_property_input_node(a,MP)
 need(isinstance(c,unreal.MaterialExpressionCustom),m+" must remain single-surface HLSL")
 s=c.get_editor_property("code")
 for old,new in subs:
  need(old in s,"Expected marker not found in "+m+": "+old)
  s=s.replace(old,new)
 F.put(c,"code",s);F.ED.recompile_material(a);need(F.LIB.save_loaded_asset(a,False),"Save "+m)
def stool_leg(n,p,q,m):
 x,y,z=(q[i]-p[i] for i in range(3));L=math.sqrt(x*x+y*y+z*z)
 a=F.shape(n,tuple((p[i]+q[i])*.5 for i in range(3)),(3.35,3.35,L),m,mesh=CYL,shadow=True)
 c=a.static_mesh_component;c.set_collision_profile_name("NoCollision");c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
 a.set_actor_rotation(R(0,math.degrees(math.atan2(math.hypot(x,y),z)),math.degrees(math.atan2(y,x))+180),True)
 return a
def kitchen(d,items):
 west=d["Galley revised - west partition"];move(west,(-422,146.5,395));scale(west,y=207)
 south=d["Galley revised - west hall side"];move(south,((-428.5-217)*.5,43,395));scale(south,x=211.5)
 for n,a in items:
  if n in ("Galley revised - east hall side","Galley revised - lintel over 120cm opening","Galley revised - timber head trim") or n.startswith("Galley revised - timber arch upright"):shift(a,dy=-12)
  if n.startswith(("Galley - painted lower cabinet","Galley - kick toe recess","Galley - sink cabinet front","Galley - cabinet iron pull",
       "Galley - Formica sink surround","GalleyEnamelSink","Galley - wet worktop tiled splashback",
       "Apartment - galley sink swan spout","Galley - sink faucet","Galley - tap handles")):shift(a,dx=-30)
  if n.startswith(("Galley revised - rounded Formica table","Galley revised - splayed wooden table leg","Apartment - cup","Apartment - tea surface")):shift(a,dx=-52,dy=-5)
  if n.startswith("Galley revised - stool leg"):need(E.destroy_actor(a),"Remove tiny former stool support")
  if n.startswith(("Apartment - sofa ","Apartment - cushion welt","Apartment - rolled sofa arm")):
   p=a.get_actor_location();move(a,(-526+(p.x+505)*.91,p.y,p.z))
   s=a.get_actor_scale3d();a.set_actor_scale3d(V(s.x*.91,s.y,s.z))
  if n.startswith(("Apartment - thin timber picture frame","Apartment - flat aged mounting card","Apartment - matte flat picture print")):shift(a,dx=-21)
  if n.startswith(("Apartment - 1990s CRT","Apartment - TV cupboard","Apartment - TV cabinet drawer pull")):shift(a,dx=-21)
 stool=d["Galley revised - round tucked stool"];move(stool,(-290,110,312.75));scale(stool,x=37,y=37,z=4.5);F.put(stool.static_mesh_component,"can_character_step_up_on",unreal.CanBeCharacterBase.ECB_NO)
 for i,(x,y) in enumerate(((-12,-8),(10,-9),(0,12))):
  stool_leg("Galley original - adult stool tapered support %d"%i,(-290+x*1.16,110+y*1.16,270),(-290+x,110+y,311.0),F.load("oldwood"))
 rep("flat24_continuous_floor_zones",[("Pos.x>-389","Pos.x>-422"),("Pos.y>55","Pos.y>43"),("Pos.y<-85 && Pos.x>-247","Pos.y<-76 && Pos.x>-389")])
 lo,hi=bounds(stool);table=bounds(d["Galley revised - rounded Formica table"])[1]
 wall=bounds(west)[1];front=bounds(south)[1];area=((-10)-wall.x)*(250-front.y)/10000.
 need(8.0<area<8.4 and abs(hi.z-315)<.1 and abs(hi.x-lo.x-37)<.1 and abs(table.z-345)<.1 and lo.x-table.x>15.0,"Target adult room scale")
 unreal.log("RAYON_ROOM_GROWN_KITCHEN %.2fm2 stool=45 high 37 wide table=75 high"%(area,))
def bath(d,items):
 west=d["Bath revised - west"];move(west,(-389,-163,395));scale(west,y=174)
 panel=d["Bath revised - hall separation west"];dy=-76-panel.get_actor_location().y
 move(panel,((-395.5-160)*.5,-76,395));scale(panel,x=235.5)
 for n,a in items:
  if n.startswith(("Bath revised - hall separation east","Bath revised - header","Bath revised - painted frame upright","Bath revised - square head casing",
                   "Apartment - wooden coat rack","Apartment - coat hook","Apartment - slotted coat strip screw","Apartment - original soft hanging jacket",
                   "Apartment - jacket ribbing")):shift(a,dy=dy)
  if n.startswith(("Apartment - entry shoe bench","Apartment - grounded shoe-bench support")):
   q=a.get_actor_location();move(a,(q.x,-55.5,q.z));scale(a,y=26.)
  if n.startswith("Apartment - shoe "):
   q=a.get_actor_location();move(a,(-246 if "shoe 1 " in n else -223,-54,q.z))
  if n.startswith(("SanuzelCompactEnamelBath","Sanuzel - bath","Sanuzel - curved bath","Sanuzel - blue enamel soap","Sanuzel - soap bar")):
   p=a.get_actor_location();move(a,(-291+(p.x+180)*1.23,-211+(p.y+222),p.z))
   if n.startswith("SanuzelCompactEnamelBath"):
    s=a.get_actor_scale3d();a.set_actor_scale3d(V(s.x*1.23,s.y,s.z))
  if n.startswith(("SanuzelPorcelainPan","Sanuzel - pan water trap")):shift(a,dx=-70,dy=2)
  if n.startswith(("Sanuzel - glazed flush cistern","Sanuzel - cistern lid","Sanuzel - exposed flush pipe","Sanuzel - cistern flush lever")):shift(a,dx=-73,dy=5)
  if n.startswith(("SanuzelWashBasin","Sanuzel - sink pedestal drain","Sanuzel - steel basin","Sanuzel - mirrored oak frame","Sanuzel - reflective dark mirror",
                   "Sanuzel - towel rail","Sanuzel - folded hand towel")):
   q=a.get_actor_location();r=a.get_actor_rotation()
   move(a,(-362.5-(q.x+30),-125-(q.y+164),q.z))
   a.set_actor_rotation(R(r.roll,r.pitch,r.yaw+180),True)
  if n.startswith(("Sanuzel - frosted ceiling light socket","Sanuzel - frosted lamp","Sanuzel - yellowish ceiling practical")):shift(a,dx=-36,dy=-4)
 board=d["Apartment - wooden coat rack"];bl,bh=bounds(board);_,front=bounds(panel)
 need(bl.y<front.y<bh.y,"Keep the accepted wooden coat strip mounted on the correct new face")
 for tag in ("Apartment - entry shoe bench","Apartment - shoe 1 leather upper","Apartment - shoe 2 leather upper"):
  qlo,qhi=bounds(d[tag]);need(qlo.y>front.y-.25,tag+" protrudes through the bath partition")
 lining=d["Sanuzel - glazed south service lining"];o=lining.get_actor_location();move(lining,(-197.45,o.y,o.z));scale(lining,x=369.9)
 rep("bath_room_vs_living_partition",[("Pos.x<-241.1","Pos.x<-383.1"),("Pos.y>-91.55","Pos.y>-82.55")])
 # West wetted interior X is -382.5. A missed decimal here would expose side-jamb tile.
 rep("bath_room_vs_hall_partition",[("Pos.y>-90.9","Pos.y>-81.9"),("Pos.x<-240.55","Pos.x<-382.55")])
 leaf=d["Bath revised - hinged oil-painted wooden leaf"]
 pivot=(-46,-85,374);rest=-90.0;center=-135.5;r=50.5
 a=math.radians(rest);p=(pivot[0]+r*math.cos(a),pivot[1]+r*math.sin(a),pivot[2])
 move(leaf,p);leaf.set_actor_rotation(R(0,0,rest),True)
 hinge=d["Bath revised - real hinge"];move(hinge,pivot)
 c=hinge.get_component_by_class(unreal.PhysicsConstraintComponent)
 c.set_angular_twist_limit(unreal.AngularConstraintMotion.ACM_LIMITED,45.5)
 b=math.radians(center)
 c.set_constraint_reference_position(unreal.ConstraintFrame.FRAME2,V(*pivot))
 c.set_constraint_reference_orientation(unreal.ConstraintFrame.FRAME2,V(0,0,1),V(-math.sin(b),math.cos(b),0))
 for n,o in items:
  if n.startswith(("SanuzelCompactEnamelBath","SanuzelPorcelainPan","SanuzelWashBasin")) and " collision" in n:
   c=o.static_mesh_component
   F.put(c,"can_character_step_up_on",unreal.CanBeCharacterBase.ECB_NO)
 tl,th=bounds(d["SanuzelCompactEnamelBath"]);pl,ph=bounds(d["SanuzelPorcelainPan"]);sl,sh=bounds(d["SanuzelWashBasin"])
 westface=bounds(west)[1].x;southface=bounds(lining)[1].y
 need(tl.x>westface+8 and tl.y>southface+.6 and th.x-tl.x>140.0,"Bath clips or scaled wrong axis")
 need(th.x+45<pl.x and sh.x+170<pl.x and th.y+27<sl.y,"Pan/basin access/foot volume overlaps bathroom fixture bodies")
 area=((-12.)-westface)*((-82.5)-southface)/10000.
 need(area>5.85,"Large bathroom size was not achieved")
 unreal.log("RAYON_ROOM_GROWN_BATH %.2fm2 tub=%.1fcm tub_pan_gap=%.1fcm pan_sink_horizontal_gap=%.1fcm"%(area,th.x-tl.x,pl.x-th.x,pl.x-sh.x))
def run():
 global CYL
 need(E.load_level(F.MAP),"Open prepared straight architecture without changing outside")
 items=[(x.get_actor_label(),x) for x in E.get_all_level_actors()];d=dict(items)
 need("Ground straight canopy" in d and "Flat 24 moving hinge sealing lip" in d and "Galley original - adult stool tapered support 0" not in d,"Wrong room checkpoint")
 F.CUBE=need(unreal.load_asset("/Engine/BasicShapes/Cube.Cube"),"Cube")
 CYL=need(unreal.load_asset("/Engine/BasicShapes/Cylinder.Cylinder"),"Cylinder")
 kitchen(d,items);bath(d,items)
 need(E.save_current_level(),"Save genuinely larger rooms")
 unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
 unreal.log("RAYON_ROOM_GROWN_BUILD_PASS")
if __name__=="__main__":
 try:run()
 except Exception:unreal.log_error(traceback.format_exc());raise
