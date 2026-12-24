"""Verify the binary delta independently of the UE editor and compile a type proof.
Pass --proof to save unlit orthographic depth-tested card previews, not game screenshots.
"""
import json,sys,struct,zlib,runpy
import numpy as np
from art import read,HERE,OLD,digest,clear,rgb

def backing(data,first,lines):
    """Check support at five positions per inscription in the original geometry."""
    tri=np.vstack([v[q[:first] if k=='Iron' else q,:3] for k,v,q in data]).astype(float)
    x,y,z=tri.transpose(2,0,1)
    eps=1.e-9
    det=(z[:,1]-z[:,2])*(x[:,0]-x[:,2])+(x[:,2]-x[:,1])*(z[:,0]-z[:,2])
    ok=abs(det)>eps
    det[~ok]=1
    gaps=[]
    for a in lines:
        px,py,pz=a['position']
        w,h=a['size']
        if a['upright']:w,h=h,w
        # The oil labels wrap around existing round tins. Radio nameplate
        # sits over the top of a recessed tuning dial.
        limit=.047 if a['topic']=='oil' else (.016 if a['text']=='ВЭФ' else .0051)
        for sx,sz in ((0,0),(-1,-1),(-1,1),(1,-1),(1,1)):
            dx=px+.47*w*sx-x[:,2]
            dz=pz+.47*h*sz-z[:,2]
            l=((z[:,1]-z[:,2])*dx+(x[:,2]-x[:,1])*dz)/det
            m=((z[:,2]-z[:,0])*dx+(x[:,0]-x[:,2])*dz)/det
            depth=l*y[:,0]+m*y[:,1]+(1-l-m)*y[:,2]
            hit=ok&(l>=-eps)&(m>=-eps)&(l+m<1+eps)&(depth<py+.002)
            assert hit.any(),a
            gap=py-depth[hit].max()
            assert .002<gap<limit,(a,gap)
            gaps.append(gap)
    return dict(samples=len(gaps),minimum_separation_mm=round(1000*min(gaps),2))

def check():
    new=json.loads((HERE/'assets.json').read_text('utf8'))
    old=json.loads((OLD/'assets.json').read_text('utf8'))
    proofs=json.loads((HERE/'proof.json').read_text('utf8'))
    assert set(new)=={'VektorOffice17R','Nina17R'}
    report={}
    for name,r in new.items():
        key=name[:-3]
        base=key+'17Q'
        o=old[base]
        assert o['label']==r['label'] and r['base']=='SM_'+base
        assert digest(OLD/(base+'.bin'))==o['digest']==r['input_sha256']
        assert digest(HERE/(name+'.bin'))==r['digest']
        assert [x[0] for x in r['layers']]==[x[0] for x in o['layers']]
        olddata=list(read(OLD/(base+'.bin'),o['layers']))
        newdata=list(read(HERE/(name+'.bin'),r['layers']))
        # Exercise the exact parser the UE upload uses before handing it off.
        get=runpy.run_path(str(OLD/'editor.py'))['readmesh']
        get.__globals__['here']=HERE
        assert sum(len(t) for v,t in get(name,r))==sum(len(t) for k,v,t in newdata)
        kept=added=0
        for (src,v0,i0),(slot,v,q) in zip(olddata,newdata):
            assert slot==src and np.isfinite(v).all() and len(q)>0
            if slot!='Iron':
                assert v.tobytes()==v0.tobytes() and q.tobytes()==i0.tobytes(),slot
                kept+=len(q)
                continue
            vv,qq,removed=clear(key,v0,i0)
            assert removed==r['removed']
            assert np.array_equal(vv,v[:len(vv)]) and np.array_equal(qq,q[:len(qq)])
            kept+=len(qq)
            split=-40 if key=='VektorOffice' else -54
            def foreground(vertices,indices):
                p=vertices[indices]
                return p[(p[:,:,1]>split).any(1)]
            assert np.array_equal(foreground(v,q),foreground(v0,i0))
            added=len(q)-len(qq)
            assert len(qq)==r['first_new'] and added==r['new_faces']
            indices=q[len(qq):]
            assert indices.min()>=len(vv)
            tri=v[indices]
            assert tri[:,:,1].max()<split
            n=np.cross(tri[:,1,:3]-tri[:,0,:3],tri[:,2,:3]-tri[:,0,:3])
            assert (n*tri[:,0,3:6]).sum(axis=1).min()>1e-8
            uv=tri[:,1:,6:8]-tri[:,:1,6:8]
            area=np.linalg.det(uv)
            assert np.abs(area).min()>1e-7
            # UE may store UVs as binary16. Check the packed UV triangle for
            # collapse, reversed orientation and excess area distortion.
            half=tri[:,:,6:8].astype(np.float16).astype(np.float32)
            packed=np.linalg.det(half[:,1:,:]-half[:,:1,:])
            assert (packed*area>0.).all()
            error=float(np.abs(packed/area-1).max())
            assert error<.04
            # DynamicMesh refuses non-manifold edges. Each glyph contour
            # contributes at most two triangles per shared index pair.
            e=np.sort(np.vstack((indices[:,[0,1]],indices[:,[1,2]],indices[:,[0,2]])),axis=1)
            assert np.unique(e,axis=0,return_counts=True)[1].max()<=2
            assert np.all(n[:,1]>=0.)
        lines=proofs[name]
        spines=[d for d in lines if d['topic']=='spine']
        years=[d for d in lines if d['topic']=='year']
        qty=14 if key=='VektorOffice' else 22
        assert len(spines)==qty and len(years)==(2 if qty==14 else 4)
        assert len([d for d in lines if d['topic']=='index'])==qty
        assert all(d['upright'] for d in spines)
        lo,hi=np.round(np.array([min(d['size'][1] for d in spines),max(d['size'][1] for d in spines)])*1000.,1)
        assert lo>=42 and hi<=55
        report[name]=dict(unchanged_triangles=kept,added_triangles=added,
                          net_triangles=added-sum(r['removed'].values()),spines=len(spines),
                          cap_height_mm=[lo,hi],print_count=len(lines),counter_preserved=True,
                          max_half_uv_area_error_pct=round(error*100,2),
                          backing=backing(newdata,r['first_new'],lines))
        if '--proof' in sys.argv:
            proof(name,newdata,r['first_new'])
    (HERE/'validation.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
    print(report)

def save(path,a):
    def chunk(k,data):
        return struct.pack('>I',len(data))+k+data+struct.pack('>I',zlib.crc32(k+data))
    h,w,_=a.shape
    body=b''.join(b'\0'+row.tobytes() for row in a)
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+
                     chunk(b'IDAT',zlib.compress(body,5))+chunk(b'IEND',b''))

