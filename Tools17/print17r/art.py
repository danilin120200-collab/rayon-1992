"""Replace only the book and notice lettering in the cooked 17Q source meshes.
Run offline with work/blender-4.5.18-windows-x64/4.5/python/bin/python.exe.
Art axes are RH metres. Camera-facing paper has a +Y normal, screen right is -X.
"""
from pathlib import Path
import math,json,hashlib,random
import numpy as np
from lettering import layout

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'plant17q'
NAMES=('VektorOffice','Nina')
DARK='131b1c'
PAPER='f6e8c5'
BRONZE='96734a'
RED='70251c'
FOREST='183b37'
BLUE='24374c'
def rgb(c):return tuple(round((int(c[j:j+2],16)/255.)**2.2,5) for j in (0,2,4))
def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def read(path,layers):
    with path.open('rb') as f:
        for key,n,t in layers:
            v=np.fromfile(f,'<f4',n*11).reshape(-1,11)
            q=np.fromfile(f,'<u4',t).reshape(-1,3)
            assert len(v)==n and len(q)*3==t and 0<=q.min() and q.max()<n
            yield key,v,q
        assert not f.read(1)

def clear(name,v,b):
    # All selection is restricted to the Iron slot, to a recorded plane or
    # volume, and to the exact ink batches used in 17Q. Never touch the counter.
    x,y,z=v[:,:3].T
    gone=np.zeros(len(b),bool)
    stats={}
    def drop(group,mask,*palette):
        nonlocal gone
        tinted=np.zeros(len(x),bool)
        for c in palette:tinted |= (np.abs(v[:,8:11]-rgb(c))<.000003).all(1)
        selected=(mask&tinted)[b].all(1)
        assert not (gone&selected).any() and selected.any(),group
        stats[group]=int(selected.sum())
        gone |= selected
    def plane(depth):return abs(y-depth)<.00003
    if name=='VektorOffice':
        drop('sleeves',(x>-126.21)&(x<-125.51)&(y>-41.24)&(y<-41.20)&(z>1.3),'aa8f61','e6d9ba','392d29')
        drop('tickets',(x>-124.4)&(x<-123.47)&(abs(y+41.365)<.002),'322921','8b7954')
        drop('notices',plane(-41.416),'dcc798','ede0bb')
        drop('memoranda',plane(-41.403),'322921')
        drop('clock',plane(-41.477),'322921')
        assert (y[b[gone]]<-41.).all()
    else:
        drop('sleeves',(x>240.03)&(x<240.65)&(y>-55.528)&(y<-55.498),'aa905f','e7d8b7','332b28')
        drop('cans',(x>240.6)&(x<241.47)&(y>-55.58)&(y<-55.53)&(z<1.46),'e2d5a5','85291d','2b4a57','f0d9af','322921')
        drop('instruction',plane(-55.505),'f4dfa1')
        drop('radio',plane(-55.475),'dbbc74')
        drop('timetable',plane(-56.108),'efdeb0','322921')
        assert (y[b[gone]]<-55.4).all()
    q=b[~gone]
    ids,ix=np.unique(q.ravel(),return_inverse=True)
    return v[ids],ix.reshape(-1,3),stats

