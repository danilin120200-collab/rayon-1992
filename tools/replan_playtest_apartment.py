
"""Playtest corrections: move the real walls, not just the kitchen furniture (UE4.27)."""
import math,os,sys,traceback,unreal
sys.dont_write_bytecode=True
sys.path.insert(0,os.path.dirname(os.path.realpath(__file__)))
import refine_feedback_finish as F
MAP=F.MAP
def V(*p):return unreal.Vector(*p)
def P(o,k,v):o.set_editor_property(k,v)
def need(o,thing):return F.need(o,thing)
def putat(a,xyz,rot=None):
    a.set_actor_location(V(*xyz),False,True)
    if rot is not None:a.set_actor_rotation(unreal.Rotator(*rot),True)
def shift(a,d):
    p=a.get_actor_location()
    putat(a,(p.x+d[0],p.y+d[1],p.z+d[2]))
def kill(a):need(unreal.EditorLevelLibrary.destroy_actor(a),"Remove old "+a.get_actor_label())
def pick(names,a):
    for n in names:
        if n in a:kill(a[n])
def actor(cls,n,p,rot=(0,0,0)):
    a=need(unreal.EditorLevelLibrary.spawn_actor_from_class(cls,V(*p),unreal.Rotator(*rot)),n)
    a.set_actor_label(n);a.set_folder_path(unreal.Name("Playtest room corrections"))
    return a
def box(n,p,d,mat,solid=False,mesh="cube",rot=(0,0,0),shade=True):
    a=actor(unreal.StaticMeshActor,n,p,rot)
    c=a.static_mesh_component;c.set_static_mesh(B[mesh]);c.set_material(0,M[mat])
    c.set_collision_profile_name("BlockAll" if solid else "NoCollision")
    c.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS if solid else unreal.CollisionEnabled.NO_COLLISION)
    if not shade:P(c,"cast_shadow",False)
    a.set_actor_scale3d(V(*(h/100 for h in d)))
    return a
def rod(n,p,q,d,m,solid=False):
    x,y,z=(q[i]-p[i] for i in range(3))
    l=math.sqrt(x*x+y*y+z*z)
    pitch=math.degrees(math.atan2(math.hypot(x,y),z))
    yaw=math.degrees(math.atan2(y,x))+180
    return box(n,tuple((p[i]+q[i])*.5 for i in range(3)),(d,d,l),m,solid,"cyl",(0,pitch,yaw))
def mat(n):return F.load(n)
BATH="""
if(Pos.y>-85.0) {
    float dust=sin(Pos.z*.055+Pos.x*.11)*sin(Pos.x*.081-Pos.z*.092);
    return float3(.424,.375,.303)*(.95+.032*dust);
}
float2 grid=Pos.xz/14.;
float2 f=abs(frac(grid)-.5);
float2 w=clamp(fwidth(grid),.003,.09);
float field=(1-smoothstep(.46-w.x,.47+w.x,f.x))*(1-smoothstep(.46-w.y,.47+w.y,f.y));
float m=0.021*sin(Pos.x*.129)*sin(Pos.z*.215);
return lerp(float3(.223,.249,.222),float3(.49,.525,.479)+m,field);
"""
def palette():
    for key in ("wallpaper","plaster","flat24_public_partition_finish","flat24_continuous_floor_zones","porcelain",
                "oxide","oldwood","darkwood","cream","putty","lacquer","galley_worn_formica","sanuzel_square_glaze",
                "sanuzel_square_glaze_along_x","aged_ivory_enamel","stair_window_damp_concrete","stair_window_aged_sash",
                "stair_window_far_buff_brick","stair_window_distant_sash","cement","asphalt","paint"):
        M[key]=mat(key)
    M["bathSplit"]=F.material("bath_room_vs_hall_partition",None,.88,.22,BATH)
    M["oldBathDoor"]=F.material("bath_old_oilpaint_door",(.325,.27,.193),.82,.21)
    M["entryMatte"]=F.material("flat24_matte_stained_wood",(.144,.088,.054),.86,.20)
    M["entryInset"]=F.material("flat24_matte_stained_panel",(.19,.113,.067),.89,.192)
