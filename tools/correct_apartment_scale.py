"""Apartment scale and mounting corrections for 46aad4a (UE4.27.2)."""
import math,os,sys,traceback,unreal
sys.dont_write_bytecode=True
sys.path.insert(0,os.path.dirname(os.path.realpath(__file__)))
import refine_feedback_finish as F
import build_original_entryway_props as P
E=unreal.EditorLevelLibrary
M=unreal.MaterialProperty.MP_BASE_COLOR
MAP=F.MAP
V=unreal.Vector
def need(o,m):return F.need(o,m)
def mesh(a):return a.get_component_by_class(unreal.StaticMeshComponent)
def xyz(q):return (q.x,q.y,q.z)
def move(a,x=None,y=None,z=None):
    p=a.get_actor_location()
    a.set_actor_location(V(p.x if x is None else x,p.y if y is None else y,p.z if z is None else z),False,True)
def shift(a,d):
    p=a.get_actor_location()
    move(a,p.x+d[0],p.y+d[1],p.z+d[2])
def size(a,x=None,y=None,z=None):
    s=a.get_actor_scale3d()
    a.set_actor_scale3d(V(s.x if x is None else x/100.,s.y if y is None else y/100.,s.z if z is None else z/100.))
def comp(o,cast):F.put(mesh(o),"cast_shadow",cast)
def kill(o):need(E.destroy_actor(o),"Remove stale "+o.get_actor_label())
def bound(a):
    p,e=a.get_actor_bounds(False)
    return p-e,p+e
def mat(n):return F.load(n)
def box(label,loc,d,m,oldmesh="/Engine/BasicShapes/Cube.Cube",cast=False):
    a=E.spawn_actor_from_class(unreal.StaticMeshActor,V(*loc),unreal.Rotator())
    need(a,label);a.set_actor_label(label);a.set_folder_path(unreal.Name("Apartment proportions"))
    c=mesh(a);c.set_static_mesh(need(unreal.load_asset(oldmesh),oldmesh));c.set_material(0,m)
    c.set_collision_profile_name("NoCollision");c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION);comp(a,cast)
    size(a,*d)
    return a
def axis_length(a,d,axis):
    s=list(xyz(a.get_actor_scale3d()));s[axis]=d/100.;a.set_actor_scale3d(V(*s))
def kitchen(a,items):
    # Enlarge the EXISTING kitchen toward the living room, not outward through the facade.
    w=a["Galley revised - west partition"];move(w,x=-389)
    west=a["Galley revised - west hall side"]
    move(west,x=(-395.5-217)*.5);size(west,x=178.5)
    zones=mat("flat24_continuous_floor_zones")
    hlsl=F.ED.get_material_property_input_node(zones,M)
    old=hlsl.get_editor_property("code");need("Pos.x>-323" in old,"Old floor zone plane")
    F.put(hlsl,"code",old.replace("Pos.x>-323","Pos.x>-389"))
    F.ED.recompile_material(zones);need(F.LIB.save_loaded_asset(zones,False),"Saved new continuous floor zone")
    sink_names=("Galley - painted lower cabinet","Galley - kick toe recess","Galley - sink cabinet front","Galley - cabinet iron pull",
                "Galley - Formica sink surround","GalleyEnamelSink","Galley - wet worktop tiled splashback",
                "Apartment - galley sink swan spout","Galley - sink faucet","Galley - tap handles")
    sofa_names=("Apartment - sofa ","Apartment - cushion welt","Apartment - rolled sofa arm","Apartment - family frame",
                "Apartment - flat family frame","Apartment - family picture","Apartment - flat picture art","Apartment - picture ",
                "Apartment - flat framed print","Apartment - age-stained print backing","Apartment - thin timber picture frame",
                "Apartment - flat aged mounting card","Apartment - matte flat picture print")
    for n,o in items:
        if n.startswith(sink_names):
            dz=0 if n.startswith(("Galley - painted lower cabinet","Galley - kick toe recess","Galley - sink cabinet front")) else 7.5
            shift(o,(-65,0,dz))
            if n=="Galley - painted lower cabinet":move(o,z=312.25);size(o,z=84.5)
            if n=="Galley - sink cabinet front":move(o,z=315.8);size(o,z=77.8)
        if n.startswith(sofa_names):shift(o,(-52,0,0))
        if n.startswith(("Apartment - 1990s CRT","Apartment - TV cupboard","Apartment - TV cabinet drawer pull")):
            shift(o,(-155 if "1990s CRT" in n else -163,0,0))
        if n.startswith("Galley revised - splayed wooden table leg"):
            shift(o,(-81,-34,-3.55));size(o,z=70.8)
        if n.startswith(("Apartment - cup","Apartment - tea surface")):
            shift(o,(-81,-34,0))
            if n.startswith("Apartment - cup"):
                low,high=bound(o);shift(o,(0,0,345.06-low.z))
            else:
                low,high=bound(o);shift(o,(0,0,353.05-low.z))
        if n.startswith(("Galley revised - round tucked stool","Galley revised - stool leg")):shift(o,(-39,-43,0))
    table=a["Galley revised - rounded Formica table"]
    move(table,x=-306,y=114,z=342.9)
    head=a["Galley revised - lintel over 120cm opening"];move(head,z=499);size(head,z=42)
    head=a["Galley revised - timber head trim"];move(head,z=479);size(head,z=4)
    for n,o in items:
        if n.startswith("Galley revised - timber arch upright"):
            move(o,z=374);size(o,z=208)
    # Trim an over-deep knee-height sill; preserve its frame contact and room lighting.
    kSill=a["Galley - warm wood window sill"];move(kSill,y=247);size(kSill,y=16)
    need(bound(kSill)[0].y>=239 and bound(kSill)[1].y>250,"Short kitchen sill must actually meet exterior masonry")
    # Pull the pendant into the room just enough for separation; preserve current light and shadows.
    for name in ("Galley - ceiling white rose","Galley - opal shade","Galley - practical opal globe","Galley - warm overhead"):
        shift(a[name],(-26,-4,0))
    wa,wb=bound(west);pa,pb=bound(w);ta,tb=bound(table);ba,bb=bound(a["Galley - painted lower cabinet"])
    floor=bound(a["Apartment floor"])[1].z
    area=((-10)-pb.x)*(250-wb.y)/10000
    need(6.9<area<7.2,"Unexpected kitchen square metres "+str(area))
    need(ba.y-tb.y>20 and pb.x<ta.x,"Dining set intrudes into sink zone")
    need(abs(tb.z-floor-75)<.2,"Tabletop target is 75cm")
    unreal.log("RAYON_SCALE_KITCHEN area=%.2fm2 table_height=%.1f cabinet_separation=%.1f opening_clear_h=206"%(area,tb.z-floor,ba.y-tb.y))
