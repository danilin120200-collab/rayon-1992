"""Author unique cast mesh revisions for the existing articulated controllers.
Run with Blender 4.5 bundled Python and numpy. All distances in source metres.
Rebuilds from pre-17 art. Never reads a previously modified character mesh.
"""
from pathlib import Path
import numpy as np
import json,re,hashlib
from functools import lru_cache

here=Path(__file__).resolve().parent
wk=here.parent
actors=json.loads((wk/'actors16.json').read_text('utf8'))
cache={}
box=wk/'backup13/BuildArt'
shop=wk/'market134'
gas=wk/'city15'
plant=wk/'plant15'
gate=wk/'plant133'
assets={}
for folder,filename in [(box, wk/'boxers09.json'),(box,wk/'traineeKit11.json'),(gate,gate/'plant133.json'),
                         (plant,plant/'plant15.json'),(shop,shop/'market134.json'),(gas,gas/'city15.json')]:
    for k,l in json.loads(filename.read_text('utf8'))['meshes'].items():
        name=k
        if folder==shop:name+='134'
        if folder==box and not k.startswith('Floor'):name+='09'
        assets[name]=(folder/(name+'.bin'),l)
def load(model):
    path,layers=assets[model]
    if model not in cache:
        cache[model]=[]
        with path.open('rb') as f:
            for k,n,t in layers:
                v=np.frombuffer(f.read(n*44),'<f4').reshape(n,11).astype(float)
                i=np.frombuffer(f.read(t*4),'<u4').reshape(-1,3)
                assert i.max()<len(v)
                cache[model].append((k,v,i))
            assert not f.read(1),path
    return [(k,v.copy(),i) for k,v,i in cache[model]]

def sat(x):
    y=np.clip(x,0,1)
    return y*y*(3-2*y)
def bell(x):
    return np.exp(-x*x)
# Shape differences are in mm or a fraction of each control's natural range,
# in a coordinate space based on each person's eye line and head centre.
# Width, jaw, cheek, nose, chin, brow, eye spacing, asymmetry, build, tan, beard, hair tint.
cast={
 'Boris':    ( .022, .095, .0020,-.0012, .0030, .0021, .018, .0014,  .015,1.00,.08, .73),
 'Oleg':     (-.024,-.062,-.0020, .0034,-.0020, .0010,-.018,-.0009, -.046, .90,.16, .97),
 'Sasha':    (-.013,-.089, .0026, .0005,-.0011,-.0022, .014, .0010, -.052,1.09,.00, .69),
 'Gleb':     (-.036,-.042,-.0026, .0043,-.0018, .0025,-.021, .0020,  .047, .81,.24,1.42),
 'Igor':     ( .055, .106, .0023,-.0017, .0038, .0018, .036,-.0013,  .060,1.04,.04, .52),
 'Petr':     ( .041, .082, .0048,-.0031, .0033, .0030,-.014,-.0016,  .061, .89,.26,1.18),
 'Misha':    (-.041, .088,-.0030, .0020, .0021, .0026, .054, .0018, -.029, .78,.20, .58),
 'Sergey':   ( .032, .086, .0045, .0034, .0052, .0021, .016,-.0014,  .028,1.03,.22,1.31),
 'Andrey':   (-.031,-.072,-.0027, .0049,-.0025, .0026,-.019, .0018, -.027, .86,.17, .78),
 'Yura':     ( .045,-.052, .0047,-.0024, .0008,-.0012, .034, .0008,  .049,1.06,.02,1.38),
 'Grigory':  (-.022, .094,-.0021, .0023, .0046, .0034,-.024,-.0012, -.047, .78,.30, .71),
 'Nikolay':  ( .055, .083, .0052, .0017, .0027, .0030,-.015, .0014,  .053, .94,.24,1.22),
 'Galina':   ( .026, .019, .0034,-.0006,-.0012,-.0006, .016, .0008,  .031,1.05,.00,1.05),
 'Nina':     (-.039,-.062,-.0010, .0025, .0020, .0027,-.013,-.0012, -.023, .90,.00, .67),
}
suits={'Sergey':(.83,.95,1.08),'Andrey':(.89,.92,.72),'Yura':(.87,1.03,1.13),'Grigory':(1.05,1.02,.92)}
teams={'Gleb':(.75,1.22,.84),'Petr':(.94,.99,.72),'Igor':(1.07,.80,.74),'Misha':(.72,.86,1.16)}
# Apply inverse transpose to shading normals using a central difference Jacobian.
def warp(v,fn):
    p=v[:,:3].copy()
    if not len(v):return
    j=np.stack([(fn(p+e)-fn(p-e))/.0001 for e in .00005*np.eye(3)],axis=2)
    assert np.min(np.linalg.det(j))>.38, np.min(np.linalg.det(j))
    n=(np.linalg.inv(j).transpose(0,2,1)@v[:,3:6,None])[:,:,0]
    v[:,3:6]=n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1.e-10)
    v[:,:3]=fn(p)