def slab(n,x0,x1,y0,y1,z,thick,style,solid=True,shade=True):
    return box(n,((x0+x1)*.5,(y0+y1)*.5,z-thick*.5),(x1-x0,y1-y0,thick),style,solid,shade=shade)
def span(n,axis,p,s,t,base,top,dep,style,solid=True,shade=True):
    q=(p,(s+t)*.5,(base+top)*.5) if axis=="x" else ((s+t)*.5,p,(base+top)*.5)
    d=(dep,t-s,top-base) if axis=="x" else (t-s,dep,top-base)
    return box(n,q,d,style,solid,shade=shade)
def darken_floor():
    g=F.ED.get_material_property_input_node(M["flat24_continuous_floor_zones"],unreal.MaterialProperty.MP_BASE_COLOR)
    if g and isinstance(g,unreal.MaterialExpressionCustom):
        h=g.get_editor_property("code")
        if "Pos.x>-266" in h:
            P(g,"code",h.replace("Pos.x>-266","Pos.x>-281"))
            F.ED.recompile_material(M["flat24_continuous_floor_zones"])
            need(F.LIB.save_loaded_asset(M["flat24_continuous_floor_zones"],False),"Persist single-surface floor zoning")
def kitchen(a,items):
    # Finished dimensions 3.065 by 1.885 m (5.78 m²), within the existing exterior walls.
    pick(("Galley - west structural join","Galley - partition west","Galley - partition east","Galley - partition header"),a)
    for n,o in items:
        if n.startswith(("Galley - partition varnished upright","Galley - partition varnished head")):kill(o)
    span("Galley revised - west partition","x",-323,55,250,270,520,13,"plaster")
    span("Galley revised - west hall side","y",55,-329.5,-217,270,520,13,"plaster")
    span("Galley revised - east hall side","y",55,-97,-10,270,520,13,"plaster")
    span("Galley revised - lintel over 120cm opening","y",55,-217,-97,491,520,13,"plaster")
    for x in (-215.2,-98.8):box("Galley revised - timber arch upright",(x,55,380),(3.0,15.2,220),"darkwood")
    box("Galley revised - timber head trim",(-157,55,490),(120,15,4.0),"darkwood")
    g=F.ED.get_material_property_input_node(M["flat24_continuous_floor_zones"],unreal.MaterialProperty.MP_BASE_COLOR)
    if g and isinstance(g,unreal.MaterialExpressionCustom):
        h=g.get_editor_property("code")
        h=h.replace("if(Pos.x>-266 && Pos.x<-10)", "if(Pos.x>-323 && Pos.x<-10)")
        h=h.replace("if(Pos.y>106)","if(Pos.y>55)").replace("if(Pos.y<-109)","if(Pos.y<-85 && Pos.x>-247)")
        P(g,"code",h);F.ED.recompile_material(M["flat24_continuous_floor_zones"])
        need(F.LIB.save_loaded_asset(M["flat24_continuous_floor_zones"],False),"Persist kitchen and bath material zones on same floor")
    cabinet=("Galley - painted lower cabinet","Galley - kick toe recess","Galley - sink cabinet front",
             "Galley - cabinet iron pull","Galley - Formica sink surround","GalleyEnamelSink",
             "Galley - wet worktop tiled splashback","Apartment - galley sink swan spout","Galley - sink faucet","Galley - tap handles")
    for n,o in items:
        if n.startswith(cabinet):shift(o,(-58,0,0))
        elif n.startswith(("Galley - window folding table","Galley - folding table strut","Galley - stool","Galley - tapered stool")):kill(o)
        elif n.startswith(("Apartment - cup","Apartment - tea surface")):
            co=o.get_actor_location()
            x,y=(-207,138) if co.x>-145 else (-230,150)
            putat(o,(x,y,co.z+1))
    box("Galley revised - rounded Formica table",(-225,148,350),(68,51,4.2),"galley_worn_formica",True,"chamfer")
    for x in (-250,-200):
        for y in (129,167):rod("Galley revised - splayed wooden table leg",(x,y,270),(x,y,347.9),3.8,"oldwood",True)
    box("Galley revised - round tucked stool",(-242,158,310),(26,26,4.5),"lacquer",True,"cyl")
    for dx,dy in ((-9,-8),(8,-7),(0,10)):
        rod("Galley revised - stool leg",(-242+dx*1.15,158+dy*1.15,270),(-242+dx,158+dy,310),3.3,"oldwood")
    for n in ("Galley - ceiling white rose","Galley - opal shade","Galley - practical opal globe","Galley - warm overhead"):shift(a[n],(-36,-14,0))
    unreal.log("RAYON_REPLAN_GALLEY 5.78m2, clear aisle, detached table and stool, no radiator overlap")