def bath_and_mount(a,items):
    master=mat("bath_room_vs_hall_partition")
    gb=F.ED.get_material_property_input_node(master,M)
    old=gb.get_editor_property("code")
    need("Pos.y>-85.0" in old,"Current bath hall plane")
    # Restrict tile to the actual wet-facing plane, not the orthogonal jamb cap.
    hall=old.replace("Pos.y>-85.0","Pos.y>-90.9 || Pos.x<-240.55")
    F.put(gb,"code",hall);F.ED.recompile_material(master)
    need(F.LIB.save_loaded_asset(master,False),"Save plaster on the hall side and all reveal caps")
    west=old.replace("Pos.y>-85.0","Pos.x<-241.1 || Pos.y>-91.55").replace("Pos.xz","Pos.yz")
    westmat=F.material("bath_room_vs_living_partition",None,.88,.22,west)
    mesh(a["Bath revised - west"]).set_material(0,westmat)
    service=a["Sanuzel - glazed south service lining"]
    move(service,x=-126.525);size(service,x=228.05)
    for n,o in items:
        if n=="Apartment - shoe bench end":kill(o)
    for x in (-277,-194):
        box("Apartment - grounded shoe-bench support",(x,-57,285.0),(4.5,34,30),mat("darkwood"),cast=True)
    for n,o in items:
        if n.startswith("Bath revised - painted frame upright"):move(o,z=374);size(o,z=208)
    head=a["Bath revised - header across opening"];move(head,z=499);size(head,z=42)
    head=a["Bath revised - square head casing"];move(head,z=479);size(head,z=4)
    board=a["Apartment - wooden coat rack"]
    o,e=a["Bath revised - hall separation west"].get_actor_bounds(False)
    face=o.y+e.y
    move(board,x=-206,y=face+1.9);size(board,x=83,y=4.35,z=11.2);comp(board,False)
    for n,u in items:
        if n=="Apartment - coat hook":
            x=u.get_actor_location().x
            if x<-251:kill(u)
            else:
                shift(u,(-1 if x<-220 else 16,-10,0));comp(u,False)
        if n.startswith(("Apartment - original soft hanging jacket","Apartment - jacket ribbing")):
            shift(u,(0,-8,0))
    for x in (-242,-171):
        box("Apartment - slotted coat strip screw",(x,face+4.15,460.4),(.75,.55,.75),mat("oxide"))
    lo,hi=bound(board)
    need(lo.y<face<hi.y and hi.x<-160 and lo.x>-253.5,"Coat strip is not mounted against actual plaster face")
    unreal.log("RAYON_SCALE_BATH tiled inside SW facets only; hall and living walls plaster; coat strip mounts to y=%.1f"%(face,))