def proof(name,data,first):
    left,bottom,width,height,zmax=((-123.49,1.176,2.85,1.08,-41.) if name.startswith('Vektor') else (242.42,.605,2.55,1.89,-55.4))
    scale=1000.
    W,H=round(width*scale),round(height*scale)
    c=np.full((H,W,3),65,np.uint8)
    z=np.full((H,W),-100.,np.float32)
    marked=np.zeros((H,W),np.bool_)
    for slot,v,q in data:
        verts=v[q,:3].astype(float)
        u=(left-verts[:,:,0])*scale
        l=H-(verts[:,:,2]-bottom)*scale
        ok=((verts[:,:,1]<=zmax).all(1)&(u.max(1)>0)&(u.min(1)<W)&(l.max(1)>0)&(l.min(1)<H))
        for i in np.flatnonzero(ok):
            x1,x2,x3=u[i];y1,y2,y3=l[i]
            denom=(y2-y3)*(x1-x3)+(x3-x2)*(y1-y3)
            if denom>=-1.e-7: continue
            xmin=max(0,int(u[i].min()));xmax=min(W,int(u[i].max())+1)
            ymin=max(0,int(l[i].min()));ymax=min(H,int(l[i].max())+1)
            Y,X=np.ogrid[ymin:ymax,xmin:xmax]
            a=((y2-y3)*(X+.5-x3)+(x3-x2)*(Y+.5-y3))/denom
            b=((y3-y1)*(X+.5-x3)+(x1-x3)*(Y+.5-y3))/denom
            depth=a*verts[i,0,1]+b*verts[i,1,1]+(1-a-b)*verts[i,2,1]
            sel=np.s_[ymin:ymax,xmin:xmax]
            visible=(a>=0)&(b>=0)&(a+b<=1)&(depth>z[sel])
            z[sel][visible]=depth[visible]
            c[sel][visible]=(255*np.clip(v[q[i,0],8:11],0.,1.)**(1/2.2)).astype(np.uint8)
            marked[sel][visible]=slot=='Iron' and i>=first
    def downsample(s):
        w=W//s;h=H//s
        return c[:h*s,:w*s].reshape(h,s,w,s,3).mean(axis=(1,3)).astype(np.uint8)
    assert marked.sum()>50000
    save(HERE/('qa-'+name+'.png'),downsample(2))
    save(HERE/('qa-small-'+name+'.png'),downsample(4))

if __name__=='__main__':check()