def bathroom(a,items):
    pick(("Sanuzel - partition west","Sanuzel - partition east","Sanuzel - partition header",
          "Sanuzel - west wet partition","Sanuzel - ajar painted wood door","Sanuzel - door plain recessed field","Sanuzel - porcelain latch spindle"),a)
    for n,o in items:
        if n.startswith(("Sanuzel - partition varnished upright","Sanuzel - partition varnished head")):kill(o)
    span("Bath revised - west", "x",-247,-250,-85,270,520,13,"sanuzel_square_glaze")
    # Tile is in the material on the inside face only; corridor is a single plaster face, with no overlay.
    span("Bath revised - hall separation west","y",-85,-253.5,-160,270,520,13,"bathSplit")
    span("Bath revised - hall separation east","y",-85,-42,-10,270,520,13,"bathSplit")
    span("Bath revised - header across opening","y",-85,-160,-42,490,520,13,"bathSplit")
    for x in (-158.5,-43.5):
        box("Bath revised - painted frame upright",(x,-85,380),(3,16,220),"oldBathDoor")
    box("Bath revised - square head casing",(-101,-85,490),(118,16,5),"oldBathDoor")
    # Only move each named fixture of this room, and keep the original corridor passage in the center.
    for n,o in items:
        if n.startswith(("SanuzelCompactEnamelBath","Sanuzel - bath","Sanuzel - curved bath",
                         "Sanuzel - blue enamel soap","Sanuzel - soap bar")):shift(o,(17,-8,0))
        elif n.startswith(("SanuzelPorcelainPan","Sanuzel - pan water trap")):shift(o,(-3,-7,0))
        elif n.startswith(("Apartment - original soft hanging jacket","Apartment - jacket ribbing")):shift(o,(-30,43,0))
        elif n.startswith(("Apartment - wooden coat rack","Apartment - coat hook")):shift(o,(-30,50,0))
        elif n.startswith("Apartment - entry shoe bench"):
            p=o.get_actor_scale3d();o.set_actor_scale3d(V(p.x,p.y*.76,p.z));shift(o,(-30,25,0))
        elif n.startswith("Apartment - shoe bench"):
            p=o.get_actor_scale3d();o.set_actor_scale3d(V(p.x,p.y*.76,p.z));shift(o,(-30,25,0))
        elif n.startswith("Apartment - shoe "):shift(o,(-30,26,0))
        elif n.startswith("Apartment - runner "):
            p=o.get_actor_location();sc=o.get_actor_scale3d()
            putat(o,(p.x,p.y*.82,p.z));o.set_actor_scale3d(V(sc.x,sc.y*.82,sc.z))
    # Plain oil-painted interior door on a native hinge. It starts open inward against the side,
    # does not use a sequencer, and can be moved by walking contact.
    yaw=-77
    pivot=(-155,-86,374)
    radius=50.5
    angle=math.radians(yaw)
    co,si=math.cos(angle),math.sin(angle)
    p=(pivot[0]+radius*co,pivot[1]+radius*si,pivot[2])
    leaf=box("Bath revised - hinged oil-painted wooden leaf",p,(101,4.65,206),"oldBathDoor",True,"chamfer",(0,0,yaw))
    P(leaf,"tags",[unreal.Name("RayonInteractiveBathDoor")])
    bc=leaf.static_mesh_component
    bc.set_mobility(unreal.ComponentMobility.MOVABLE)
    bc.set_collision_profile_name("PhysicsActor")
    bc.set_enable_gravity(False);bc.set_mass_override_in_kg(unreal.Name("None"),15,True)
    bc.set_angular_damping(2.8)
    fix=actor(unreal.PhysicsConstraintActor,"Bath revised - real hinge",pivot,(0,90,0))
    c=fix.get_component_by_class(unreal.PhysicsConstraintComponent)
    P(c,"constraint_actor1",leaf);P(c,"constraint_actor2",None)
    for k in "xyz":getattr(c,"set_linear_"+k+"_limit")(unreal.LinearConstraintMotion.LCM_LOCKED,0)
    lock=unreal.AngularConstraintMotion.ACM_LOCKED
    c.set_angular_swing1_limit(lock,0);c.set_angular_swing2_limit(lock,0)
    c.set_angular_twist_limit(unreal.AngularConstraintMotion.ACM_LIMITED,76)
    e1=unreal.ConstraintFrame.FRAME1;e2=unreal.ConstraintFrame.FRAME2
    c.set_constraint_reference_position(e1,V(-radius,0,0))
    c.set_constraint_reference_orientation(e1,V(0,0,1),V(0,1,0))
    c.set_constraint_reference_position(e2,V(*pivot))
    c.set_constraint_reference_orientation(e2,V(0,0,1),V(-si,co,0))
    c.set_angular_drive_mode(unreal.AngularDriveMode.TWIST_AND_SWING)
    c.set_angular_velocity_drive_twist_and_swing(True,False);c.set_angular_velocity_target(V(0,0,0))
    c.set_angular_drive_params(0,8,0)
    attach=unreal.AttachmentRule.KEEP_WORLD
    for s in (-1,1):
        x=p[0]+38*co-s*3.1*si;y=p[1]+38*si+s*3.1*co
        handle=box("Bath revised - porcelain pull",(x,y,377),(12,4.3,3.8),"porcelain",False,"chamfer",(0,0,yaw))
        handle.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        handle.attach_to_actor(leaf,unreal.Name("None"),attach,attach,attach,False)
    bc.set_simulate_physics(True)
    unreal.log("RAYON_REPLAN_BATH 3.75m2 bath; only inside tiled; paint-finished real hinged leaf and corridor clear")

