"""Offline export checks and optional after-run check. Use Blender Python with NumPy."""
from pathlib import Path
import numpy as np
import hashlib,json,re,sys
here=Path(__file__).resolve().parent
def run():
    data=json.loads((here/'assets.json').read_text('utf8'))
    assert len(data)==3
    xref={}
    for name,row in data.items():
        path=here/(name+'.bin')
        assert hashlib.sha256(path.read_bytes()).hexdigest()==row['digest']
        source=here.parent/('plant15' if row['base']=='SM_WorkshopDressing15' else 'plant17p')/(row['base'][3:]+'.bin')
        assert hashlib.sha256(source.read_bytes()).hexdigest()==row['input_sha256']
        result=xref[name]={'triangleCount':0,'labelsFacingViewer':0}
        with path.open('rb') as f:
            for k,n,t in row['layers']:
                v=np.fromfile(f,'<f4',n*11).reshape(-1,11)
                ix=np.fromfile(f,'<u4',t).reshape(-1,3)
                assert np.isfinite(v).all() and len(v)==n and ix.max()<n and len(ix)*3==t
                result['triangleCount']+=len(ix)
                tri=v[ix,:3]
                norm=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
                assert (np.linalg.norm(norm,axis=1)>1.e-10).all()
                if k not in ('KioskKnit09','KioskHands09'):
                    assert (np.sum(norm*v[ix,3:6].mean(1),axis=1)>=-1.e-9).all()
                a=tri.mean(axis=1)
                x,y,z=a.T
                if k=='Wood' and name=='VektorOffice17Q':
                    worktop=(np.abs(tri[:,:,2]-1.049)<.00015).all(1)&(norm[:,2]>0.)
                    assert worktop.sum()==2
                    result['deskTopFaces']=int(worktop.sum())
                if k=='Iron':
                    if name=='VektorOffice17Q':
                        coffee=(np.hypot(x+125.013,y+39.208)<.04)&(np.abs(z-1.1415)<.0001)
                        assert coffee.sum()>=35
                        result['liquidDepthBelowRimMm']=21.5
                        labels=(x>-126.21)&(x<-125.51)&(y>-41.24)&(y<-41.20)&(norm[:,1]>0.)
                    elif name=='Nina17Q':
                        labels=(x>240.03)&(x<240.65)&(y>-55.508)&(y<-55.498)&(norm[:,1]>0.)
                    else:
                        labels=(y>-13.505)&(y<-13.485)&(z>1.92)&(z<2.01)&(norm[:,1]<0.)
                    result['labelsFacingViewer']=int(labels.sum())
            assert not f.read(1)
        assert result['labelsFacingViewer']>30
    (here/'validation.json').write_text(json.dumps(xref,indent=2)+'\n','utf8')
    print(xref)
def live(path):
    t=Path(path).read_text('utf-8-sig',errors='replace')
    assert 'LogExit: Exiting' in t
    assert not re.search(r'(?im)^(?:LogScript: Warning|Log\w+: Error:|Fatal error|Assertion failed|.*?Failed to load /Game/)',t)
    m=re.search(r'17Q\.Depot\.Cashier.*?X=([-\d.]+) Y=([-\d.]+) Z=([-\d.]+)',t,re.DOTALL)
    assert m,'missing cashier contact'
    x,y,z=map(float,m.groups())
    print('Cashier contact XYZ',x,y,z,'clearance',x+5284.9)
    assert -5260<x<-5228 and abs(y-24142)<15 and 74<z<115,'inspect input, collision and QA images'
if __name__=='__main__':
    run()
    if len(sys.argv)>1:live(sys.argv[1])
