"""17E fit pass. Read 17C buffers and original thigh meshes, write only the local patch.
Run this file with Blender's bundled Python and numpy. Units are metres.
"""
from pathlib import Path
import numpy as np, json, sys, hashlib
from analyze import reg,read,here
sys.path.insert(0,str(here.parent/'cast17c'))
import sculpt as sc

def sat(x):
    y=np.clip(x,0.,1.)
    return y*y*(3-2*y)
def unit(v):
    return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1.e-12)
def spine(v,w,t):
    # Reject large inversion against the source, excluding backfaces already present.
    assert np.isfinite(w).all() and len(w)==len(v)
def rounds(v,t):
    a,b,c=v[t,0:3].transpose(1,0,2)
    nn=unit(np.cross(b-a,c-a))
    align=np.sign((nn*v[t,3:6].sum(1)).sum(1))
    nn=nn*align[:,None]
    n=np.zeros((len(v),3))
    for j in range(3):np.add.at(n,t[:,j],nn)
    active=np.linalg.norm(n,axis=1)>.0001
    v[active,3:6]=unit(n[active])
def chamfer(grid,axis):
    # Midpoint cubic subdivision, wrapping only the circumferential coordinate.
    s=np.swapaxes(grid,0,axis)
    n=len(s)
    if axis==1:
        ring=s[:-1]
        a,b,c,d=np.roll(ring,1,axis=0),ring,np.roll(ring,-1,axis=0),np.roll(ring,-2,axis=0)
    else:
        ext=np.concatenate([2*s[:1]-s[1:2],s,2*s[-1:]-s[-2:-1]])
        a,b,c,d=ext[:-3],ext[1:-2],ext[2:-1],ext[3:]
    mid=(s[1:]+s[:-1])*.5
    mid[:,:,:3]=(-a[:,:,:3]+9*b[:,:,:3]+9*c[:,:,:3]-d[:,:,:3])/16.
    out=np.empty((2*n-1,*s.shape[1:]))
    out[::2]=s
    out[1::2]=mid
    return np.swapaxes(out,0,axis)

def solve_arm(v,t,upper):
    # Rig pivots are at 0 and 30 cm. Shape end regions as smooth matching caps, not separate balls.
    nr,nc=(28,27) if upper else (19,23)
    n=nr*nc
    assert np.min(t[t.max(1)>=n],initial=n)>=n
    arm=v[:n].copy().reshape(nr,nc,11)
    assert np.max(np.abs(arm[:,0,:3]-arm[:,-1,:3]))<1.e-5
    x,y,z=arm[:,:,:3].transpose(2,0,1)
    if upper:
        shoulder=1.-sat((y+.025)/.138)
        belly=np.exp(-((y-.145)/.085)**2)
        x*=1-.106*shoulder-.034*belly
        z*=1-.090*shoulder-.026*belly
        # Redistribute contour vertices onto a rounded elbow tip.
        joint=y-.300
        mask=sat((joint+.052)/.054)
        rr=np.sqrt(np.clip(.0445**2-np.clip(joint,-.019,.0442)**2,.00001,None))
        curve=1+mask*(rr/np.maximum(.001,np.hypot(x,z))-1)
        x*=curve; z*=curve
        y[0]=.3442
        y[-1]=-.069
        # Round the concave terminal ring underneath the singlet before capping it.
        theta=np.linspace(0.,2*np.pi,nc)
        x[-1]=.013*np.cos(theta)
        z[-1]=.016*np.sin(theta)
    else:
        taper=.076*np.exp(-((y-.057)/.074)**2)
        x*=1-taper
        z*=1-taper
        mask=1-sat((y+.009)/.049)
        rr=np.sqrt(np.clip(.0427**2-np.clip(y,-.041,.010)**2,.00001,None))
        curve=1+mask*(rr/np.maximum(.001,np.hypot(x,z))-1)
        x*=curve; z*=curve
    # Match the cross section over the lifted elbow. Wrist length and attachments are fixed.
    arm=chamfer(chamfer(arm,0),1)
    h,w,_=arm.shape
    s=arm[:,:,:3]
    du=np.roll(s[:,:-1],-1,axis=1)-np.roll(s[:,:-1],1,axis=1)
    du=np.concatenate([du,du[:,:1]],axis=1)
    dv=np.gradient(s,axis=0)
    normal=unit(np.cross(du,dv))
    assert np.mean((normal*arm[:,:,3:6]).sum(-1))>.82
    # Normal across the junction falls back to elbow-centred radial normal.
    radial=s.copy()
    radial[:,:,1]-=.30 if upper else 0
    weight=(1-sat((np.abs(radial[:,:,1])-.001)/.045))[:,:,None]
    arm[:,:,3:6]=unit(normal*(1-weight)+unit(radial)*weight)
    ids=np.arange(w*h).reshape(h,w)[:-1,:-1].ravel()
    tri=np.vstack([np.stack([ids,ids+1,ids+w],axis=1),np.stack([ids+w,ids+1,ids+w+1],axis=1)])
    out=arm.reshape(h*w,11)
    for start,sgn in [(0,1),((h-1)*w,-1)]:
        row=out[start:start+w-1]
        center=row.mean(0)
        center[0]=center[2]=0
        center[1]+=sgn*.001
        center[3:6]=(0.,sgn,0.)
        # Distal forearm end is tucked inside the existing glove or wrist.
        if start==0 and not upper:continue
        # Duplicate only the UV boundary. The fan cannot use a constant V strip.
        # Keep edge normals coincident while projecting the pole onto the XZ plane.
        edge=out[start:start+w].copy()
        edge[:,6:8]=.5+edge[:,[0,2]]*2.35
        center[6:8]=.5
        pos=np.arange(len(out),len(out)+w-1)
        new=np.stack([pos+1,pos,np.full(len(pos),len(out)+w)],axis=1)
        pts=np.vstack([out,edge,center])
        a,b,c=pts[new,0:3].transpose(1,0,2)
        if np.cross(b-a,c-a)[:,1].mean()*sgn<0:new=new[:,::-1]
        tri=np.vstack([tri,new])
        out=pts
    # Preserve Petr's independent fingers and all non-arm geometry.
    keep=t[t.min(1)>=n].astype(int)-n+len(out)
    return np.vstack([out,v[n:]]),np.vstack([tri,keep])