def hero(a,items):
    leaf=a["Entry door wooden leaf"]
    need(leaf.static_mesh_component.is_simulating_physics(),"Preserve previous physical flat 24 push and auto-close")
    leaf.static_mesh_component.set_material(0,M["entryMatte"])
    for n,x in items:
        if n.startswith(("Stained wood inset","Wood door stile")):
            x.static_mesh_component.set_material(0,M["entryInset"] if "inset" in n else M["oldwood"])
        if n.startswith("Flat 24 - entrance badge"):kill(x)
    at=unreal.AttachmentRule.KEEP_WORLD
    def attached(obj):
        c=obj.root_component;c.set_mobility(unreal.ComponentMobility.MOVABLE)
        obj.attach_to_actor(leaf,unreal.Name("None"),at,at,at,False)
    number_pos=(23.2,7,437)
    attached(box("Flat 24 revised - enamel number on door leaf",number_pos,(1.7,21,14),"porcelain",shade=False))
    t=actor(unreal.TextRenderActor,"Flat 24 revised - number on swinging leaf",(24.4,7,437))
    tx=t.get_component_by_class(unreal.TextRenderComponent)
    tx.set_text("24");tx.set_world_size(10.4)
    tx.set_horizontal_alignment(unreal.HorizTextAligment.EHTA_CENTER)
    tx.set_vertical_alignment(unreal.VerticalTextAligment.EVRTA_TEXT_CENTER)
    tx.set_text_render_color(unreal.Color(42,34,28,255))
    attached(t)
    # Painted casing and readable exterior pull plate; these are art, not interaction flags.
    for side in (-1,1):
        box("Flat 24 revised - stained casing upright",(12.3,side*62,379),(3.0,6.8,217),"oldwood",shade=False)
    box("Flat 24 revised - matching stained head",(12.2,0,491),(3.0,126,6.8),"oldwood",shade=False)
    attached(box("Flat 24 revised - distinct exterior pull plate",(23.7,37,383),(1.9,10,22),"oxide",shade=False))
    attached(box("Flat 24 revised - worn exterior grip",(26.0,37,385.5),(4.8,13.2,4),"oldwood",False,"chamfer",shade=False))
    unreal.log("RAYON_REPLAN_FLAT24 art only: native push behavior and existing shell retained")