def window(a,items):
    count=0
    for n,o in items:
        if n=="Landing - iron sill abrasion":
            lo,hi=bound(o)
            need(hi.z-lo.z<.45 and hi.x-lo.x<25,"Don't remove any substantial sill or collision")
            need(mesh(o).get_collision_enabled()==unreal.CollisionEnabled.NO_COLLISION,"Unexpected collision in old scratch plate")
            kill(o);count+=1
    need(count==4,"Expected four old flat wear overlays stranded at their former sill altitude")
    for f in range(1,5):
        sill=a["Stair aperture - weathered sill %s"%f]
        lo,hi=bound(sill)
        size(sill,x=(hi.x-lo.x)+2.0)
        shift(sill,(1.0,0,0))
        need(bound(sill)[1].x>692,"Sill rear must terminate inside masonry; top remains below the opening")
        comp(sill,False)
    unreal.log("RAYON_SCALE_WINDOW removed four exact legacy 24x32 cm abrasion plates; resized sill touches masonry")
def lathe(profile):
    g=P.Mesh();n=40
    for r,y in profile:
        g.v.extend((r*math.cos(2*math.pi*i/n),y,r*math.sin(2*math.pi*i/n)) for i in range(n))
    for j in range(len(profile)-1):
        for i in range(n):
            a=j*n+i+1;b=j*n+(i+1)%n+1
            g.faces.extend(((a,b,b+n),(a,b+n,a+n)))
    return g
def socket(a):
    kill(a["Landing - F4 brass threaded socket"]);kill(a["Landing - F4 empty dark socket"])
    need("Landing - F4 incandescent bulb" not in a and "Landing - F4 warm bulb light" not in a,"Fourth floor must not have a light source at the socket")
    P.TMP=os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))),".git","scale","socket-source")
    shapes=[
        ("SM_F4_Socket_Glazed_Rim",mat("porcelain"),[(5.1,1.8),(5.45,1.1),(5.5,-1.8),(5.15,-3.05),(4.45,-3.65),
                           (3.51,-3.65),(3.1,-3.25),(3.05,-2.6),(3.05,1.85),(5.1,1.8)]),
        ("SM_F4_Socket_Brass_Grooves",mat("oxide"),[(3.1,1.55),(3.1,-2.7),(2.91,-2.7),(2.82,-2.35),(2.98,-2.0),
                           (2.8,-1.7),(2.98,-1.4),(2.8,-1.05),(2.98,-.73),(2.8,-.4),(2.98,-.06),(2.8,.27),(2.99,.63),(2.9,1.55),(3.1,1.55)])
    ]
    for asset,mt,pts in shapes:
        path=os.path.join(P.TMP,asset+".obj");lathe(pts).export(path)
        m=P.read_mesh(asset,path)
        f=P.piece("Landing - F4 hollow ceramic rim" if "Rim" in asset else "Landing - F4 recessed brass ridges",
                  m,mt,(174,300.1,1027),(90,0,180))
        lo,hi=bound(f)
        need(hi.y-lo.y<7 and hi.z-lo.z>5,"Socket axis bounds %s..%s"%(xyz(lo),xyz(hi)))
        comp(f,False)
    end=box("Landing - F4 dark recessed contact",(174,301.68,1027),(5.2,5.2,.5),mat("black"),
            "/Engine/BasicShapes/Cylinder.Cylinder")
    end.set_actor_rotation(unreal.Rotator(90,0,0),True)
    unreal.log("RAYON_SCALE_F04 socket open at face, brass rings, unlit unlike other floors")
def run():
    need(E.load_level(MAP),"Open exact saved playable level")
    items=[(x.get_actor_label(),x) for x in E.get_all_level_actors()]
    a=dict(items);need("Landing - F4 hollow ceramic rim" not in a,"Don't reapply this correction")
    kitchen(a,items);bath_and_mount(a,items);window(a,items);socket(a)
    need(E.save_current_level(),"Saved proportion checkpoint")
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
    unreal.log("RAYON_SCALE_BUILD_PASS no camera/player settings changed during layout authoring")
if __name__=="__main__":
    try:run()
    except Exception:unreal.log_error(traceback.format_exc());raise