def shirt(v,t):
    # Keep garment and binding stitched together at the waist, leaving rib to move over shorts.
    w=v.copy()
    assert len(v)==10527
    rise=sat((.162-v[:,2])/.073)
    belt=np.arange(len(v))>=9546
    swell=np.where(belt,1.077,1.046)
    w[:,0]*=1+(swell-1)*rise
    w[:,1]*=1+(swell-1)*rise
    # Back of the shorts clears thigh tops. Forward edge of patch follows elastic.
    sel=(np.arange(len(v))>=8664)&(~belt)
    w[sel,1]*=1.+.069*np.exp(-((v[sel,2]+.057)/.051)**2)
    w[10461:,1]+=.0022
    return w
def leg(v):
    # In lowered stances the old upper edges of each shorts leg intersected the elastic.
    w=v.copy()
    f=1-sat((v[:,1]+.038)/.133)
    w[:,1]+=.042*f
    w[:,0]*=1.-.136*f
    w[:,2]*=1.-.227*f
    return w

def radial(rings,x,y,z):
    # Radius of the garment surface at azimuth of the given point. Correct for profile
    # changes between adjacent sewn rings with piecewise linear interpolation.
    theta=np.arctan2(y,x)
    rr=np.empty((len(theta),len(rings)))
    for i,ring in enumerate(rings):
        px,py=ring[:-1,:2].T
        rr[:,i]=np.interp(theta,np.arctan2(py,px),np.hypot(px,py),period=np.pi*2)
    return np.array([np.interp(h,rings[:,0,2],row) for h,row in zip(z,rr)])
def belt(rings,shade,offset):
    # Sew a continuous narrow woven band around the tunic. Conceal front seam behind bib.
    a,h=np.meshgrid(np.linspace(0,2*np.pi,81),[-.020,-.017,-.014,.014,.017,.020])
    x,y=np.sin(a.ravel()),np.cos(a.ravel())
    z=1.008+h.ravel()+.0028*np.cos(a.ravel()*2)
    radius=radial(rings,x,y,z)+.0045+.0015*(np.abs(h.ravel())<.015)
    v=np.zeros((len(x),11))
    v[:,:3]=np.stack([x*radius,y*radius,z],axis=1)
    v[:,3:6]=np.stack([x,y,0.*x],axis=1)
    v[:,6:8]=np.stack([a.ravel()/np.pi,h.ravel()*1.7],axis=1)
    v[:,8:]=shade*(1.+.22*(np.abs(h.ravel())==.017))[:,None]
    p=np.arange(len(x)).reshape(a.shape)[:-1,:-1].ravel()
    k=a.shape[1]
    t=np.vstack([np.stack([p,p+k,p+1],axis=1),np.stack([p+1,p+k,p+k+1],axis=1)])
    rounds(v,t)
    return v,t+offset
