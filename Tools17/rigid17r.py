"""Audit map actors before a 17R cook. Run in the editor with Block loaded.
A new solid needs pawn collision, or a PawnProxy=<actor label> tag per hull.
Tag drapes, bushes and other intentionally yielding meshes SoftProp.
"""
from pathlib import Path
import hashlib,json
base=Path(__file__).resolve().parent/'district17r'/'collision17r.json'

def audit(u,actors,record=False):
    live={a.get_actor_label():a for a in actors if isinstance(a,u.StaticMeshActor)
          and not a.get_editor_property('is_editor_only_actor') and a.static_mesh_component.static_mesh}
    def solid(a):
        c=a.static_mesh_component
        return (a.get_actor_enable_collision() and c.get_collision_response_to_channel(u.CollisionChannel.ECC_PAWN).value==2
                and c.get_collision_enabled() in (u.CollisionEnabled.QUERY_AND_PHYSICS,u.CollisionEnabled.QUERY_ONLY)
                and max(a.get_actor_bounds(True)[1].x,a.get_actor_bounds(True)[1].y)>0.)
    def stamp(a):
        pos,half=a.get_actor_bounds(False)
        xyz=[round(v,1) for p in (pos,half) for v in (p.x,p.y,p.z)]
        return hashlib.sha256((a.static_mesh_component.static_mesh.get_path_name()+str(xyz)).encode()).hexdigest()[:16]
    blockers={n:stamp(a) for n,a in live.items() if solid(a)}
    visuals={n:stamp(a) for n,a in live.items() if n not in blockers and a.static_mesh_component.visible
             and not a.get_editor_property('hidden')}
    if record and not base.exists():
        base.write_text(json.dumps({'blockers':blockers,'visuals':visuals},indent=1,sort_keys=True)+'\n','utf8')
    data=json.loads(base.read_text('utf8'))
    problems=[]
    for name in set(data['blockers'])-set(blockers):
        problems.append('Missing blocker: '+name)
    for n,key in visuals.items():
        a=live[n]
        if data['visuals'].get(n)==key:continue
        tags=list(map(str,a.get_editor_property('tags')))
        if 'SoftProp' in tags:continue
        proxies=[t.partition('=')[2] for t in tags if t.startswith('PawnProxy=')]
        if not proxies or not all(p in blockers for p in proxies):
            problems.append('Uncovered mesh: '+n)
            continue
        pos,size=a.get_actor_bounds(False)
        for label in proxies:
            at,ext=live[label].get_actor_bounds(True)
            if any(abs(getattr(pos,k)-getattr(at,k))>getattr(size,k)+getattr(ext,k)+2 for k in 'xyz'):
                problems.append('Detached proxy: '+n+' '+label)
    if problems:raise RuntimeError('Pawn collision check failed: '+', '.join(problems))
    return {'pawn_blockers':len(blockers),'separate_visuals':len(visuals)}

if __name__=='__main__':
    import unreal as u
    world=u.EditorLoadingAndSavingUtils.load_map('/Game/Street/Block')
    assert world and world.get_path_name()=='/Game/Street/Block.Block'
    print('RIGID17R verified',audit(u,u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()))
