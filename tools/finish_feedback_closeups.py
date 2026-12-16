
"""Final closeup refinements for the feedback art pass; UE4.27 editor Python."""
import os,sys,traceback,unreal
sys.dont_write_bytecode=True
sys.path.insert(0,os.path.dirname(os.path.realpath(__file__)))
import refine_feedback_finish as F

INK="""
struct PrintMarks {
    float strokeDistance(float2 p,float2 a,float2 b,float w,float aa) {
        float2 v=b-a;
        float d=distance(p,a+v*saturate(dot(p-a,v)/dot(v,v)));
        return 1-smoothstep(w-aa,w+aa,d);
    }
    float leaf(float2 p,float2 a,float2 b,float w,float aa) {
        float2 v=b-a;
        float l=length(v);
        float2 n=v/l;
        float x=dot(p-a,n)/l;
        float y=abs(dot(p-a,float2(-n.y,n.x)));
        float g=w*pow(saturate(4*x*(1-x)),.75);
        return (1-smoothstep(g-aa,g+aa,y))*smoothstep(0,aa*3,x)*(1-smoothstep(1-aa*3,1,x));
    }
};
PrintMarks M;
float2 p=float2((Pos.x+475)/30+.5,(Pos.z-436)/36+.5);
float aa=clamp(length(fwidth(p))*.71,.0014,.013);
float fiber=sin(p.x*137+p.y*17)*sin(p.y*101+p.x*5);
float paper=.965+.025*fiber*(1-smoothstep(.003,.02,aa))+.045*sin(p.x*4+p.y*3);
float3 c=float3(.56,.459,.325)*paper;
float border=(1-smoothstep(.001,.005,abs(p.x-.105))+1-smoothstep(.001,.005,abs(p.x-.895)))
             *smoothstep(.127,.142,p.y)*(1-smoothstep(.918,.931,p.y));
border+=(1-smoothstep(.001,.005,abs(p.y-.142))+1-smoothstep(.001,.005,abs(p.y-.918)))
            *smoothstep(.10,.11,p.x)*(1-smoothstep(.892,.904,p.x));
float fern=0;
float frond=0;
[unroll] for(int i=0;i<8;++i) {
    float t=i/8.0;
    float2 a=float2(.383+.21*t+.045*t*t,.24+.62*t);
    float2 u=float2(.383+.21*(t+.125)+.045*(t+.125)*(t+.125),.24+.62*(t+.125));
    float ll=.168*(1-t*.74);
    float2 left=a+float2(-ll,.081+.025*t);
    float2 right=a+float2(ll*1.13,.102);
    fern=max(fern,M.strokeDistance(p,a,u,.0045-.002*t,aa));
    frond=max(frond,M.leaf(p,a,left,.018*(1-t*.5),aa));
    frond=max(frond,M.leaf(p,a,right,.020*(1-t*.52),aa));
    frond=max(frond,M.leaf(p,a+float2(.006,.034),lerp(a,left,.82)+float2(0,.06),.010,aa));
}
fern=max(fern,M.strokeDistance(p,float2(.341,.21),float2(.396,.266),.0036,aa));
float sprig=M.strokeDistance(p,float2(.594,.20),float2(.746,.67),.004,aa);
sprig=max(sprig,M.leaf(p,float2(.654,.393),float2(.727,.511),.017,aa));
sprig=max(sprig,M.leaf(p,float2(.63,.312),float2(.574,.437),.018,aa));
sprig=max(sprig,M.leaf(p,float2(.691,.508),float2(.767,.61),.012,aa));
float legend=(1-smoothstep(.004,.011,abs(p.y-.09))) * smoothstep(.25,.26,p.x)*(1-smoothstep(.73,.75,p.x));
legend *= .35+.65*smoothstep(.27,.36,frac(p.x*49));
float pigment=saturate(.7*frond+.87*fern+.65*sprig+.26*border+.36*legend);
return lerp(c,float3(.195,.222,.139),pigment);
"""