def coat(v,t):
    assert len(v)==10079
    q=v.copy()
    ix=np.arange(len(v))
    # Keep trousers inside the tunic. The original bottom ring was 4 cm too narrow.
    f=sat((q[:5293,2]-.638)/.132)
    q[:5293,0]*=1-.107*f
    q[:5293,1]*=1-.106*f
    rings=q[5293:6077].reshape(16,49,11)
    rings[0,:,0]*=1.285
    rings[0,:,1]*=1.167
    rings[1,:,0]*=1.066
    rings[1,:,1]*=1.029
    rings[2,:,0]*=1.016
    # Bring shoulder pad toward clavicle and flatten its outer edge.
    for i in [6657,7161]:
        pad=q[i:i+276]
        pad[:,0]*=.947
        pad[:,2]=1.376+(pad[:,2]-1.376)*.903
        pad[:,1]*=.961
    # Raised rib, smaller opening around the original moving neck.
    neck=q[6229:6345]
    f=sat((neck[:,2]-1.449)/.064)
    neck[:,2]+=.014*f
    neck[:,:2]*=(1.-.087*f)[:,None]
    # Wrap the two-sided straps over the collar and then down the back.
    for start in [9663,9739,9871,9947]:
        ribbon=q[start:start+76].reshape(19,4,11)
        ribbon[3:13,:,2]+=np.array([.008,.012,.014,.015,.017,.019,.017,.016,.014,.011])[:,None]
        for j in range(12,19):
            row=ribbon[j]
            x,y,z=row[:,:3].T
            inn=np.linspace(-.20,-.025,121)
            for k in range(4):
                ar=np.full_like(inn,x[k])
                zz=np.full_like(inn,z[k])
                err=np.hypot(ar,inn)-radial(rings,ar,inn,zz)
                y[k]=np.interp(.004,err[::-1],inn[::-1])
    # Old belt was two disconnected tubes crossing inside the jacket. Discard their
    # triangle groups, keep only the original straps and weave a continuous belt.
    keep=~(((t>=9815)&(t<9871))|(t>=10023)).any(1)
    old=t[keep].astype(int)
    # Recalculate sleeve and hem normals without altering the two-sided apron.
    mask=(old.min(1)>=5293)&(old.max(1)<6077)
    rounds(q,old[mask])
    g,gt=belt(rings,v[9663,8:],len(q))
    tv=np.vstack([q,g])
    tt=np.vstack([old,gt])
    used,inv=np.unique(tt.ravel(),return_inverse=True)
    return tv[used],inv.reshape(-1,3)
def sleeve(v):
    w=v.copy()
    x,y,z=w[:,:3].T
    # Keep the sewn elbow pivot. Reduce thickness at the cap, with a gradual transition into folds.
    f=1-sat((y+.038)/.197)
    x*=1-.128*f
    z*=1-.093*f
    y[625:901]*=.84
    # Add a little soft fabric shaping to remove the perfect sphere.
    a=np.arctan2(z,x)
    w[:,0]*=1.+.016*np.cos(4*a+21*y)*f
    w[:,2]*=1.+.013*np.sin(3*a+17*y)*f
    return w
def put(name,label,prev,layers):
    k='Cast17E_'+name
    path=here/(k+'.bin')
    spec=[]
    with path.open('wb') as f:
        for m,v,t in layers:
            assert np.isfinite(v).all() and t.min()>=0 and t.max()<len(v)
            assert np.max(np.abs(v[:,3:6]))<1.005
            v.astype('<f4').tofile(f);t.astype('<u4').tofile(f)
            spec.append((m,len(v),len(t)*3))
    records[k]=dict(label=label,original=prev,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),layers=spec)
def build():
    for key,r in reg.items():
        name=key.removeprefix('Cast17C_')
        who,part=name.split('_')
        if not (part in ('UpperL','UpperR','GuardL','GuardR','Body','Window','Top0','Top1') or part=='Work' and who!='Nikolay'):continue
        new=[]
        for m,v,t in read(key):
            if part=='Window' and m=='KioskCard10':
                badge=v[:,1]<-1.50
                assert badge.sum()==25
                v[badge,:3]-=[.116,0.,.082]
                print('badge',v[badge,0:3].mean(0))
            if part=='Body' and m=='FighterCotton09':v=shirt(v,t)
            if part.startswith(('Upper','Guard')) and m=='FighterSkin09':
                v,t=solve_arm(v,t,part.startswith('Upper'))
            if part=='Work' and m=='VectorTwill15':v,t=coat(v,t)
            if part.startswith('Top') and m=='VectorTwill15':v=sleeve(v)
            new.append((m,v,t))
        put(name,r['label'],'SM_'+key+'_'+r['sha256'][:9],new)
    gym={'Boris09':'Boris','Oleg09':'Oleg','Sasha09':'Sasha','FloorGleb':'Gleb','FloorIgor':'Igor','FloorPetr':'Petr','Misha11':'Misha'}
    for lab,_,_,_,_,origin,*_ in sc.actors:
        for prefix,person in gym.items():
            if not lab.startswith(prefix+'Thigh'):continue
            part=lab[len(prefix):].split('_')[0]
            ls=sc.load(origin.removeprefix('SM_'))
            layers=[]
            for m,v,t in ls:
                if m=='FighterCotton09':
                    v=leg(v)
                    if person in sc.teams:v[:,8:]*=sc.teams[person]
                if m=='FighterSkin09':v[:,8:]*=sc.cast[person][9]
                layers.append((m,v,t))
            put(person+'_'+part,lab,origin,layers)
    assert len(records)==62,len(records)
    (here/'parts.json').write_text(json.dumps(records,indent=2)+'\n','utf8')
    print(len(records),'updated sections',sum(sum(n for k,n,t in r['layers']) for r in records.values()),'verts')
records={}
if __name__=='__main__':build()
