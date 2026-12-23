"""Run in Blender 4.5 (background). Modifiers remain editable in Joinery17F.blend.
Original building axes: x along facade, y inward, z up, all in metres.
"""
from pathlib import Path
import bpy, math, random, json, hashlib, types
from math import pi,cos,sin
import numpy as np
out=Path(__file__).resolve().parent
wk=out.parent
src=wk.parent/'lab17/Rayon1992/SourceArt/mesh.py'
# Reuse the game's native mesh writer but never initialise its build directory.
mesh=types.ModuleType('native')
text=src.read_text('utf-8-sig')
exec(text[:text.index('root=')]+text[text.index('world='):text.index('def save_world')],mesh.__dict__)
mesh.out=out
Mesh=mesh.Mesh
for key in ('Oxide','Iron','PantryPane','Cloth','Wood','Panel','PorcelainSigns15'):mesh.world['materials'][key]={}
bpy.ops.wm.read_factory_settings(use_empty=True)
report={'prefabs':{},'sources':{},'counts':{},'groups':{},'elements':[]}

def array(name,parts):
    """Instance multiple parametrically spaced battens over Mesh Line distributors."""
    base=bpy.data.objects.new(name,bpy.data.meshes.new(name))
    bpy.context.collection.objects.link(base)
    mod=base.modifiers.new('Fabricate','NODES')
    group=mod.node_group=bpy.data.node_groups.new(name+' • dimensions in metres','GeometryNodeTree')
    group.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    def node(t,x,y):
        a=group.nodes.new(t);a.location=(x,y);return a
    join=node('GeometryNodeJoinGeometry',300,0)
    realize=node('GeometryNodeRealizeInstances',550,0)
    root=node('NodeGroupOutput',810,0)
    link=group.links.new
    link(join.outputs[0],realize.inputs[0]); link(realize.outputs[0],root.inputs[0])
    for i,(tag,count,start,step,extent) in enumerate(parts):
        y=-i*610
        pts=node('GeometryNodeMeshLine',-340,y)
        pts.label=tag;pts.mode='OFFSET'
        pts.inputs['Count'].default_value=count;pts.inputs['Start Location'].default_value=start;pts.inputs['Offset'].default_value=step
        cube=node('GeometryNodeMeshCube',-340,y-275)
        cube.inputs['Size'].default_value=extent
        inst=node('GeometryNodeInstanceOnPoints',-20,y)
        link(pts.outputs['Mesh'],inst.inputs['Points'])
        link(cube.outputs['Mesh'],inst.inputs['Instance'])
        link(inst.outputs['Instances'],join.inputs[0])
    bpy.context.view_layer.update()
    ev=base.evaluated_get(bpy.context.evaluated_depsgraph_get());b=ev.to_mesh()
    assert len(b.polygons)==sum(x[1]*6 for x in parts)
    pieces=[]
    for f in b.polygons:
        assert len(f.vertices)==4
        pieces.append(([tuple(b.vertices[v].co) for v in f.vertices],tuple(f.normal)))
    report['prefabs'][name]={'faces':len(pieces),'nodes':len(group.nodes),'parts':parts}
    ev.to_mesh_clear()
    base.location.z=len(report['prefabs'])*2
    return pieces
boxgn=array('Balcony herb box',[
 ('Lapped planks',3,(0,-.099,-.059),(0,0,.061),(.882,.027,.057)),
 ('End grain',2,(-.427,.005,0),(.854,0,0),(.028,.176,.178)),
 ('Back board',1,(0,.092,0),(0,0,0),(.832,.024,.178)),
 ('Soil bed',1,(0,.001,.056),(0,0,0),(.83,.174,.031)),
 ('Saddle brackets',2,(-.304,0,-.115),(.608,0,0),(.034,.32,.052)),
 ('Iron straps',2,(-.304,-.119,-.018),(.608,0,0),(.034,.015,.211))])
