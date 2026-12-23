"""Rebuild the four motor supplies and six lathe faceplates without modifying F.

Offline: run this file with Blender's bundled Python and NumPy. In the editor,
run fans17g after resume08 and industrial17f. The session owner saves the level.
"""
def bake_fans17g():
    from pathlib import Path
    from math import tau, cos, sin
    import json,numpy as np
    w=Path(__file__).resolve().parent
    dst=w/'fans17g'
    dst.mkdir(exist_ok=True)
    lib=(w.parent/'lab17/Rayon1992/SourceArt/mesh.py').read_text('utf-8-sig')
    # Import only the project's vertex-format helpers. Never run its startup writes.
    api={}
    exec(lib[:lib.index('root=')]+lib[lib.index('def mat('):lib.index('def save_world(')],api)
    Mesh=api['Mesh']
    rgb=api['rgb']
    api['world']=desc={'materials':{},'meshes':{},'assignments':{}}
    api['out']=dst
    def read(base,file,key):
        root=w/base
        defs=json.loads((root/file).read_text('utf8'))['meshes'][key]
        with (root/(key+'.bin')).open('rb') as f:
            for k,n,t in defs:
                v=np.fromfile(f,'<f4',n*11).reshape(-1,11)
                ix=np.fromfile(f,'<u4',t).reshape(-1,3)
                assert np.isfinite(v).all() and ix.max()<n
                yield k,v,ix
            assert not f.read(1)
    def push(m,k,v,ix):
        used,ids=np.unique(ix,return_inverse=True)
        vv=v[used]
        m.add(k,vv[:,:3],vv[:,3:6],vv[:,6:8],vv[:,8:],ids.reshape(-1,3))
    def export(m,old,labels):
        for k,(vs,ts) in m.layers.items():
            desc['materials'][k]={}
            v=np.asarray(vs,dtype='<f4')
            a,b,c=v[np.asarray(ts).reshape(-1,3),:3].transpose((1,0,2))
            assert np.min(np.linalg.norm(np.cross(b-a,c-a),axis=1))>1.e-10,k
        m.save()
        for label in labels:desc['assignments'][label]=[old,m.name]
    def supply(m,index):
        # The old cable terminated in the FAN HUB. Power now runs from the real
        # terminal block through conduit to a fused drop NEXT TO the extractor.
        x,h=(-.459,2.156) if not index else (-.545,2.269)
        pt=np.array([[x,.335,h],[x,1.052,h-.403],[-1.08,1.526,1.965],[-1.08,1.336,3.396]])
        a,b,c,d=pt
        sides=10
        steps=36
        points=[];normals=[];uv=[];tri=[]
        old=None
        arc=0.
        for j in range(steps+1):
            t=j/steps
            s=1.-t
            center=s**3*a+3*s*s*t*b+3*s*t*t*c+t**3*d
            tangent=s*s*(b-a)+2*s*t*(c-b)+t*t*(d-c)
            tangent/=np.linalg.norm(tangent)
            if old is not None:arc+=np.linalg.norm(center-old)
            old=center
            normal=np.cross(tangent,[1.,0.,0.])
            normal/=np.linalg.norm(normal)
            side=np.cross(tangent,normal)
            for i in range(sides+1):
                u=tau*i/sides
                q=cos(u)*normal+sin(u)*side
                points.append(center+.018*q)
                normals.append(q)
                uv.append((i/sides,arc/.25))
                if i<sides and j<steps:
                    v=j*(sides+1)+i
                    tri.extend((v,v+1,v+sides+2,v,v+sides+2,v+sides+1))
        m.add('Iron',np.asarray(points),normals,uv,'2d302a',tri)
        # Entire cable tube must be outboard of both spinning disk AND square housing.
        p=np.asarray(points)
        delta=np.maximum(0.,np.abs(p-[-1.153,.682,2.893])-[.224,.522,.445])
        gap=np.min(np.linalg.norm(delta,axis=1))
        print(m.name,'minimum cable gap outside expanded grille bounds, mm',round(gap*1000,1))
        assert gap>.055
        # Compression nuts and insulating collars. The conduit runs at board height.
        m.rod('Nickel',(x,.302,h),(x,.345,h),.034,'a48f64',6)
        m.rod('Iron',(x,.332,h),(x,.361,h-.014),.027,'434144',12)
        m.box('Powder17F',-1.128,1.336,3.506,.222,.237,.204,'4b5c53',.634)
        m.box('Iron',-1.011,1.336,3.506,.022,.217,.179,'738579')
        m.rod('Nickel',(-1.08,1.336,3.373),(-1.08,1.336,3.421),.032,'a69364',6)
        for t in (-1,1):
            for s in (-1,1):
                m.rod('Nickel',(-1.006,1.336+s*.079,3.506+t*.06),(-.991,1.336+s*.079,3.506+t*.06),.011,'b5a789',6)
    for i,key in enumerate(('DrillDrop17G','MillDrop17G')):
        m=Mesh(key)
        old='Control17F'+str(i)
        for k,v,ix in read('industrial17f','parts.json',old):
            if k=='Iron':
                # F cable was exported as twelve open six-point rings, five sides each.
                assert ix[-120:].min()==len(v)-144 and ix[:-120].max()<len(v)-144
                assert np.allclose(v[-144:,8:],rgb('30322d'))
                assert np.allclose(v[-144:,:3].max(0),[-.466718,.701823,2.897829],atol=1.e-5)
                ix=ix[:-120]
            push(m,k,v,ix)
        supply(m,i)
        export(m,old,['Tools17FM'+str(n) for n in (i,i+2)])
    m=Mesh('Lathe17G')
    for k,v,ix in read('plant15','plant15.json','Lathe15'):
        if k=='Iron':
            def color(c,count):
                mask=np.isclose(v[:,8:],rgb(c)).all(1)
                assert mask.sum()==count,(c,mask.sum())
                return mask
            louvres=color('252e29',240)
            # Five vents on each service door sat 6 mm FORWARD of the plates.
            v[louvres,2]-=.145
            assert v[louvres,2].min()>.225 and v[louvres,2].max()<.48
            erase=np.zeros(len(v),bool)
            # Preserve the physical index scales. Replace only complete boxes under
            # the badge. Retain the UV islands for all engravings and all levers.
            for c,count in [('514e43',288),('303e37',1176)]:
                pieces=np.where(color(c,count))[0].reshape(-1,24)
                for q in pieces:
                    y=v[q,1]
                    if y.max()>-1.494 and y.min()<-1.098:erase[q]=True
            assert erase.any() and (erase[ix].any(axis=1)==erase[ix].all(axis=1)).all()
            ix=ix[~erase[ix].any(axis=1)]
        if k=='VectorPrint15':
            assert len(v)==4 and np.isclose(v[:,0],.533).all()
            # Lower the tag clear of the collar on the bottom centre speed dial.
            v[:,0]=.553
            v[:,2]-=.03
            assert v[:,2].max()<1.04
        push(m,k,v,ix)
    m.box('Iron',.534,-1.296,.979,.034,.369,.126,'2e362e')
    # Independent collision, material slot assignments and six transforms are preserved.
    export(m,'Lathe15',['Lathe133_'+str(i) for i in range(6)])
    (dst/'parts.json').write_text(json.dumps({k:desc[k] for k in ('meshes','assignments')},indent=2),'utf8')
    print('Fans17G export',len(desc['meshes']),'meshes,',len(desc['assignments']),'rebindings')