class Page:
    """One paint plane per surface. Each span is either ink or paper, never both."""
    def __init__(self):
        self.v=[];self.t=[];self.ids={};self.prints=[]
    def tile(self,x,y,z):
        # Keep the Iron wrap phase while fitting each element's UVs into
        # half-precision mesh buffers. Map folded edges on their own axes.
        self.origin=(round(-x*6.),round(y*6.),round(z*6.))
    def face(self,points,c,n=(0.,1.,0.)):
        p,q,r,s=points
        ids=[]
        for x,y,z in points:
            tx,ty,tz=self.origin
            u=y*6.-ty if n[0] else -x*6.-tx
            v=y*6.-ty if n[2] else z*6.-tz
            key=(x,y,z,n,c,u,v)
            if key not in self.ids:
                self.ids[key]=len(self.v)
                self.v.append((x,y,z,*n,u,v,*rgb(c)))
            ids.append(self.ids[key])
        if p!=q:self.t.append([ids[0],ids[1],ids[2]])
        if s!=r:self.t.append([ids[0],ids[2],ids[3]])
    def mount(self,x,y,z,w,h,depth,c=BRONZE):
        # The +Y panel face is typeset later. Four folded edges only: back
        # sits in the backing surface.
        self.tile(x,y,z)
        a,b=x-w*.5,x+w*.5
        u,v=z-h*.5,z+h*.5
        back=y-depth
        for l,k in [(a,-1),(b,1)]:
            p=[(l,back,u),(l,y,u),(l,y,v),(l,back,v)]
            self.face(p if k==1 else p[::-1],c,(k,0.,0.))
        for l,k in [(u,-1),(v,1)]:
            p=[(a,back,l),(b,back,l),(b,y,l),(a,y,l)]
            self.face(p if k==1 else p[::-1],c,(0.,0.,k))
    def title(self,x,y,z,word,w,h,panel=None,ink=DARK,paper=PAPER,along=False,topic='text'):
        self.tile(x,y,z)
        self.prints.append(dict(text=word,size=[w,h],position=[x,y,z],upright=along,topic=topic,ink=ink,background=paper))
        # Keep identical neighbouring coordinates through the float32 writer.
        def pos(a):
            p,q=a
            return (x+q,y,z+p) if along else (x-p,y,z+q)
        polys=list(layout(word,w,h,paper if panel else None,ink,panel))
        area=0.
        for p,q,r,s,c in polys:
            points=[pos(k) for k in (p,q,r,s)]
            self.face(points,c)
            area+=.5*((q[0]-p[0])+(r[0]-s[0]))*(s[1]-p[1])
        if panel:
            assert abs(area-panel[0]*panel[1])<1e-8,(word,area,panel)
    def plate(self,x,y,z,word,w,h,sw,sh,d=.003,ink=DARK,paper=PAPER,topic='text'):
        self.mount(x,y,z,sw,sh,d)
        self.title(x,y,z,word,w,h,(sw,sh),ink,paper,False,topic)
    def arrays(self):
        v=np.asarray(self.v,dtype='<f4')
        q=np.asarray(self.t,dtype='<u4')
        p=v[q,:3].astype(float)
        nn=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
        cross=(nn*v[q[:,0],3:6]).sum(axis=1)
        # Discard only zero-area bands at a stroke's tip after quantisation.
        assert cross.min()>=-1.e-10,cross.min()
        q=q[cross>1.e-10]
        ids,ix=np.unique(q.ravel(),return_inverse=True)
        return v[ids],ix.reshape(-1,3)

def spine(m,x,y,z,height,word,num,tint,office):
    # Lower margin clears the original rivet at 79 mm. The upper edge
    # clears the stamped brass band near the top of the factory binders.
    start=.097 if office else .091
    end=height-(.034 if office else .013)
    width=.067 if office else .073
    badge=.042
    span=end-start-badge
    m.mount(x,y,z+(end+start)*.5,width,end-start,.0045,tint)
    m.title(x,y,z+start+badge*.5,'%02d'%num,.048,.030,(width,badge),PAPER,tint,topic='index')
    cap=.055
    advance=min(span-.010,(.808*len(word)-.15)*cap)
    # Limit condensation for long category names.
    cap=min(cap,advance/(len(word)*.48))
    m.title(x,y,z+end-span*.5,word,advance,cap,(span,width),DARK,PAPER,True,'spine')

def office(m):
    # Keep the original open pigeonholes. Move the number to the optical
    # centre of its card and leave a full cap-height above the desk rail.
    for j in range(6):
        for row in range(5):
            if (j*5+row)%7:
                x=-124.283+.126*j
                z=1.458+row*.126-.016
                m.plate(x,-41.3637,z,str(100+j+row*6),.082,.041,.096,.068,.0036,topic='ticket')
    m.plate(-123.964,-41.414,2.079,'ПРОПУСКА',.595,.074,.656,.096,.005,PAPER,FOREST)
    m.plate(-124.74,-41.418,2.069,'ПРИКАЗЫ',.418,.070,.468,.096,.004,PAPER,RED)
    for j in range(2):
        x=-124.851+j*.223
        m.title(x,-41.4015,1.945,'СМЕНА' if j else 'ПРИКАЗ',.170,.032)
        m.title(x,-41.4015,1.903,'7:00' if j else '02.10',.126,.031,ink=RED)
    for i in range(12):
        t=i*math.tau/12
        m.title(-125.268-.132*math.sin(t),-41.4757,1.815+.132*math.cos(t),str(i or 12),.022 if 0<i<10 else .042,.034,topic='clock')
    for j in range(2):
        z=1.292+j*.41
        m.plate(-125.86,-41.183,z-.017,str(1991+j),.098,.026,.13,.032,.004,PAPER,BLUE,'year')
        for i in range(7):
            spine(m,-125.86+.093*(3-i),-41.218-(i%3)*.008,z,.298+.027*math.cos(i*2+j),
                  ('КПП','АКТЫ','ЦЕХ','ОТК')[i%4],i+1,(FOREST,RED,BLUE,'593b24')[i%4],True)