def head(layers,who):
    width,jaw,cheek,nose,chin,brow,eyes,asym,build,tan,beard,hair=cast[who]
    female=who in ('Nina','Galina')
    ocular=next(v for k,v,t in layers if 'Eye' in k)
    center=(ocular[:,:3].min(0)+ocular[:,:3].max(0))*.5
    def shape(p):
        x,y,z=(p-center).T
        a=np.abs(x)
        mask=sat((z+.151)/.076)
        front=sat((y+.049)/.032)
        chinw=bell((z+.098)/.028)*front
        cheekw=bell((z+.029)/.034)*bell((a-.047)/.030)*front
        nosew=bell(x/.016)*bell((z+.025)/.023)*sat((y+.004)/.028)
        eye=bell((a-.031)/.026)*bell(z/.030)*front
        bridge=bell((z-.018)/.011)*bell((a-.032)/.033)*front
        tx=x*(width*mask+jaw*chinw)+asym*nosew+cheek*.6*cheekw*np.tanh(x/.012)+eyes*.031*eye*np.tanh(x/.012)
        ty=cheek*cheekw+nose*nosew+brow*bridge+chin*.52*chinw
        tz=-chin*chinw+asym*np.clip(x/.044,-1,1)*eye
        return p+np.stack([tx,ty,tz],axis=1)
    for k,v,t in layers:
        warp(v,shape)
        if 'Face' in k:
            x,y,z=(v[:,:3]-center).T
            a=np.abs(x)
            face=sat((y+.038)/.037)
            # Tint gradation below the cheekbones. Keep the lips and ear cartilage independent.
            mask=face*sat((-z-.042)/.028)*sat((z+.135)/.026)
            mask*=1-bell(x/.029)*bell((z+.064)/.012)
            blush=bell((a-.048)/.019)*bell((z+.025)/.017)*face
            crease=bell((a-.031)/.024)*bell((z+.012)/.007)*face
            v[:,8:]*=tan*(1.-beard*mask[:,None]*np.array([1.,.84,.77]))
            v[:,8:]*=(1.+blush[:,None]*np.array([.055,-.035,-.042])-.040*crease[:,None])
        if 'Eye' in k:
            # Sclera and iris share one slot; preserve original iris detail.
            v[:,8:]*=np.array([.97,.97,.99])
        if 'Lace' in k or k=='KioskKnit09':
            v[:,8:]*=np.array([hair,hair**.94,hair**.90])
        if k=='KioskPrint09' and who=='Nina':v[:,8:]*=[.45,.75,.80]
        if k=='VectorTwill15':v[:,8:]*=suits[who]
        if who in teams and k=='FighterLeather09':v[:,8:]*=teams[who]
    return layers
def torso(layers,who,part):
    build,tan=cast[who][8:10]
    def shape(p):
        x,y,z=p.T
        if part in ('UpperL','UpperR','GuardL','GuardR'):
            # Both pivots are fixed. Different muscle bellies without inflating the shoulder joint.
            upper=part.startswith('Upper')
            bulk=bell((y-(.143 if upper else .102)) / (.092 if upper else .076))
            bend=sat(y/.062)*sat(((.284 if upper else .211)-y)/.054)
            girth=1+bulk*bend*(build-(.066 if upper else .021))
            return np.stack((x*girth,y,z*girth),axis=1)
        if part in ('Body','Work'):
            off=0 if part=='Body' else .94
            f=sat((z-off+.055)/.15)*sat((.45-z+off)/.17)
            return np.stack((x*(1+build*f),y*(1+1.4*build*f),z),axis=1)
        if part in ('Top','Cuff'):
            f=sat(y/.085)*sat((.26-y)/.082)
            roll=(.0023*np.sin(87*y+np.arctan2(z,x)*2)+.00125*np.cos(146*y-2*np.arctan2(z,x)))
            g=1.+f*(.65*build+roll/.081)
            return np.stack((x*g,y,z*g),axis=1)
        return p
    for k,v,t in layers:
        if part!='Guard':warp(v,shape)
        if 'Skin' in k or 'Hands' in k:v[:,8:]*=tan
        if who in teams and k in ('FighterLeather09','FighterCotton09'):v[:,8:]*=teams[who]
        if who in suits and k=='VectorTwill15':v[:,8:]*=suits[who]
        if who in suits and k=='FighterLeather09' and part=='Cuff':
            # Suede contact darkening on each fingertip and inside the grip.
            x,y,z=v[:,:3].T
            contact=bell((np.hypot(y-.348,z)-.016)/.009)
            v[:,8:]*=(1-.23*contact[:,None])
        if who=='Nikolay' and k=='FighterCotton09':v[:,8:]*=[.65,.89,.86]
    return layers

