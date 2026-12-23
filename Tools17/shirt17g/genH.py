from pathlib import Path
out=Path(__file__).resolve().parent
src=out.parent/'fit17'/'courtyard.py'
base=src.read_text(encoding="utf-8-sig")
exec(compile(base[:base.index("def finalize():")],str(src),'exec'),dict1:={'__file__':str(src)})
globals().update(dict1)
# Preserve Courtyard17 source topology, UVs, weights and clothing slot order.
# Estimate each biceps centre from the actual body crop, not the shoulder pivot.
body=source('Body17')
skin=BVHTree.FromPolygons([v.co[:] for v in body.data.vertices],[tuple(f.vertices) for f in body.data.polygons],all_triangles=True)
jacket_ids={i for ids,k in zip(F,M) if k=='Jacket17' for i in ids}
original=np.array(P,dtype=float)
report={}
for suffix in ('_l','_r'):
    shoulder=bone('upperarm'+suffix);elbow=bone('lowerarm'+suffix)
    axis=unit(elbow-shoulder)
    radial=unit(axis.cross(V((0,1,0))))
    across=unit(axis.cross(radial))
    def local(q):
        return [(q-shoulder).dot(a) for a in (axis,radial,across)]
    surface=np.asarray([local(v.co) for v in body.data.vertices])
    sample=surface[(surface[:,0]>13)&(surface[:,0]<22)&(np.linalg.norm(surface[:,1:],axis=1)<10)]
    assert len(sample)>43
    center=np.percentile(sample[:,1:],[3,97],axis=0).mean(axis=0)
    # Smootherstep starts 6 cm after shoulder; armhole and torso stay anchored.
    # Preserve the original hem folds and knit texture. Millimetre-scale allowance
    # is largest where the bare arm meets the sleeve during a hook.
    selected=[]
    for i in jacket_ids:
        t,u,v=local(P[i])
        if t<6 or t>23:continue
        d=radial*(u-center[0])+across*(v-center[1])
        if d.length<.9 or d.length>10:continue
        influence=sum(wt for k,wt in W[i].items() if 'arm' in k and k.endswith(suffix))
        strength=smooth((t-6.)/8.35)*smooth((10.-d.length)/1.9)*smooth((influence-.07)/.49)
        if strength<.001:continue
        ease=.77+.118*smooth((t-14.4)/3.7)
        # Fit to the upper-arm skin envelope at the actual garment angle.
        # Sample both sides of the cropped MetaHuman mesh's upper boundary.
        direction=d.normalized()
        dh=strength*.54*smooth((t-13.)/6.)
        centerpt=P[i]-d+axis*dh
        want=ease*strength
        if t>8. and d.length>1.5 and influence>.18:
            for step in (0.,-.45,.45,1.15,2.1,3.55,5.25,7.15):
                pt=centerpt+axis*step
                hit,normal,face_idx,dist=skin.ray_cast(pt+direction*9.5,-direction,9.3)
                if hit is None:continue
                need=9.5-dist-d.length+.57-min(.37,abs(step)*.065)
                want=max(want,min(2.42,need)*smooth((t-8.)/4.42)*smooth((influence-.18)/.37))
        # The posterior armhole is pinched at the edge of the body crop. Ease
        # through it with a soft patch, with no global increase of shoulder size.
        delta=P[i]-shoulder
        offset=V((3.63 if suffix=='_l' else -3.63,3.54,-14.46))
        want+=.66*math.exp(-((delta-offset).length/2.63)**2)*strength
        P[i]+=direction*want+axis*dh
        selected.append(i)
    # Relax only the displacement (not the knit surface) across UV islands and
    # the open hem. A lower bound preserves clearance at the crop boundary.
    from mathutils.kdtree import KDTree
    tree=KDTree(len(selected))
    for i in selected:tree.insert(original[i].tolist(),i)
    tree.balance()
    for _ in range(3):
        q=np.array(P,dtype=float)-original
        for i in selected:
            samples=tree.find_range(original[i].tolist(),1.72)
            if len(samples)<2:continue
            val=sum((q[k]*max(.05,1.-d/1.76) for co,k,d in samples))/sum(max(.05,1.-d/1.76) for co,k,d in samples)
            if float(np.linalg.norm(val))>float(np.linalg.norm(q[i])): P[i]=V(original[i]+q[i]*.32+val*.68)
    delta=np.linalg.norm(np.asarray(P)[selected]-original[selected],axis=1)
    report[suffix]=dict(center=center.tolist(),count=len(selected),mean_cm=float(delta.mean()),peak_cm=float(delta.max()))
    print('Sleeve',suffix,report[suffix])
    assert len(selected)>300 and delta.max()<3.35
# Delete the body reference before FBX export, keeping its positions for QA.
body_wt=weights(body)
body_ref=np.array([v.co[:] for v in body.data.vertices])
body_faces=np.array([tuple(f.vertices) for f in body.data.polygons])
bodyrig=body.find_armature()
for mesh_object in [body,bodyrig]:
    bpy.data.objects.remove(mesh_object,do_unlink=True)
bpy.context.view_layer.update()
w=out
# Original exporter runs in this directory, preserving old asset and palette.
emit=base[base.index('def finalize():'):].replace('Courtyard17','Courtyard17H').replace("palette_npc.json","slotsH.json")
exec(compile(emit,str(src),'exec'),globals())
assert len(P)==16158 and len(F)==27328
report['triangles_and_polygons']=len(F)
report['bones']=len(rig.data.bones)
(out/'sleevesH.json').write_text(json.dumps(report,indent=2),encoding='utf8')