def windows(a,items):
    # Rebuild the window wall as monotonic masonry bands, with a genuine smaller opening at each turn.
    for n,o in items:
        if n.startswith(("Stair window pane ","Stair window mullion ","Stair window crossbar ","Inner window sill ",
                         "Window wall bottom ","Window wall lintel ")) or n=="Stair window wall roof strip":
            kill(o)
    for n,lo,hi in (("south cheek",21,48),("north cheek",170,197)):
        span("Stair aperture - "+n,"x",703,lo,hi,0,1350,22,"plaster")
    cursor=0
    for f in range(1,5):
        base=(f-1)*270+135
        sill=base+110;head=sill+89
        span("Stair aperture - continuous masonry below %d"%f,"x",703,48,170,cursor,sill,22,"plaster")
        cursor=head
        # One pair of wooden sashes, clean muntins, and invisible but collision-bearing pane.
        for y in (50,109,168):
            box("Stair aperture - narrow painted mullion %d"%f,(695,y,(sill+head)*.5),(10,5.0,89),"stair_window_aged_sash")
        for z in (sill+2.2,head-2.2):
            box("Stair aperture - painted horizontal sash %d"%f,(695,109,z),(10,122,4.8),"stair_window_aged_sash")
        pane=box("Stair aperture - safe glazing %d"%f,(701,109,(sill+head)*.5),(2,117,83),"stair_window_distant_sash",True,shade=False)
        pane.static_mesh_component.set_visibility(False,True)
        new=box("Stair aperture - weathered sill %d"%f,(681.7,109,sill-4),(19.2,133,8),"stair_window_damp_concrete",shade=False)
        o,e=new.get_actor_bounds(False)
        need((703-11)-(o.x+e.x)>.60,"Sill top is not clear of masonry")
        oldLight=a.get("Landing - half-turn window daylight F%d"%f)
        if oldLight:shift(oldLight,(0,0,25))
        unreal.log("RAYON_REPLAN_WINDOW floor=%d sill_above_half_landing=%d opening=122x89"%(f,sill-base))
    span("Stair aperture - upper solid lintel","x",703,48,170,cursor,1350,22,"plaster")
    for n,x in items:
        if n.startswith(("Landing window - off-white spent","Landing window - split-filter cigarette","Landing window - ash fleck",
                         "Landing window - old sash escutcheon","Landing window - old curved release")):
            shift(x,(0,0,52))
def ground(a,items):
    pick(("Exit direction","Exit plaque","Closed under-stair service panel"),a)
    g=a["First-floor west structure behind apartments"]
    q=g.get_actor_scale3d();p=g.get_actor_location()
    putat(g,(p.x,15,p.z));g.set_actor_scale3d(V(q.x,2.20,q.z))
    # The first floor now actually groups its flats rather than labeling the exterior vestibule as a flat.
    for n,x in items:
        if n.startswith("Flat 19 -"):
            shift(x,(221,-117,0))
    # Solid enclosed storage/basement head under the ascending flight. The return lane B is kept clear.
    box("Under flight - service wall and flush casing",(239,0,112),(17,190,224),"plaster",True)
    box("Under flight - closed utility panel",(229.4,0,103),(6,95,204),"paint",shade=True)
    for y in (-48.2,48.2):
        box("Under flight - dark utility jamb",(225.9,y,104),(3.8,4,208),"oxide")
    box("Under flight - dark service door head",(225.9,0,207),(3.8,99,4.3),"oxide")
    box("Under flight - simple lock plate",(225.5,33,107),(2.2,6.2,11.2),"oxide",shade=False)
    rod("Under flight - service pull",(224,32,106),(221.5,27,108),2.4,"oxide")
    for i in range(9):
        h=255-15*i-17
        box("Under flight - continuous stair cheek %02d"%i,(256+32*i,99,h/2),(32,12,h),"plaster",True)
    box("Under flight - closed end below mezzanine",(539,0,57.5),(20,187,115),"plaster",True)
    unreal.log("RAYON_REPLAN_GROUND #19 on same landing, English exit removed, enclosed service bay")

