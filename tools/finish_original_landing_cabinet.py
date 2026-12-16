"""Original, low-cost late-Soviet distribution cabinet. One landing only."""
import math,os,sys,traceback,unreal
sys.dont_write_bytecode=True
sys.path.insert(0,os.path.dirname(os.path.realpath(__file__)))
import refine_feedback_finish as F
E=unreal.EditorLevelLibrary
V=unreal.Vector
ENAMEL="""
float2 q=Pos.xz-float2(196,380);
float2 d=float2(20.8,24.5)-abs(q);
float edge=1.0-smoothstep(.10,1.15,min(d.x,d.y));
float course=sin(q.x*.39+q.y*.071)*sin(q.y*.246-q.x*.083);
float fine=sin(q.x*2.1+q.y*.84)*sin(q.y*1.43-q.x*.23);
float aa=max(.12,length(fwidth(q))*.42);
float chipped=edge*smoothstep(.2,.87,course+.27*fine);
float latch=exp(-.034*dot(q-float2(14,1),q-float2(14,1)));
float guide=lerp(.84,1.05,smoothstep(-25.,22.,q.y));
float3 paint=float3(.184,.247,.215)*(guide+.017*course);
float3 dark=float3(.095,.071,.056);
float3 metal=float3(.274,.272,.206);
float3 trace=lerp(metal,dark,saturate(.46+course*.45));
paint=lerp(paint,trace,saturate(chipped*.82+latch*.16));
float y=abs(frac((q.y+27.0)/2.65)-.5)*2.65;
float slots=(1.0-smoothstep(.36-aa,.45+aa,y))*smoothstep(-19.,-17.,q.y)*(1-smoothstep(-9.0,-8.0,q.y));
float endcaps=1-smoothstep(.29,.42,abs(frac((q.x+29.0)/4.8)-.5));
slots*=endcaps*smoothstep(-12.8,-11.8,q.x)*(1-smoothstep(11.8,12.8,q.x));
paint=lerp(paint,float3(.064,.084,.080),slots*.59);
return paint;
"""
def need(o,m):return F.need(o,m)
def box(name,p,d,m,mesh=None):
    a=F.shape(name,p,d,m,mesh=mesh,shadow=False);a.set_folder_path(unreal.Name("Second landing cabinet detail"))
    return a
def cable(n,p,q,c,d=1.8):
    dx,dy,dz=[q[k]-p[k] for k in range(3)]
    L=math.sqrt(dx*dx+dy*dy+dz*dz)
    b=box(n,tuple((p[i]+q[i])*.5 for i in range(3)),(d,d,L),c,CYL)
    yaw=math.degrees(math.atan2(dy,dx))+180
    pitch=math.degrees(math.atan2(math.hypot(dx,dy),dz))
    b.set_actor_rotation(unreal.Rotator(0,pitch,yaw),True)
    return b
def run():
    need(E.load_level(F.MAP),"Landings")
    all=E.get_all_level_actors(); existing={o.get_actor_label():o for o in all}
    need("Landing cabinet - gray cloth cable saddle" not in existing,"Don't double dress")
    global CYL
    CYL=need(unreal.load_asset("/Engine/BasicShapes/Cylinder.Cylinder"),"Engine cylinder")
    F.CUBE=need(unreal.load_asset("/Engine/BasicShapes/Cube.Cube"),"Engine cube")
    coat=F.material("landing_cabinet_aged_green_enamel",None,.87,.20,ENAMEL)
    shell=F.material("landing_cabinet_rolled_green_shell",(.13,.168,.148),.88,.17)
    cableMat=F.material("landing_cabinet_faded_rubber",(.071,.063,.048),.96,.05)
    black=F.load("black");dust=F.load("putty");metal=F.load("oxide")
    for key,ma in (("Landing - closed gray breaker cabinet",shell),("Landing - worn breaker panel lid",coat),
                   ("Landing - cabinet inset hinge",shell)):
        for o in all:
            n=o.get_actor_label()
            if n==key:
                o.static_mesh_component.set_material(0,ma)
                if n=="Landing - closed gray breaker cabinet":o.set_actor_label("Landing - pressed green breaker cabinet")
    plate=existing["Landing - cabinet dated plate blank"];p=plate.get_actor_location()
    stamp=F.material("landing_cabinet_aged_service_plate",None,.93,.16,"""
float2 t=Pos.xz-float2(188,397);
float a=max(.04,length(fwidth(t))*.44);
float w=.13+a;
float2 h=abs(t);
float mask=1.0-smoothstep(.08+a,.16+a,abs(t.y-.65))*step(h.x,2.1);
float n1=1-smoothstep(.11,.17+a,abs(t.x+2.7))*step(-1.05,t.y)*step(t.y,1.17);
float n2=1-smoothstep(.11,.19+a,abs(t.x-2.55))*step(-.75,t.y)*step(t.y,1.09);
float n3=1-smoothstep(.11,.19+a,abs(t.y+.7))*step(h.x,2.3);
float3 paper=float3(.329,.314,.228)*(1+.02*sin(t.x*9+t.y));
return lerp(paper,float3(.176,.151,.099),saturate(mask*.5+n1*.7+n2*.62+n3*.55));
""")
    plate.static_mesh_component.set_material(0,stamp)
    plate.set_actor_scale3d(V(.11,.012,.048))
    plate.set_actor_location(V(p.x,296.86,p.z),False,True)
    for z in (359.7,400.5):
        for x in (177.4,214.0):
            b=box("Landing cabinet - blunt slotted screw",(x,297.00,z),(1.09,1.09,.36),metal,CYL)
            b.set_actor_rotation(unreal.Rotator(90,0,0),True)
            box("Landing cabinet - screw driver slot",(x,296.76,z),(.57,.075,.085),black)
    for x,end in ((175.9,455.0),(215.4,465.0)):
        cable("Landing cabinet - surface rubber conduit",(x,310.9,406.0),(x,310.9,end),cableMat,1.55)
        cable("Landing cabinet - short conduit return",(x,310.9,end),(x+.9,316.1,end+3.6),cableMat,1.55)
        for z in (421.0,end-5.0):
            box("Landing cabinet - gray cloth cable saddle",(x,310.9,z),(3.15,2.2,1.23),dust)
    need(E.save_current_level(),"Save original cabinet pass")
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
    unreal.log("RAYON_CABINET_FINISH_PASS hand-authored impact wear/matte enamel; no new lights or game blockers")
if __name__=="__main__":
    try:run()
    except Exception:unreal.log_error(traceback.format_exc());raise