def service(m):
    rng=random.Random(9203)
    for i in range(4):
        z=.726+i*.447
        m.plate(240.31,-55.4445,z-.018,str(1992-i),.100,.026,.135,.034,.004,PAPER,BLUE,'year')
        for j in range(6-i%2):
            col=(RED,FOREST,RED,BLUE,'593b24')[int(rng.random()*5)]
            height=rng.uniform(.25,.36)
            word=('СМЕНА','ЧЕКИ','ТТН','УЧЕТ','ГСМ','АКТЫ')[i+j-3]
            spine(m,240.077+.095*j,-55.5155,z,height,word,10+i*6+j,col,False)
        if i<2:
            for j in range(5):
                x=240.673+.178*j
                tint=RED if j%2 else BLUE
                # The carrier spans the front of the existing round tin.
                m.mount(x,-55.553,z+.148,.125,.129,.047,tint)
                m.title(x,-55.553,z+.18025,'ГСМ' if j%2 else 'АВТО',.109,.038,(.125,.0645),PAPER,tint,topic='oil')
                m.title(x,-55.553,z+.11575,('М-8','М-10','М-6','М-8','М-10')[j],.103,.040,(.125,.0645),topic='oil')
        elif i==3:
            m.plate(240.665,-55.5035,z+.081,'ИНСТРУКЦИЯ',.226,.036,.246,.046,.004,PAPER,FOREST)
        else:
            m.plate(241.125,-55.4795,z+.192,'ВЭФ',.098,.035,.114,.046,.016,PAPER,'523217')
    # The original clock and shift board stay where they were. Typeset the
    # top band and the working hours on the original background.
    m.title(242.049,-56.106,2.104,'ГРАФИК',.419,.085,ink=PAPER)
    for j,line in enumerate(('ПН - СБ','7:00 - 22:00','ВС','8:00 - 20:00')):
        size=(.469,.064) if j%2 else ((.122,.067) if j==2 else (.275,.067))
        m.title(242.049,-56.109,1.967-.127*j,line,*size,ink=DARK if j%2 else RED,topic='hours')

def build(name,old):
    label=name+'17R'
    base=name+'17Q'
    source=OLD/(base+'.bin')
    assert digest(source)==old['digest']
    output=HERE/(label+'.bin')
    record=dict(base='SM_'+base,label=old['label'],input_sha256=digest(source),layers=[])
    page=Page()
    (office if name=='VektorOffice' else service)(page)
    with output.open('wb') as f:
        for k,v,b in read(source,old['layers']):
            if k=='Iron':
                v,b,removed=clear(name,v,b)
                p,q=page.arrays()
                record.update(removed=removed,first_new=len(b),new_faces=len(q))
                b=np.vstack([b,q+len(v)]).astype('<u4')
                v=np.vstack([v,p]).astype('<f4')
            f.write(v.tobytes());f.write(b.tobytes())
            record['layers'].append([k,len(v),len(b)*3])
    record['digest']=digest(output)
    print(label,record['removed'],record['new_faces'],'faces')
    return label,record,page.prints

def main():
    old=json.loads((OLD/'assets.json').read_text('utf8'))
    manifest={}
    printed={}
    for name in NAMES:
        k,model,titles=build(name,old[name+'17Q'])
        manifest[k]=model;printed[k]=titles
    for path,value in [('assets.json',manifest),('proof.json',printed)]:
        (HERE/path).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n','utf8')

if __name__=='__main__':main()