def top_guard(a):
    # The first upper lane is the descent. Close only the facing drop over the second lane.
    h=1080
    for i,y in enumerate(range(108,304,16)):
        box("F05 - grounded protective baluster %02d"%i,(237,y,h+52),(4.0,4.5,104),"oxide",True,"cyl")
    for y in (101,310):
        box("F05 - fixed guard newel",(237,y,h+53),(6.2,6.2,106),"oxide",True,"cyl")
        box("F05 - flush post shoe",(237,y,h+2),(11.5,10,4),"oxide")
    rod("F05 - continuous rounded top guard",(237,101,h+104),(237,311,h+104),6.25,"oxide",True)
    rod("F05 - rounded lower guard runner",(237,101,h+30),(237,311,h+30),3.55,"oxide",True)
    # Continuous upper sweep stops walking against the guard, including motor input at seams.
    blocker=box("F05 - same-footprint continuous safety collision",(238,207,h+52),(5,210,104),"oxide",True,shade=False)
    blocker.static_mesh_component.set_visibility(False,True)
    unreal.log("RAYON_REPLAN_F05 guard from y=102 to y=312, descent lane open")

def one_rail(a,items):
    n="Handrail F01-A"
    if n in a:kill(a[n])
    A=(240,105,359);B0=(528,105,223)
    rod("F01-A - rounded iron handrail stem",A,B0,6.5,"oxide",True)
    # Narrow, slightly worn wooden grip along the original iron line with rounded returns.
    topA=(A[0],A[1],A[2]+2.6);topB=(B0[0],B0[1],B0[2]+2.6)
    rod("F01-A - continuous rounded dark timber grip",topA,topB,5.5,"oldwood")
    for v in (topA,topB):box("F01-A - domed closed return",v,(5.45,5.45,5.45),"oldwood",False,"sphere")
    for n,o in items:
        if n.startswith("Iron guard post F01-A-"):
            p=o.get_actor_location();e=o.get_actor_bounds(False)[1]
            lower=p.z-e.z;target=359-(p.x-240)*(136/288)-1.1
            if target>lower:
                old=o.get_actor_scale3d()
                putat(o,(p.x,p.y,(lower+target)*.5));o.set_actor_scale3d(V(old.x,old.y,(target-lower)/100))
        if n.startswith("Concrete nosing F01-A-"):
            loc=o.get_actor_location()
            kill(o)
            rod("F01-A - rounded wear edge",(loc.x,-90,loc.z+.18),(loc.x,90,loc.z+.18),1.15,"stair_window_damp_concrete")
    unreal.log("RAYON_REPLAN_RAIL rounded first descending grip, anchored posts and worn rounded concrete edges")
def run():
    global B,M
    need(unreal.EditorLevelLibrary.load_level(MAP),"Read exact 2722835 test layout")
    items=[(x.get_actor_label(),x) for x in unreal.EditorLevelLibrary.get_all_level_actors()]
    a=dict(items)
    need("Galley revised - rounded Formica table" not in a,"Don't apply the layout twice")
    B={k:need(unreal.load_asset(p),p) for k,p in {
        "cube":"/Engine/BasicShapes/Cube.Cube","sphere":"/Engine/BasicShapes/Sphere.Sphere","cyl":"/Engine/BasicShapes/Cylinder.Cylinder",
        "chamfer":"/Game/Geometry/Meshes/1M_Cube_Chamfer"}.items()}
    M={};palette()
    kitchen(a,items);bathroom(a,items);hero(a,items);windows(a,items);ground(a,items);top_guard(a);one_rail(a,items)
    need(unreal.EditorLevelLibrary.save_current_level(),"Save house-only corrections")
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
    unreal.log("RAYON_REPLAN_BUILD_PASS house geometry only, outside changes deliberately deferred")
try:run()
except Exception:unreal.log_error(traceback.format_exc());raise
