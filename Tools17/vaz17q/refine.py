"""Second inspection pass after in-game cabin captures. Invoke run() on a loaded 17Q Block.
Only 14 existing Dash15 child components change geometry. Caller saves the level.
"""
from pathlib import Path
import runpy,math,hashlib,json
here=Path(__file__).resolve().parent

def make_cabin(model):
    old=model=='Penny'
    kit=runpy.run_path(str(here/'fleet.py'))
    layers=kit['cabin'](old)
    mid=-.017 if old else 0.
    if old:
        # Penny's original wheel has a chrome horn ring and tilts forward.
        # Its rim reaches y=-.760 m at the top. Recess the gauge pack and
        # visor behind that plane, inside the original dashboard recess.
        first={'Iron':880,'Vinyl92':48,'Dials92':4,'Lamp':0}
        for key,v,t in layers:
            begin=first[key]
            end=5040 if key=='Iron' else len(v)
            assert all(.10<x<.51 and -.901<y<-.66 and .76<z<.946 for x,y,z,*_ in v[begin:end])
            for i in range(begin,end):
                x,y,z,*attrs=v[i]
                if key=='Iron' and 5016<=i:
                    # Recessed lip, rounded outer corner stamps stay well forward of the steering hoop.
                    y=-.826+(y+.732)*.60
                else:
                    y-=.073
                    if y<-.840:y=-.840+(y+.840)*.23
                v[i]=(x+.083,y,z+.035,*attrs)
            assert max(row[1] for row in v[begin:end])<-.766
        # Give the clutch, brake and accelerator clearance from the bulkhead.
        for key,v,t in layers:
            if key!='Iron':continue
            for i,row in enumerate(v):
                x,y,z,*attrs=row
                if .14<x<.56 and -.9<y<-.739 and .40<z<.65:
                    v[i]=(x+.048,y+.029,z,*attrs)
    def box(p,d,col,slot=1):
        _,v,t=layers[slot]
        tint=tuple((int(col[k:k+2],16)/255.)**2.2 for k in (0,2,4))
        for axis in range(3):
            for side in (-1,1):
                n=tuple(int(axis==j)*side for j in range(3))
                k=len(v)
                for a,b in ((-1,-1),(1,-1),(1,1),(-1,1)):
                    r=tuple(x+u*.5*([side,a,b*side][(j-axis)%3]) for j,(x,u) in enumerate(zip(p,d)))
                    v.append((*r,*n,(1+a)*d[(axis+1)%3],(1+b)*d[(axis+2)%3],*tint))
                t.extend(((k,k+1,k+2),(k,k+2,k+3)))
    # Closed, lined footwell from behind the dash to the rear seat.
    # No extra actors, draw sections, light sources or collision changes.
    low=.363 if old else .374
    trim='3b3129' if old else '382d27'
    mat='211f1d'
    box((mid,-.075,low-.021),(1.335,1.58,.042),'282321')
    box((mid,-.835,.546),(1.334,.066,.407),trim)
    box((mid,.675,.480),(1.288,.079,.253),trim)
    box((mid,-.718,.615),(.223,.217,.279),'362d28')
    box((mid,-.606,.509),(.188,.039,.127),'27221f')
    # The donor Seven's light transmission skin used to be visible under the console.
    box((mid,-.17,.410),(.199,1.348,.115),'352d26')
    box((mid,-.51,.472),(.163,.505,.017),'25201e')
    for s in (-1,1):
        x=mid+.638*s
        box((x,-.047,.486),(.052,1.591,.278),trim)
        box((x,-.753,.618),(.098,.18,.208),trim)
        box((x,-.26,.396),(.078,1.06,.062),'302823')
        box((x,-.551,.427),(.046,.45,.004),'766d5e',0)
        box((x,-.553,.430),(.009,.384,.002),'292520',0)
        # Recessed heel pads, raised ribs, edge piping, front seat tracks.
        a=mid+.346*s
        box((a,-.524,low+.006),(.468,.522,.012),mat)
        box((a,-.525,low+.013),(.424,.472,.004),'332e2b')
        for j in range(-9,10):
            box((a+.021*j,-.525,low+.016),(.007,.448,.004),'201f1d',0)
        for j in (-1,1):
            box((a+.224*j,-.525,low+.014),(.006,.497,.004),'514338',0)
            box((a+.172*j,-.22,.415),(.023,.445,.087),'282522',0)
        box((a,.217,low+.005),(.465,.261,.010),mat)
        box((a,-.135,.454),(.408,.435,.048),'312927')
    return layers

def run():
    import unreal as u
    E=u.EditorAssetLibrary
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert world.get_path_name()=='/Game/Street/Block.Block'
    edit=u.get_editor_subsystem(u.EditorActorSubsystem)
    actors={a.get_actor_label():a for a in edit.get_all_level_actors()}
    make_mesh=runpy.run_path(str(here/'editor.py'))['make_mesh']
    report={}
    for model in ('Seven','Penny'):
        children=[]
        for label,a in actors.items():
            if not label.startswith('Dash15_'):continue
            root=a.get_attach_parent_actor()
            if not root or root.get_actor_label()!=model+'_'+label[7:]:continue
            children.append((a,root))
        assert len(children)==7,(model,len(children))
        name='Cabin17Q2'+model
        layers=make_cabin(model)
        mats=children[0][0].static_mesh_component.static_mesh.get_editor_property('static_materials')
        assert len(mats)==len(layers)
        digest=hashlib.sha256(repr(layers).encode('ascii')).hexdigest()
        me=make_mesh(u,E,layers,name,digest,mats)
        for a,root in children:
            c=a.static_mesh_component
            assert c.static_mesh.get_name() in ('SM_Cabin17Q'+model,'SM_'+name)
            before=list(c.get_materials())
            if c.static_mesh!=me:
                a.modify();c.modify();c.set_static_mesh(me)
                for i,m in enumerate(before):
                    if c.get_material(i)!=m:c.set_material(i,m)
            assert c.static_mesh==me and a.get_attach_parent_actor()==root
            assert before==list(c.get_materials())
        report[name]=dict(actors=[a.get_actor_label()for a,_ in children],sha256=digest,triangles=sum(len(t)for k,v,t in layers))
    (here/'refined.json').write_text(json.dumps(report,indent=2),'utf8')
    print('17Q2 parked cabin replacements',report)
    return report

if __name__=='__main__':
    for model in ('Seven','Penny'):
        layers=make_cabin(model)
        for key,v,t in layers:
            assert all(len(p)==11 and all(map(math.isfinite,p)) for p in v)
            assert all(len(set(ids))==3 and min(ids)>=0 and max(ids)<len(v) for ids in t)
        print(model,[(k,len(v),len(t))for k,v,t in layers])