def install_fans17g():
    global assets
    import json
    folder=scratch/'fans17g'
    spec=json.loads((folder/'parts.json').read_text('utf8'))
    lookup={a.get_actor_label():a for a in actors.get_all_level_actors()}
    assert len(spec['assignments'])==10 and len(spec['meshes'])==3
    targets=[]
    for label,(old,new) in spec['assignments'].items():
        a=lookup[label]
        c=a.static_mesh_component
        assert c.static_mesh.get_name() in ('SM_'+old,'SM_'+new),(label,c.static_mesh.get_name())
        mats_here=[c.get_material(i) for i in range(len(spec['meshes'][new]))]
        assert all(mats_here),label
        targets.append((label,a,c,new,mats_here,str(c.get_collision_profile_name())))
    previous=assets
    try:
        assets=folder
        for key in {k for layers in spec['meshes'].values() for k,n,t in layers}:
            if not mats.get(key):mats[key]=E.load_asset('/Game/Surface/M_'+key)
            assert mats.get(key),key
        built={name:build_mesh(name,layers) for name,layers in spec['meshes'].items()}
    finally:assets=previous
    for label,a,c,new,prev,collision in targets:
        a.modify();c.modify()
        c.set_static_mesh(built[new])
        for i,material in enumerate(prev):
            if c.get_material(i)!=material:c.set_material(i,material)
        assert c.static_mesh==built[new] and str(c.get_collision_profile_name())==collision,label
        assert all(c.get_material(i)==material for i,material in enumerate(prev)),label
    print('Fans17G installed three revised meshes, ten checked bindings')
if 'scratch' in globals() and 'build_mesh' in globals():
    install_fans17g()
elif __name__=='__main__':
    bake_fans17g()
