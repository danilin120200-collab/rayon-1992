import unreal as u,json
from pathlib import Path
w=Path(__file__).resolve().parent
world=u.EditorLoadingAndSavingUtils.load_map('/Game/Street/Block')
def vec(v):return [round(getattr(v,k),2) for k in ('x','y','z')]
with (w/'scene17p.jsonl').open('w',encoding='utf8') as f:
 for a in u.GameplayStatics.get_all_actors_of_class(world,u.Actor):
    l=a.get_actor_label()
    for c in a.get_components_by_class(u.StaticMeshComponent):
        sm=c.get_editor_property('static_mesh')
        if not sm:continue
        pos,box,r=u.SystemLibrary.get_component_bounds(c)
        t=c.get_world_transform()
        q=t.rotation.rotator()
        row=[l,a.get_name(),sm.get_name(),vec(t.translation),vec(pos),vec(box),[round(q.pitch,2),round(q.yaw,2),round(q.roll,2)],str(c.get_collision_enabled()),[m.get_name() if m else '' for m in c.get_materials()][:6],c.get_instance_count() if isinstance(c,u.InstancedStaticMeshComponent) else -1]
        f.write(json.dumps(row,ensure_ascii=False)+'\n')
print('Scene exported')