def cut_station():
    anchor=np.array([241.349,-54.207,1.598])
    booth=load('Cashier15')
    source=load('Galina134')
    faces=[]
    # Remove only Galina's head islands. Hair shares fabric with coat, frames share steel with building.
    for k,orig,oi in source:
        idx=next(i for i,rec in enumerate(booth) if rec[0]==k)
        _,v,t=booth[idx]
        start=356 if k=='Iron' else len(v)-len(orig)
        end=start+len(orig)
        assert start>=0,k
        # The supplied station mesh is a transformed append. Verify order before splitting.
        local=v[start:end].copy()
        local[:,:3]-=anchor
        assert np.max(np.abs(local[:,:3]))<.24,(k,local[:,:3].min(0),local[:,:3].max(0))
        assert np.max(abs(local[:,6:8]-orig[:,6:8]))<.0001,k
        assert not np.any((t.min(1)<start)&(t.max(1)>=start))
        assert not np.any((t.min(1)<end)&(t.max(1)>=end))
        left=np.concatenate([t[t.max(1)<start],t[t.min(1)>=end]-len(orig)])
        if len(left):booth[idx]=(k,np.concatenate([v[:start],v[end:]]),left)
        else:del booth[idx]
    for k,v,t in head(source,'Nina'):
        v[:,:2]*=.974
        v[:,2]*=.968
        faces.append((k,v,t))
    # Retain exact window, plywood, tint and lamp triangle positions.
    for k,v,t in booth:
        if k=='KioskKnit09':v[:,8:]*=[.77,.87,1.21]
    return booth,faces

def write(label,orig,layers,person,section):
    key='Cast17C_'+person+'_'+section
    desc=[]
    assert key not in registry
    path=here/(key+'.bin')
    with path.open('wb') as f:
        for k,v,t in layers:
            assert len(v) and t.max()<len(v) and np.isfinite(v).all() and len(t)
            v[:,8:]=np.clip(v[:,8:],0,1.5)
            v.astype('<f4').tofile(f)
            t.astype('<u4').tofile(f)
            desc.append([k,len(v),len(t)*3])
    registry[key]=dict(label=label,original=orig,who=person,layers=desc,sha256=hashlib.sha256(path.read_bytes()).hexdigest())

def run():
    gym={'Boris09':'Boris','Oleg09':'Oleg','Sasha09':'Sasha','FloorGleb':'Gleb','FloorIgor':'Igor','FloorPetr':'Petr','Misha11':'Misha'}
    for label,tags,p,y,d,orig,*_ in actors:
        model=orig.removeprefix('SM_')
        for prefix,person in gym.items():
            if label.startswith(prefix):
                part=label[len(prefix):].split('_')[0]
                if part not in ('Body','Head','UpperL','UpperR','GuardL','GuardR'):continue
                layers=load(model)
                if part=='Head':layers=head(layers,person)
                else:layers=torso(layers,person,part)
                write(label,orig,layers,person,part)
        if model.startswith(('Operator15_','Workman15_','Upper15_','Lower15_')):
            stem,suffix=model.split('_')
            person=list(suits)[int(suffix[0])]
            part={'Operator15':'Head','Workman15':'Work','Upper15':'Top','Lower15':'Cuff'}[stem]
            layers=load(model)
            if part=='Head':layers=head(layers,person)
            else:layers=torso(layers,person,part)
            write(label,orig,layers,person,part+suffix[1:])
        if label=='GateHead133':write(label,orig,head(load(model),'Nikolay'),'Nikolay','Head')
        if label=='Gatekeeper133':write(label,orig,torso(load(model),'Nikolay','Work'),'Nikolay','Work')
        if label=='Galina_136':write(label,orig,head(load(model),'Galina'),'Galina','Head')
        if label=='Market_10':
            layers=load(model)
            for k,v,t in layers:
                if k=='KioskKnit09':v[:,8:]*=[1.05,.91,.86]
            write(label,orig,layers,'Galina','Window')
        if label=='Cashier15':
            booth,face=cut_station()
            write(label,orig,booth,'Nina','Booth')
            write('CashierNina17C',None,face,'Nina','Head')
    assert set(r['who'] for r in registry.values())==set(cast)
    assert len(registry)==72,len(registry)
    assert len(set(r['sha256'] for r in registry.values() if r['label'].startswith(('Gaze','GateHead','Galina','CashierNina')) or 'Head' in r['label']))==14
    (here/'parts.json').write_text(json.dumps(registry,indent=2)+'\n','utf8')
    print(len(registry),'meshes',len(set(r['who'] for r in registry.values())),'distinct faces',sum(sum(n for k,n,t in r['layers']) for r in registry.values()),'verts')
registry={}
if __name__=='__main__':run()
