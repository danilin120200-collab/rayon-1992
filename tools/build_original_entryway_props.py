
"""Original soft coat and lace-up entry shoes, authored as smooth procedural lofts."""
import math,os,sys,traceback,unreal
sys.dont_write_bytecode=True
sys.path.insert(0,os.path.dirname(os.path.realpath(__file__)))
import refine_feedback_finish as art
ROOT=os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
DIR="/Game/Rayon1992/Props/Entryway"
TMP=os.path.join(ROOT,".git","landing","original-meshes")
MAP=art.MAP
def V(p):return unreal.Vector(*p)
def norm(a):
    l=max(1e-8,math.sqrt(sum(v*v for v in a)))
    return tuple(v/l for v in a)
def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def lerp(a,b,f):return tuple(x+(y-x)*f for x,y in zip(a,b))
class Mesh:
    def __init__(self):self.v=[];self.faces=[]
    def tube(self,profiles,ref=(0,1,0),sides=24,finish=.0):
        rings=[]
        for j,(x,y,z,rx,ry) in enumerate(profiles):
            a=profiles[max(0,j-1)];b=profiles[min(len(profiles)-1,j+1)]
            tangent=norm(tuple(b[k]-a[k] for k in range(3)))
            u=norm(cross(ref,tangent))
            v=norm(cross(tangent,u))
            ring=[]
            for i in range(sides):
                theta=i*2*math.pi/sides
                phase=(math.cos(theta*3+j*.7)+.53*math.cos(theta*6-j*.9))
                ripple=1+finish*phase
                dx=rx*math.cos(theta)*ripple;dy=ry*math.sin(theta)*ripple
                ring.append(len(self.v)+1)
                self.v.append((x+dx*u[0]+dy*v[0],y+dx*u[1]+dy*v[1],z+dx*u[2]+dy*v[2]))
            rings.append(ring)
        for a,b in zip(rings,rings[1:]):
            for i in range(sides):
                j=(i+1)%sides
                self.faces.extend(((a[i],a[j],b[j]),(a[i],b[j],b[i])))
        for ring,p,flip in ((rings[0],profiles[0],True),(rings[-1],profiles[-1],False)):
            self.v.append(p[:3]);center=len(self.v)
            for i in range(sides):
                j=(i+1)%sides
                self.faces.append((center,ring[j],ring[i]) if flip else (center,ring[i],ring[j]))
    def export(self,path):
        os.makedirs(os.path.dirname(path),exist_ok=True)
        # Native OBJ convention uses Y up; UE importer converts it to world Z.
        with open(path,"w",encoding="ascii",newline="\n") as f:
            f.write("# Original hand-designed smooth loft for RAYON: 1992\no Form\ns 1\n")
            for x,y,z in self.v:f.write("v %.5f %.5f %.5f\n"%(x,z,-y))
            for a,b,c in self.faces:f.write("f %d %d %d\n"%(a,b,c))
def read_mesh(name,src):
    path=DIR+"/"+name
    if unreal.EditorAssetLibrary.does_asset_exist(path):return unreal.load_asset(path)
    t=unreal.AssetImportTask()
    for prop,val in (("filename",src),("destination_path",DIR),("destination_name",name),
                     ("automated",True),("save",True),("replace_existing",False)):
        art.put(t,prop,val)
    ui=unreal.FbxImportUI();art.put(ui,"import_mesh",True);art.put(ui,"import_as_skeletal",False)
    art.put(ui,"import_materials",False);art.put(ui,"import_textures",False)
    data=ui.get_editor_property("static_mesh_import_data")
    art.put(data,"auto_generate_collision",False);art.put(data,"combine_meshes",True)
    art.put(t,"options",ui)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    paths=t.get_editor_property("imported_object_paths")
    unreal.log("RAYON_ENTRY_OBJ_IMPORT "+name+" "+str(paths))
    return art.need(unreal.load_asset(path),"Engine did not import "+path)
def piece(name,mesh,mat,p,angles=(0,0,0),expected=None):
    a=art.need(unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.StaticMeshActor,V(p),unreal.Rotator(*angles)),name)
    a.set_actor_label(name)
    c=a.static_mesh_component;c.set_static_mesh(mesh);c.set_material(0,mat)
    c.set_collision_profile_name("NoCollision");c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    o,e=a.get_actor_bounds(False)
    if expected is not None:
        # Assert actual constructed world-up proportions rather than trusting format assumptions.
        width,depth,height=e.x*2,e.y*2,e.z*2
        need=art.need
        need(abs(width-expected[0])<8 and abs(depth-expected[1])<8 and abs(height-expected[2])<8,
             "%s imported axis/scale mismatch (%.1f,%.1f,%.1f)"%(name,width,depth,height))
        unreal.log("RAYON_ENTRY_BOUNDS %s %.1f %.1f %.1f"%(name,width,depth,height))
    return a