ventgn=array('Cellar vent hood',[
 ('Backplate',1,(0,.006,0),(0,0,0),(.614,.012,.279)),
 ('Louvers',6,(0,-.015,-.115),(0,0,.045),(.603,.043,.018)),
 ('Clips',2,(-.312,0,0),(.624,0,0),(.027,.047,.296)),
 ('Cap',1,(0,-.022,.151),(0,0,0),(.697,.128,.021))])
grillegn=array('Wrought ground floor guard',[
 ('Side bars',2,(-.513,0,0),(1.026,0,0),(.021,.036,1.535)),
 ('Cross rails',2,(0,0,-.741),(0,0,1.482),(1.018,.034,.039)),
 ('Pickets',9,(-.421,.006,0),(.10525,0,0),(.009,.015,1.468)),
 ('Flat ties',2,(0,-.007,-.191),(0,0,.382),(1.012,.024,.021)),
 ('Brackets',2,(-.513,.109,-.56),(1.026,0,0),(.022,.215,.035)),
 ('Brackets',2,(-.513,.109,.56),(1.026,0,0),(.022,.215,.035))])
sashgn=array('Balcony continuous glazing',[
 ('Mullions',5,(-1.26,-1.057,.817),(.63,0,0),(.048,.065,1.56)),
 ('Sill and lintel',2,(0,-1.057,.024),(0,0,1.595),(2.585,.076,.048)),
 ('Vent rail',1,(0,-1.061,1.197),(0,0,0),(2.55,.064,.043)),
 ('Returns',2,(-1.26,-.517,1.197),(2.52,0,0),(.044,1.035,.043)),
 ('Corner posts',2,(-1.26,-.477,.817),(2.52,0,0),(.047,.054,1.56)),
 ('Flashing',1,(0,-.541,1.655),(0,0,0),(2.668,1.164,.052))])
capgn=array('Drip moulding',[
 ('Stamped cap',1,(0,-.022,.013),(0,0,0),(1.0,.102,.026)),
 ('Folded drip',1,(0,-.076,-.008),(0,0,0),(1.0,.016,.031)),
 ('End stops',2,(-.494,-.023,-.019),(.988,0,0),(.012,.101,.054))])
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Joinery17F.blend'))
def stamp(m,template,x,y,z,c,stretch=1):
    for i,(coords,n) in enumerate(template):
        if template is capgn and (n[1]>.6 or n[0]==0 and n[2]<0 and i<6):continue
        color=c
        if template is ventgn and i<6:color='211e1a'
        if template is boxgn:
            if i//6==6:color='372e21'
            elif i//6>=7:color='493d32'
            elif i//6<3:color=['74533b','835f41','775237'][i//6]
        m.quad('Oxide',*[(x+dx*stretch,y+dy,z+dz) for dx,dy,dz in coords],color,1.17)
    key='boxes' if template is boxgn else 'lintels' if template is capgn else 'vents' if template is ventgn else 'grilles' if template is grillegn else 'glazed'
    report['counts'][key]=report['counts'].get(key,0)+1
def box(m,x,y,z,r):
    stamp(m,boxgn,x,y,z,'73513c')
    flowers=r.choice(['b65248','a33c36','d08a65','bb9677'])
    for j in range(13):
        a=j*2.399
        bx=x+r.uniform(-.375,.375);by=y+r.uniform(-.063,.033)
        w=r.uniform(.027,.057);h=z+.07
        tx=bx+.093*sin(a);ty=by+.139*cos(a);tz=h+r.uniform(.045,.197)
        if j%5==1:ty=by-.19;tz=h-.065
        col=r.choice(['687332','676738','43552c','4a602d','5c652c'])
        for side in (-1,1):
            m.quad('Oxide',(bx,by,h),(tx+w*side,ty,tz-.049),(tx,ty,tz),(tx-w*side,ty,tz-.049),col)
        if j%3==0:
            m.quad('Oxide',(tx-.029,ty,tz),(tx+.023,ty,tz+.002),(tx+.031,ty,tz+.046),(tx-.018,ty,tz+.053),flowers)
