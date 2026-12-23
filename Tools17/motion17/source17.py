"""Retarget Game Animation Sample UEFN locomotion onto the local Victor skeleton."""
from rig import *
def decode(x):
    a,b=x.translation,x.rotation
    return [float(k) for k in (a.x,a.y,a.z,b.x,b.y,b.z,b.w)]
def process(name,doc):
    frames,ref=doc['keys'],doc['ref']
    offset={b:qmul(inv(fk(ref,b)[1]),fk(mesh,b)[1]) for b in bones}
    fs=[]
    ratio=length(mesh['pelvis'][:3])/length(ref['pelvis'][:3])
    for f in frames:
        p={}
        for b in bones:
            parent=parents[b]
            # Transfer rotations by matching parent and child reference axes.
            q=unit(qmul(qmul(inv(offset[parent]),f[b][3:7]),offset[b])) if parent in offset else unit(mesh[b][3:7])
            pos=mesh[b][:3]
            if b=='pelvis':pos=mul(f[b][:3],ratio)
            p[b]=pos+q
        fs.append(p)
    floor=sorted(min(fk(f,'ball_'+s)[0][2] for s in 'lr') for f in fs)
    h=1.15-floor[max(0,len(fs)//20)]
    for f in fs:f['pelvis'][2]+=h
    if 'Turn' not in name:
        for i in range(4):
            t=(1-i/4)*.5
            for b in bones:
                a,z=fs[i][b],fs[-1-i][b]
                fs[i][b]=lerp(a[:3],z[:3],t)+qmix(a[3:7],z[3:7],t)
                fs[-1-i][b]=lerp(z[:3],a[:3],t)+qmix(z[3:7],a[3:7],t)
    print('GASP17 floor correction',name,h,ratio,look(fs[0]))
    check(name,fs)
    save('keys_Gasp_'+name,fs)
    return fs
def export(dest,body,bake):
    import unreal as u
    E=u.EditorAssetLibrary
    paths=read('staged17')
    reg=u.AssetRegistryHelpers.get_asset_registry()
    reg.scan_paths_synchronous(['/Game/Characters/UEFN_Mannequin','/Game/Misc'],True)
    opts=u.AnimPoseEvaluationOptions()
    opts.should_retarget=False
    opts.extract_root_motion=False
    opts.incorporate_root_motion_into_pose=True
    for name,p in paths.items():
        try:
            a=E.load_asset(p)
            if not a:continue
            ref=a.get_editor_property('skeleton').get_reference_pose()
            common=set(map(str,ref.get_bone_names()))
            assert set(bones)<=common,sorted(set(bones)-common)
            n=round(a.get_play_length()*30)
            doc={'source':p,'fps':30,'ref':{b:decode(ref.get_bone_pose(b)) for b in bones},'keys':[]}
            for i in range(n+1):
                pose=a.get_anim_pose_at_time(min(a.get_play_length(),i/30),opts)
                doc['keys'].append({b:decode(pose.get_bone_pose(b)) for b in bones})
            save('gasp17_'+name,doc)
            print('GASP17 motion',name,p,n,doc['keys'][0]['root'],doc['keys'][-1]['root'])
            fs=process(name,doc)
            bake('Gasp_'+name,fs)
        except Exception:
            import traceback
            print('GASP17',name,traceback.format_exc())