def hang():
    shell=Mesh();trim=Mesh()
    shell.tube([(0,0,z,x,y) for z,x,y in ((0,15,5.4),(3,17,7.0),(7,17.7,7.9),(18,18.0,8.3),(30,18.9,8.5),
        (43,19.0,8.2),(57,21.0,8.8),(69,22.1,8.8),(77,23.1,8.0),(82,18.6,7.2),(86,9.8,5.0),(88,5.9,3.7))],sides=32,finish=.071)
    for d in (-1,1):
        shell.tube([(d*x,y,z,r,n) for x,y,z,r,n in ((17,-.3,76,9.0,7.4),(23,.6,73,8.8,7.1),(27,1.3,65,8.0,6.7),
            (30,2.2,55,7.6,6.4),(31.0,3.8,43,6.9,6.0),(30.0,5.7,33,6.2,5.7),(29.4,6.9,24,5.2,5.0),
            (29.5,7.3,18.0,4.9,4.3))],sides=24,finish=.064)
        trim.tube([(d*29.5,7.3,17.3,4.8,4.2),(d*29.5,7.3,19.6,4.96,4.5),(d*29.4,7,22.0,4.98,4.7)],sides=20,finish=.025)
        trim.tube([(d*x,y,z,.17,.16) for x,y,z in ((7.0,7.5,32),(9.0,7.6,34),(11.0,7.8,38),(13,7.8,41))],sides=8)
    trim.tube([(0,0,1.6,15.4,5.6),(0,0,3.8,17,7.2),(0,0,7.2,18,8.0)],sides=32,finish=.063)
    trim.tube([(0,0,83.5,8.4,6),(0,0,87.0,8.05,5.8),(0,0,90,7.4,5.7)],sides=32)
    trim.tube([(0,8.6,7,.22,.17),(0,8.7,29,.22,.17),(0,9,50,.22,.17),(0,9,67,.22,.17),
        (0,8.3,80,.22,.17),(0,5.7,87,.22,.17)],sides=8)
    return shell,trim
def footwear():
    upper=Mesh(); sole=Mesh();cord=Mesh()
    section=[(-12,2.35,6.6),(-10.9,4.27,9.0),(-8.6,5.06,10.5),(-5.7,5.25,10.6),(-2.8,5.35,9.5),(1.0,5.52,8.1),
             (4.2,5.68,6.65),(7.3,5.65,5.55),(9.9,5.28,5.03),(12.25,4.43,4.27),(13.4,2.5,3.55),(13.85,.25,2.5)]
    def long(a,cap,base,offset):
        # Y is the walking direction, boots are left/right via the two placed actors.
        profile=[]
        for y,w,z in section:
            bot,top=base,cap(z)
            profile.append((offset*y,y,(top+bot)*.5,w+.01,(top-bot)*.5))
        a.tube(profile,ref=(0,0,1),sides=24,finish=.045)
    long(upper,lambda z:z,1.18,.015)
    long(sole,lambda z:1.82,.10,.015)
    for dy,z in ((-3.7,9.92),(-1.1,8.92),(1.7,7.84),(4.4,6.6)):
        cord.tube([(-2.9,dy-.34,z-.9,.165,.165),(-1.5,dy-.18,z-.31,.17,.17),(0,dy,z+.05,.175,.175),
                   (1.5,dy+.18,z-.31,.17,.17),(2.9,dy+.34,z-.9,.165,.165)],ref=(0,0,1),sides=8)
    return upper,sole,cord
def run():
    art.need(unreal.EditorLevelLibrary.load_level(MAP),"entryway map")
    actors=unreal.EditorLevelLibrary.get_all_level_actors()
    art.need(not any(x.get_actor_label()=="Apartment - original soft hanging jacket" for x in actors),"Already dressed")
    unreal.EditorAssetLibrary.make_directory(DIR)
    models=list(hang())+list(footwear())
    names=("SM_HangingJacket_Original","SM_HangingJacket_Trim","SM_ShoeUpper_Original","SM_ShoeSole_Original","SM_ShoeLaces_Original")
    meshes=[]
    for name,model in zip(names,models):
        src=os.path.join(TMP,name+".obj")
        model.export(src)
        meshes.append(read_mesh(name,src))
    cloth=art.material("entry_nylon_canvas",(.055,.087,.092),.78,.225)
    rib=art.material("entry_knit_and_tapes",(.043,.062,.066),.92,.13)
    upper=art.material("entry_worn_oxblood_leather",(.107,.053,.031),.60,.325)
    soles=art.material("entry_dark_rubber",(.031,.027,.024),.90,.11)
    laces=art.material("entry_waxed_laces",(.116,.078,.054),.81,.19)
    jacket=piece("Apartment - original soft hanging jacket",meshes[0],cloth,(-105,-236,367),(90,0,180),expected=(72,20,88))
    piece("Apartment - jacket ribbing cuffs and zipper",meshes[1],rib,(-105,-236,367),(90,0,180))
    for i,(x,y,a) in enumerate(((-117,-181,193),(-101,-181,175))):
        pos=(x,y,270.02)
        for typ,m,material in (("leather upper",meshes[2],upper),("stitched rubber sole",meshes[3],soles),("waxed round laces",meshes[4],laces)):
            piece("Apartment - shoe %d %s"%(i+1,typ),m,material,pos,(90,0,a),expected=(14,27,11) if typ=="leather upper" else None)
    n=0
    for item in actors:
        label=item.get_actor_label()
        if label.startswith(("Apartment - coat shoulder","Apartment - hanging coat","Apartment - coat sleeve","Apartment - felt house slipper")):
            art.need(unreal.EditorLevelLibrary.destroy_actor(item),"Remove superseded blockout props")
            n+=1
    art.need(n==6,"Unexpected coat/slipper blockout count")
    art.need(unreal.EditorLevelLibrary.save_current_level(),"Save original entryway models")
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
    unreal.log("RAYON_ENTRY_ORIGINAL_PASS material and rounded lofts saved")
if __name__ == '__main__':
    try:run()
    except Exception:unreal.log_error(traceback.format_exc());raise
