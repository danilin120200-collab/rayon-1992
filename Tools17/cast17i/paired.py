"""Paired 17J fallback for the return gesture. Execute after resume08.
Do not install unless the runtime face/body clock correction still clips.
"""
import json,sys,math
from pathlib import Path
from bisect import bisect_left

def author(folder):
    sys.path.insert(0,str(folder.parent/'motion17'))
    try:
        import rig
    finally:
        sys.path.pop(0)
    pose=json.loads((folder.parent/'act17e/keys_BrushC.json').read_text('utf8'))
    assert len(pose)==87
    def track(fs,b):
        values=[rig.fk(f,b)[0] for f in fs]
        return [0]+[rig.length(rig.sub(b,a)) for a,b in zip(values,values[1:])]
    # Arc length of the head, not of its individual quaternion channels.
    # Integrate a piecewise linearly accelerated curve onto the original
    # skeleton keys, preserving all FK offsets and the actual grip.
    weights=track(pose,'neck_01')
    wrist=track(pose,'hand_l')
    clock=list(range(len(pose)))
    def stretch(first,last,ramp):
        arclength=[0.]
        for k in range(first+1,last+1):
            arclength.append(arclength[-1]+weights[k]+.035*wrist[k])
        for k in range(first+1,last):
            t=(k-first)/(last-first)
            s=min(t,1.-t)
            p=(s*s/(2.*ramp) if s<ramp else s-ramp*.5)/(1.-ramp)
            x=arclength[-1]*(p if t<=.5 else 1.-p)
            j=bisect_left(arclength,x)
            clock[k]=first+j-1+(x-arclength[j-1])/(arclength[j]-arclength[j-1])
    stretch(72,85,.165)
    result=[]
    for i,t in enumerate(clock):
        if i==t:
            result.append(pose[i])
            continue
        j=int(t)
        f,g=pose[j],pose[j+1]
        result.append({k:rig.lerp(f[k][:3],g[k][:3],t-j)+rig.qmix(f[k][3:7],g[k][3:7],t-j) for k in f})
    report={'sourceFrameAt30Hz':clock,'returnPeakCmPerFrame':{}}
    for b in ('spine_05','neck_01','head','hand_l','foot_l','foot_r'):
        v0,v1=track(pose,b),track(result,b)
        report['returnPeakCmPerFrame'][b]=[round(max(v[73:]),4) for v in (v0,v1)]
        print(b,report['returnPeakCmPerFrame'][b], [round(s,2)for s in v1[72:]])
    assert result[:73]==pose[:73] and result[85:]==pose[85:]
    assert report['returnPeakCmPerFrame']['neck_01'][1]<3.50
    assert report['returnPeakCmPerFrame']['head'][1]<4.55
    assert report['returnPeakCmPerFrame']['hand_l'][1]<10.
    assert all(t2>t1 for t1,t2 in zip(clock,clock[1:]))

    return result,rig

def depth17j(i):
    # Compress only the front-to-back axis of the face's covered chest patch.
    # Return to unity before the transition back to ABP_Face.
    def soft(x):
        t=min(1.,max(0.,x))
        return t*t*(3.-2.*t)
    return 1.-.35*soft((i-57)/10.)*soft((86-i)/6.)

def adjustment17j(b,i):
    s=depth17j(i)
    if b=='spine_05':return 1./s
    if b in ('spine_04','clavicle_l','clavicle_r'):return s
    return 1.

def apply_pair17j(work):
    """Edit only these two AnimSequences. Keep RigLogic expression curves intact."""
    import unreal as ue
    project=Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()))
    assert project.parent.name.lower()=='lab17' and project.name=='Rayon1992'
    folder=Path(work)/'cast17i'
    backup=Path(work)/'backup17iStart'
    old=sys.dont_write_bytecode
    try:
        sys.dont_write_bytecode=True
        frames,rig17=author(folder)
    finally:
        sys.dont_write_bytecode=old
    face_keys='root pelvis spine_01 spine_02 spine_03 spine_04 spine_05 neck_01 neck_02 head clavicle_l clavicle_r upperarm_l upperarm_r'.split()
    shared={}
    for b in frames[0]:
        p=rig17.skeleton[b][:3]
        pos=[]; rot=[]
        for f in frames:
            xyz=rig17.add(p,rig17.sub(f[b][:3],rig17.mesh[b][:3])) if b=='pelvis' else p
            pos.append(ue.Vector(*xyz))
            rot.append(ue.Quat(*rig17.unit(f[b][3:7])))
        shared[b]=(pos,rot)
    store=ue.EditorAssetLibrary
    clips=[]
    for base,bones in [('BrushC',list(frames[0])),('FaceBrushC',face_keys)]:
        name='A17_'+base
        # The approved backup is an immutable reference. Do not overwrite
        # another pass or mix a 17J face with a different body animation.
        current=project/'Content/Motion17'/(name+'.uasset')
        before=backup/current.name
        assert before.is_file() and current.read_bytes()==before.read_bytes(),str(before)
        path='/Game/Motion17/'+name
        clip=store.load_asset(path)
        assert clip and abs(clip.get_play_length()-86/30.)<.001
        assert clip.get_path_name()==path+'.'+name
        clips.append((clip,bones,base=='FaceBrushC'))
    # Both animations retain the original rate, duration and curve metadata.
    for clip,bones,isface in clips:
        ctrl=clip.get_editor_property('controller')
        ctrl.open_bracket('17J paired action and face collar fit',False)
        try:
            for b in bones:
                pos,rot=shared[b]
                scales=[ue.Vector(1.,adjustment17j(b,i) if isface else 1.,1.) for i in range(len(frames))]
                assert ctrl.set_bone_track_keys(b,pos,rot,scales,False),(clip.get_name(),b)
        finally:ctrl.close_bracket(False)
        assert abs(clip.get_play_length()-86/30.)<.001
    # Verify both decoded tracks in memory before saving either asset.
    opts=ue.AnimPoseEvaluationOptions()
    opts.should_retarget=False
    def sy(transform):
        for attr in ('scale3d','scale3_d','scale_3d','scale_3_d'):
            vec=getattr(transform,attr,None)
            if vec is not None:return vec.y
        return transform.get_editor_property('Scale3D').y
    for i in [0,45,65,72,74,78,79,80,83,85,86]:
        a,b=[clip.get_anim_pose_at_frame(i,opts) for clip,_,_ in clips]
        for k in ('pelvis','spine_04','spine_05','neck_01','neck_02','head'):
            qa,qb=[x.get_bone_pose(k).rotation for x in (a,b)]
            d=abs(sum(getattr(qa,k0)*getattr(qb,k0) for k0 in 'xyzw'))
            assert d>.99996,(i,k,d)
        s4=sy(b.get_bone_pose('spine_04'))
        s5=sy(b.get_bone_pose('spine_05'))
        assert abs(s4-depth17j(i))<.003 and abs(s4*s5-1.)<.004,(i,s4,s5)
        assert abs(sy(a.get_bone_pose('spine_04'))-1.)<.001
        print('PAIR17J',i,round(s4,4),round(s5,4))
    for clip,_,_ in clips:
        assert store.save_loaded_asset(clip,False)
        print('PAIR17J SAVED',clip.get_path_name())
if 'u' in globals() and 'scratch' in globals():apply_pair17j(scratch)
elif __name__=='__main__':
    sys.dont_write_bytecode=True
    author(Path(__file__).resolve().parent)