def close(m,x,z,r):
    tone=r.choice(('c1af92','917555','8e947f','885a3f','afb3a5'))
    stamp(m,sashgn,x,0,z,tone)
    for s in (-1,1):
        m.quad('PantryPane',(x+s*1.251,-1.051,z),(x+s*1.251,0,z),(x+s*1.251,0,z+1.606),(x+s*1.251,-1.051,z+1.606),.61)
    m.quad('PantryPane',(x-1.26,-1.051,z),(x+1.26,-1.051,z),(x+1.26,-1.051,z+1.602),(x-1.26,-1.051,z+1.602),.79)
    # Cotton sun blind behind a single pane. Different lengths, never across every view.
    lx=x+r.choice([-1.247,-.62,.015,.647]);top=z+1.548
    shade=r.choice(['bbaa8c','b6a48b','a09e83','8b7b62'])
    dr=r.uniform(.54,1.38)
    for j in range(14):
        def p(k,a):
            return (lx+.0425*k,-.954+.017*cos(k*1.72),top-a*(dr+.018*cos(k*.73)))
        m.quad('Cloth',p(j,1),p(j+1,1),p(j+1,0),p(j,0),shade,1.14)
def antenna(m,x,H,width,r):
    # Roof TV feed between two insulators, return around the parapet.
    poles=(x-width*.328,x+width*.328)
    for u in poles:
        m.rod('Oxide',(u,1.44,H+.189),(u,1.44,H+1.717),.034,'443f34',7,cap=False)
        for t in (1.292,1.606):m.rod('Oxide',(u,1.44,H+t),(u,1.44,H+t+.073),.064,'67503c',6)
    for t in (1.316,1.634):m.curve('Oxide',(poles[0],1.44,H+t),(poles[1],1.44,H+t),r.uniform(.537,.817),.013,'38342f',13)
def reserved(source):
    """Precisely exclude bays occupied by the existing rugs and enclosed porches."""
    held=set()
    for folder,name,target in [('yard133',source[:-3]+'Fixtures133','Yard13Signs'),('green134',source,'Glass')]:
        root=wk/folder
        layers=json.loads((root/(folder+'.json')).read_text('utf8'))['meshes'][name]
        with (root/(name+'.bin')).open('rb') as file:
            for k,n,t in layers:
                if k!=target:
                    file.seek(n*44+t*4,1)
                    continue
                xyz=np.fromfile(file,'<f4',n*11).reshape(-1,11)[:,:3]
                if k=='Glass':
                    for x,y,z in xyz.reshape(-1,4,3).mean(axis=1):
                        if y<-.97:held.add((round(float(x)/3.12),round((float(z)-2.55)/2.78)))
                else:
                    for x,y,z in xyz:
                        if y<-.92 and z>3.5:held.add((round(float(x)/3.12),round((float(z)-1.4)/2.78)))
                break
    return held
def feed(m,width,z,step):
    # A thin insulated wire in the strip between heads and the next balcony deck.
    spans=round(width/step)
    left=-width*.5+.198
    for j in range(spans+1):
        x=left*(1-2*j/spans)
        m.box('Oxide',x,-.053,z,.061,.118,.074,'514537',omit='b')
        if j:m.curve('Oxide',(prev,-.094,z),(x,-.094,z),.055+.028*cos(j*2.39),.010,'272624',5)
        if j in (0,spans):
            m.box('Oxide',x,-.058,z,.198,.136,.213,'4f5149',omit='b')
            m.box('Oxide',x,-.139,z,.211,.031,.236,'807e6b',omit='b')
            m.box('Oxide',x,-.161,z+.062,.088,.016,.034,'443e37',omit='b')
        prev=x
