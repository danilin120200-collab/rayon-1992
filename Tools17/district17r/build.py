from pathlib import Path
import numpy as np,json,hashlib
out=Path(__file__).resolve().parent
w=out.parent
def data(d,f):return json.loads((w/d/(f+'.json')).read_text('utf-8-sig'))
def read(d,key,ls):
    b=bytearray((w/d/(key+'.bin')).read_bytes())
    off=0
    for s,n,t in ls:
        v=np.frombuffer(b,dtype='<f4',count=11*n,offset=off).reshape(-1,11)
        off+=44*n
        tri=np.frombuffer(b,dtype='<u4',count=t,offset=off).reshape(-1,3)
        off+=4*t
        yield s,v,tri
    assert off==len(b)
def sources():
    for key,label in [('Stairwell134','Stairwell11_117'),('DoorStops134','DoorStops134')]:yield 'dom134',key,label,data('dom134','dom134')[key]
    yield 'yard133','FlatReturn133','FlatReturn133',data('yard133','yard133')['meshes']['FlatReturn133']
    for i,rec in enumerate(data('geom136','parts')['Apartment11']['parts']):
        if i in (0,1,3):yield 'geom136',rec['key'],'Split136_Apartment11_120_'+str(i),rec['layers']
    yield 'plant17q','WorkshopDressing17Q','WorkshopDressing15',data('plant17q','assets')['WorkshopDressing17Q']['layers']

# Units are metres in the modelling files. The actual UE door bounds in Q2
# are centred at 1783.1911 cm. The two hallway walls end at 1728.1 and 1906.7.
shift=.342089
def build():
    meta={}
    for d,key,label,ls in sources():
        if d=='geom136':continue  # room returns perpendicular to the door, not part of the jamb
        name=key.replace('17Q','')+'17R'
        buf=bytearray()
        layers=[]
        for s,v,t in read(d,key,ls):
            x,y,z=v[:,:3].T
            if d=='plant17q':
                m=(abs(x+154.54)<1.62)&(y>-14.9)&(y<-13.27)&(z<2.17)
                assert not (m[t].any(1)&~m[t].all(1)).any(),s
                y[m]-=.32
                # chimney plinth has maximum radius 136.4cm at floor level
                if m.any():assert np.min(np.hypot(x[m]+153.59,y[m]+12.26))>1.41
            elif d=='yard133':
                if s=='Brocade':
                    # Stretch only the paper at the reveals. Keep pattern density and
                    # the original world-aligned wall above the moulding.
                    for face in t.reshape(-1,6):
                        f=np.unique(face)
                        if z[f].min()>2.82:continue
                        lo,hi=y[f].min(),y[f].max()
                        ids=f[y[f]>(lo+hi)/2] if hi<18 else f[y[f]<(lo+hi)/2]
                        uvs=v[f,6:8]
                        slope=(uvs[y[f].argmax()]-uvs[y[f].argmin()])/(hi-lo)
                        slope[np.argmin(abs(slope))]=0
                        y[ids]+=shift
                        v[ids,6:8]+=slope*shift
                elif s!='Panel':
                    y[y<18.5]+=shift
                    if s=='Wood':
                        # Add a matching short length of skirting across the newly exposed wall.
                        box=v[t.flatten(),:3].reshape(-1,3,3)
                        sel=(box[:,:,0].min(1)>1.668)&(box[:,:,0].max(1)<1.726)&(box[:,:,1].min(1)>18.77)&(box[:,:,2].max(1)<.84)
                        ids,idx=np.unique(t[sel],return_inverse=True)
                        extra=v[ids].copy()
                        assert len(extra)==24,(len(extra),extra[:,:3])
                        extra[:,1]=17.28+(extra[:,1]-extra[:,1].min())/(extra[:,1].max()-extra[:,1].min())*.27
                        t=np.vstack([t,(idx.reshape(-1,3)+len(v)).astype('<u4')])
                        v=np.vstack([v,extra])
            else:
                m=(x<1.8)&(x>1.3)&(y>17.06)&(y<18.48)&(z<3.49)
                y[m]+=shift
            layers.append([s,len(v),t.size])
            buf+=v.astype('<f4').tobytes()+t.astype('<u4').tobytes()
        (out/(name+'.bin')).write_bytes(buf)
        meta[name]=dict(label=label,base='SM_'+key,layers=layers,digest=hashlib.sha256(buf).hexdigest())
        print(name,len(buf))
    (out/'assets.json').write_text(json.dumps(meta,indent=2)+'\n','utf8')
if __name__=='__main__':build()
