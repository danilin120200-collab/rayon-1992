"""Evaluate shirt and body triangles over sampled 17F sparring keys, linear blend only.
This deliberately excludes GPU LOD, UE corrective pose drivers and collisions.
"""
from pathlib import Path
srcg=Path(__file__).parent/'genH.py'
exec(compile(srcg.read_text('utf8').split('w=out')[0],str(srcg),'exec'))
fkpath=out.parent/'motion17'/'rig.py'
bank={'__file__':str(fkpath)}
exec(compile(fkpath.read_text('utf8'),str(fkpath),'exec'),bank)
rest=bank['mesh']
fk=bank['fk']
def joint(f,b,cache):
    pt,q=fk(f,b,cache)
    return np.array([bank['turn'](q,e) for e in np.eye(3)]+[pt]).T
def crop(vertices,triangles,side):
    signed=vertices[:,0]*side
    valid=(vertices[:,2]>117)&(vertices[:,2]<148)&(signed>17.15)&(signed<39)
    selected=triangles[valid[triangles].all(axis=1)]
    subset,ix=np.unique(selected,return_inverse=True)
    return subset,ix.reshape(-1,3)
shirts=np.array([list(indices) for indices,slot in zip(F,M) if slot=='Jacket17'])
new=np.asarray(P,dtype=float)
tracks={}
for side in [-1,1]:
    indices,S=crop(original,shirts,side)
    samples,B=crop(body_ref,body_faces,side)
    points=np.vstack([original[indices],new[indices],body_ref[samples]])
    mat=[W[i] for i in indices]*2+[body_wt[i] for i in samples]
    active=sorted({b for d in mat for b in d})
    print('QA',side,len(indices),len(samples),active,flush=True)
    cache={}
    h=np.column_stack([points*[1,-1,1],np.ones(len(points))])
    xyz=[]
    for b in active:
        tf=joint(rest,b,cache)
        relative=(h[:,:3]-tf[:,3])@tf[:,:3]
        local=np.column_stack((relative,np.ones(len(h))))
        xyz.append(local*np.array([d.get(b,0.) for d in mat])[:,None])
    table=np.hstack(xyz)
    table/=table[:,3::4].sum(axis=1,keepdims=True)
    suffix='_l' if side>0 else '_r'
    shoulder=bone('upperarm'+suffix);elbow=bone('lowerarm'+suffix)
    axis=unit(elbow-shoulder)
    a=original[indices][S].mean(axis=1)-np.asarray(shoulder)
    radius=np.linalg.norm(a-np.outer(a@np.asarray(axis),np.asarray(axis)),axis=1)
    tracks[side]=(active,table,len(indices),S[radius<9.3],B)
report={}
for name in ['Gleb','Igor','Boris','Oleg','Petr','Misha','Sasha']:
    frames=json.loads((out.parent/'crowd17f'/('keys_'+name+'F.json')).read_text('utf8'))
    counts=[]
    for frame in frames:
        f={**rest,**frame}
        cache={}
        count=[0,0]
        for side,(active,table,n,S,B) in tracks.items():
            raw=table@np.hstack([joint(f,b,cache) for b in active]).T
            bodytree=BVHTree.FromPolygons(raw[2*n:].tolist(),B.tolist(),all_triangles=True)
            for i in (0,1):
                shirt=BVHTree.FromPolygons(raw[n*i:n*(i+1)].tolist(),S.tolist(),all_triangles=True)
                count[i]+=len(shirt.overlap(bodytree))
        counts.append(count)
    report[name]={'samples':len(counts),'beforeAfter':np.sum(counts,axis=0).tolist(),'peak':np.max(counts,axis=0).tolist()}
    print('CHECK',name,report[name],flush=True)
(out/'sleeveQA.json').write_text(json.dumps(report,indent=2),encoding='utf8')
