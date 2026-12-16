"""Ground vestibule aligned to the existing lower flight, and a non-blocking Flat 24 rebate."""
import math,os,sys,traceback,unreal
sys.dont_write_bytecode=True
sys.path.insert(0,os.path.dirname(os.path.realpath(__file__)))
import refine_feedback_finish as F
E=unreal.EditorLevelLibrary;V=unreal.Vector;R=unreal.Rotator
M=F.MAP
def need(x,m):return F.need(x,m)
def nd(o):return o.get_actor_label()
def existing_mat(t):return F.load(t)
def actor(name,p,d,mat,solid=True,shade=True):
    a=need(E.spawn_actor_from_class(unreal.StaticMeshActor,V(*p),R()),name)
    a.set_actor_label(name);a.set_folder_path(unreal.Name("Straight ground vestibule and Flat 24 frame"))
    c=a.static_mesh_component;c.set_static_mesh(F.CUBE);c.set_material(0,mat)
    c.set_collision_profile_name("BlockAll" if solid else "NoCollision")
    c.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS if solid else unreal.CollisionEnabled.NO_COLLISION)
    F.put(c,"cast_shadow",shade)
    a.set_actor_scale3d(V(*(l/100. for l in d)))
    return a
def remove(a):need(E.destroy_actor(a),"Retire "+nd(a))
def xy(a,x,y):
    o=a.get_actor_location();a.set_actor_location(V(x,y,o.z),False,True)
def move(a,x,y,z):
    a.set_actor_location(V(x,y,z),False,True)
def size(a,x,y,z):
    a.set_actor_scale3d(V(x/100.,y/100.,z/100.))
def bounds(a):
    p,e=a.get_actor_bounds(False);return p-e,p+e
def paint_opening():
    return F.material("vestibule_period_entry_gray",(.096,.123,.115),.93,.19)
def flat24(aset):
    leaf=aset["Entry door wooden leaf"]
    leafBody=leaf.static_mesh_component
    need(leafBody.is_simulating_physics(),"Keep existing outward push, spring and clearance")
    lo,hi=bounds(leaf)
    unreal.log("RAYON_ENTRY_BEFORE_LEAF min=%s max=%s"%(lo,hi))
    for n,a in aset.items():
        if n in ("Door wall north","Door wall south","Door lintel") or n.startswith(("Flat 24 revised - stained casing","Flat 24 revised - matching stained")):
            q,e=bounds(a);unreal.log("RAYON_ENTRY_EXISTING_FRAME %s %s %s"%(n,q,e))
    m=F.material("flat24_rabbet_stained_wood",(.135,.090,.062),.91,.18)
    felt=F.material("flat24_rabbet_dark_felt",(.071,.063,.054),.98,.04)
    # The solid door leaf swings toward positive X. Both fixed stops are just inside the shut
    # leaf; their look overlaps its edges when viewed straight on, but never its physical collider.
    x=min(8.0,lo.x-3.25)
    for side,y0,y1 in (("hinge",-66.3,lo.y+1.9),("latch",hi.y-2,66.3)):
        need(y1-y0>3.5 and y1-y0<31.0,"Frame stop must be a narrow architectural piece")
        a=actor("Flat 24 fixed "+side+" timber rabbet",(x,(y0+y1)/2.,380),(4.4,y1-y0,218),m,False,True)
        lo2,hi2=bounds(a)
        need(hi2.x<lo.x-.6,"Stop must remain behind the moving leaf, no shared plane")
        edge=y1+.15 if side=="hinge" else y0-.15
        actor("Flat 24 "+side+" weather felt",(x+1.8,edge,379),(1.15,1.1,213),felt,False,False)
    h=max(hi.z-1,486.5)
    actor("Flat 24 fixed upper closing stop",(x,0,(h+494)*.5),(4.35,129,494-h),m,False,True)
    unreal.log("RAYON_ENTRY_RABBET_PASS fixed visual stops, preserved swing and collision")
def vestibule(aset,all):
    plaster=existing_mat("stairwall_integrated_paint")
    gray=paint_opening(); trim=existing_mat("darkwood")
    apron=existing_mat("asphalt"); ceiling=existing_mat("cement")
    names={"Vestibule end wall","Outside doorway left","Outside doorway right","Outside doorway lintel","Outside doorway open leaf","Outside canopy"}
    items=[(nd(a),a) for a in all]
    for name in names:remove(aset[name])
    n19=0;n20=0;n17=0
    for n,a in items:
        if n.startswith("Flat 19 -"):remove(a);n19+=1
        elif n.startswith("Flat 17 -"):
            p=a.get_actor_location();xy(a,p.x-47,p.y);n17+=1
        elif n.startswith("Flat 20 -"):
            p=a.get_actor_location();r=a.get_actor_rotation()
            xy(a,171-p.y,-95+(p.x-11))
            a.set_actor_rotation(R(r.roll,r.pitch,r.yaw+90),True);n20+=1
    need(n19>=8 and n20>=8 and n17>=8,"Remove exactly the extra complete flat and side-facing neighbours")
    # Same center (Y=220) from apron through both portals to the foot of the retained B flight.
    line=220;low=154;high=286
    actor("Ground straight vestibule - closed old side opening",(-111,318,125),(222,16,250),plaster)
    for name,lo,hi in (("south",125,low),("north",high,315)):
        actor("Ground straight outer portal - "+name,(-221,(lo+hi)*.5,125),(20,hi-lo,250),plaster)
    actor("Ground straight outer portal - masonry header",(-221,line,229.5),(20,132,41),plaster)
    for y in (low+2.2,high-2.2):
        actor("Ground straight outer portal - steel painted cheek",(-221.5,y,104.5),(23,4.3,209),gray)
    actor("Ground straight outer portal - steel head",(-221.5,line,209),(23,132,4.0),gray)
    # Keep the exterior leaf in its visual open state as before, but swivel its fixed placement
    # to the perimeter of the modernised threshold. Do not place it inside the walk axis.
    actor("Ground straight outer portal - open steel leaf",(-256,291.5,105),(66,5.0,210),gray)
    actor("Ground straight outer portal - steel door edge reveal",(-257,294.4,105),(63,1.1,204),gray,False)
    actor("Ground straight outer portal - worn steel handle",(-278,289,102),(9,2.5,3.4),trim,False)
    actor("Ground straight canopy",(-257,220,245.5),(86,158,15),ceiling)
    actor("Ground straight access apron",(-354.5,227.5,-13),(265,175,26),apron)
    for n in ("Landing - sleepy vestibule bulb","Landing - vestibule bulb mount","Landing - vestibule bare bulb"):
        o=aset[n];xy(o,-124,220)
    moved=aset["Flat 20 - closed leaf"].get_actor_location()
    need(moved.y<-75 and moved.x>165,"Flat 20 should be side-facing, not across a portal")
    unreal.log("RAYON_STRAIGHT_GROUND_PASS no flat19, side entries, aligned portals y220 and new apron meets old courtyard at y315 (%d retired actors)"%n19)
def run():
    need(E.load_level(M),"Open native map")
    a=E.get_all_level_actors();d={nd(x):x for x in a}
    need("Ground straight canopy" not in d,"Do not double apply")
    F.CUBE=need(unreal.load_asset("/Engine/BasicShapes/Cube.Cube"),"Unit cube")
    flat24(d);vestibule(d,a)
    need(E.save_current_level(),"Save scoped doors and vestibule")
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
    unreal.log("RAYON_STRAIGHT_ENTRY_BUILD_PASS")
if __name__=="__main__":
    try:run()
    except Exception:unreal.log_error(traceback.format_exc());raise