def skis(m,x,z,s):
    # A pair of narrow, varnished wooden cross-country skis with bent tips,
    # leather bindings, two thin handles and pole baskets against the return.
    for i,offset in enumerate((-.063,.063)):
        base=x+s*(1.15+offset)
        def point(h,dy=0):
            return (base-s*.106*h,-.685+.104*h+dy,z+h)
        for h1,h2,y1,y2 in [(0,1.672,0,0),(1.672,1.803,0,-.018),(1.803,1.883,-.018,-.077),(1.883,1.942,-.077,-.133)]:
            p=point(h1,y1);q=point(h2,y2)
            v=.032 if h2<1.942 else .013
            m.quad('Oxide',(p[0]-.032,*p[1:]),(p[0]+.032,*p[1:]),(q[0]+v,*q[1:]),(q[0]-v,*q[1:]),'ac733f')
            m.rod('Oxide',p,q,.015,'815335',4,cap=False)
        for h in (1.183,1.312,1.343):
            m.box('Oxide',*point(h,-.013),.061,.012,.031,'ae432f' if h>1.3 else 'ccad69',omit='b')
        m.box('Oxide',*point(1.037,-.015),.084,.082,.071,'4a3931')
        p=(base-.16*s,-.502,z+.024);q=(base-.285*s,-.432,z+1.452)
        m.rod('Oxide',p,q,.011,'908a7c',6,cap=False)
        m.rod('Oxide',q,(q[0]-.011*s,q[1],q[2]+.156),.023,'4e392e',7)
    report['counts']['skis']=report['counts'].get('skis',0)+1
def build(id,source,meta=None):
    rng=random.Random(1376+id)
    m=Mesh('Joinery17F_'+str(id))
    if meta is not None:
        idx,ci,cx,cy,width,depth,levels,_=meta
        count=round(width/3.1)
        H=.59+levels*2.84
        for i in range(count):
            x=(i-(count-1)*.5)*width/count
            for j in range(levels):
                if not j and abs(x)<.01:continue
                balcony=j and abs(round(x/3.1))%3==1
                low=.59+2.84*j
                if balcony:
                    if (i+j*2+idx)%5!=3 and (j>1 and rng.random()<.48):
                        close(m,x,low+1.105,rng)
                    elif rng.random()<.53:box(m,x+rng.choice([-.684,.52]),-1.166,low+1.169,rng)
                elif j<3:
                    stamp(m,capgn,x,0,low+2.28,rng.choice(('756452','756d60','91826b')),2.052 if i%4==3 else 1.65)
            if not i%2 and abs(x)>.01:stamp(m,ventgn,x,-.181,.342,'746f5a')
            if abs(x)>.01 and (i+idx*2)%4==1:
                stamp(m,grillegn,x,-.208,2.112,('423d33','354844','584a3c')[idx%3],1.896 if i%4==3 else 1.518)
        feed(m,width,3.126,6.2)
    else:
        width=46.8;H=14.62
        busy=reserved(source)
        feed(m,width,3.257,6.24)
        for j in range(5):
            for i in range(-7,8):
                if i%5==0:continue
                x=3.12*i
                floor=.72+2.78*j
                if j and abs((i+2)%5-2)==2:
                    # Front edge clears the playable deck and the original handrail.
                    if not ((i,j) in busy or (id==0 and abs(i)<4)) and rng.random()<.69:
                        box(m,x+rng.choice((-.654,.506)),-1.187,floor+1.195,rng)
                        if j>=2 and (j+i)%2==0:skis(m,x,floor+.111,rng.choice((-1,1)))
                elif j<3:
                    stamp(m,capgn,x,0,floor+2.301,rng.choice(('82735f','897563','79776a')),2.045 if abs(i)%3==2 else 1.668)
                if not j and i%2:stamp(m,ventgn,x,-.249,.392,'716650')
    antenna(m,0,H,width,rng)
    m.save()
    path=out/(m.name+'.bin')
    key=m.name+'_'+hashlib.sha256(path.read_bytes()).hexdigest()[:9]
    (out/(key+'.bin')).write_bytes(path.read_bytes())
    path.unlink()
    report['elements'].append(dict(source=source,key=key,slots=mesh.world['meshes'][m.name]))
    report['sources'][source]=id
for i,k in enumerate(('NoSeven134','Block2134','BlockSouth134','BlockWest134')):
    build(i,k)
for idx,meta in enumerate(json.loads((wk/'city15/city15.json').read_text('utf8'))['residences']):
    build(idx+4,'Zavodskaya15_'+str(idx+1),meta)
(out/'manifest.json').write_text(json.dumps(report,indent=2),encoding='utf8')
print(report['counts'])