STUDY="""
struct Woodcut {
    float strokeDistance(float2 p,float2 a,float2 b,float w,float aa) {
        float2 v=b-a;
        float d=distance(p,a+v*saturate(dot(p-a,v)/dot(v,v)));
        return 1-smoothstep(w-aa,w+aa,d);
    }
    float cloud(float2 p,float2 c,float2 r) {
        return 1-smoothstep(.6,1.1,length((p-c)/r));
    }
};
Woodcut W;
float2 p=float2((Pos.x+423)/30+.5,(Pos.z-445)/37+.5);
float aa=clamp(length(fwidth(p))*.62,.002,.014);
float3 c=lerp(float3(.450,.443,.365),float3(.561,.583,.555),smoothstep(.425,.99,p.y));
float hills=.447+.026*sin(p.x*7.5)+.011*sin(p.x*25.0+1.3);
float treeline=1-smoothstep(hills-aa*3,hills+aa*3,p.y);
c=lerp(c,float3(.262,.315,.251),treeline*.82);
float lawn=.355+.017*sin(p.x*10.0+.8);
float nearGrass=1-smoothstep(lawn-aa*2,lawn+aa*2,p.y);
c=lerp(c,float3(.355,.359,.237),nearGrass);
float pathc=.48-.38*p.y+.1*sin(p.y*8);
float path=(1-smoothstep(.046*(1.0-p.y)+.014,.064*(1.0-p.y)+.016,abs(p.x-pathc)))*nearGrass;
c=lerp(c,float3(.503,.428,.291),path*.8);
float cabinMask=smoothstep(.462,.468,p.x)*(1-smoothstep(.692,.700,p.x))
         *smoothstep(.391,.399,p.y)*(1-smoothstep(.502,.511,p.y));
c=lerp(c,float3(.307,.271,.221),cabinMask*.84);
float roof=(1-smoothstep(.034,.044,abs(p.y-(.539-.31*abs(p.x-.58)))))
        *smoothstep(.432,.449,p.x)*(1-smoothstep(.722,.737,p.x));
c=lerp(c,float3(.35,.233,.167),roof*.96);
float windows=cabinMask* (1-smoothstep(.009,.014,abs(p.y-.45)))
            *(1-smoothstep(.016,.022,min(abs(p.x-.51),abs(p.x-.65))));
c=lerp(c,float3(.557,.493,.329),windows*.94);
float t1=W.strokeDistance(p,float2(.235,.26),float2(.296,.94),.017,aa);
float t2=W.strokeDistance(p,float2(.800,.34),float2(.764,.85),.011,aa);
float scars=smoothstep(.30,.79,sin(p.y*117+p.x*18))*(.30+.45*smoothstep(-.2,.8,sin(p.y*26-p.x*43)));
float thickness=saturate(t1+t2);
c=lerp(c,lerp(float3(.566,.523,.402),float3(.238,.219,.169),scars),thickness);
float branch=W.strokeDistance(p,float2(.271,.665),float2(.145,.819),.009,aa)
            +W.strokeDistance(p,float2(.281,.756),float2(.407,.907),.007,aa)
            +W.strokeDistance(p,float2(.783,.652),float2(.868,.799),.007,aa);
c=lerp(c,float3(.282,.265,.196),saturate(branch)*.86);
float crown=W.cloud(p,float2(.149,.82),float2(.139,.19))*.47
            +W.cloud(p,float2(.339,.883),float2(.166,.16))*.55
            +W.cloud(p,float2(.824,.805),float2(.105,.15))*.35;
float pulp=sin(p.x*94+p.y*21)*sin(p.x*57-p.y*107);
c=lerp(c,float3(.365,.410,.277),saturate(crown*(.72+.22*pulp)));
return c*(.97+.024*pulp*(1-smoothstep(.005,.018,aa)));
"""

def run():
    F.need(unreal.EditorLevelLibrary.load_level(F.MAP),"Load feedback pass before closeup detail")
    actors=[(a.get_actor_label(),a) for a in unreal.EditorLevelLibrary.get_all_level_actors()]
    names=dict(actors)
    F.graffiti(actors,names,refresh=True)
    names["Apartment - matte flat picture print 0"].static_mesh_component.set_material(
        0,F.material("flat_sepia_print",None,.96,.08,INK))
    names["Apartment - matte flat picture print 1"].static_mesh_component.set_material(
        0,F.material("flat_birch_print",None,.94,.09,STUDY))
    for n,a in actors:
        if n.startswith("Apartment - kitchen table leg"):
            pos=a.get_actor_location()
            scale=a.get_actor_scale3d()
            a.set_actor_location(unreal.Vector(pos.x,pos.y,308.75),False,True)
            a.set_actor_scale3d(unreal.Vector(scale.x,scale.y,.775))
    for n,x in (("Apartment - 1990s CRT inset side speaker",-309.3),("Apartment - 1990s CRT control strip",-309.0),
                 ("Apartment - 1990s CRT standby dot",-303.5)):
        a=names[n]
        pos=a.get_actor_location()
        a.set_actor_location(unreal.Vector(x,pos.y,pos.z),False,True)
    F.need(unreal.EditorLevelLibrary.save_current_level(),"Save closeup details")
    unreal.log("RAYON_FEEDBACK_CLOSEUP_PASS original prints, readable writing, table contact")

try:run()
except Exception:unreal.log_error(traceback.format_exc());raise
