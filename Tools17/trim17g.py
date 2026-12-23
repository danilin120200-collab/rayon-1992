"""Clear the sightlines at the loggia and small playground. No map save."""
def trim17g():
    import math
    actors_by_label={a.get_actor_label():a for a in actors.get_all_level_actors()}
    # Absolute XY and yaw keep repeated runs idempotent. Preserve root position
    # and vertical scale to keep all low limbs above the path. On the split tree
    # trunk and crown use exactly the same transform. Hidden collisions stay put.
    specs=[
        ('Tree137_BirchNear_20_Bark','SM_Canopy17FBetulaTimber_',787.,368.,136.,.84),
        ('Tree137_BirchNear_20_Crown','SM_Canopy17FBetulaLeaves_',787.,368.,136.,.84),
        ('Rowan15_1','SM_Canopy17FRime_',-463.5,6133.1,160.,.61),
    ]
    targets=[]
    for label,mesh,x,y,yaw,xy in specs:
        a=actors_by_label[label]
        c=a.get_component_by_class(u.StaticMeshComponent)
        assert c and c.static_mesh.get_name().startswith(mesh),label
        assert str(c.get_collision_profile_name())=='NoCollision',label
        p=a.get_actor_location()
        assert abs(p.x-x)<.4 and abs(p.y-y)<.4,(label,p)
        rot=a.get_actor_rotation()
        original=a.get_actor_scale3d()
        targets.append((label,a,c,p,rot,original,yaw,xy))
    for label,a,c,p,rot,original,yaw,xy in targets:
        a.modify()
        c.modify()
        a.set_actor_rotation(u.Rotator(yaw=yaw,pitch=rot.pitch,roll=rot.roll),True)
        a.set_actor_scale3d(u.Vector(xy,xy,original.z))
        c.set_editor_property('bounds_scale',max(1.038,c.get_editor_property('bounds_scale')))
        r=a.get_actor_rotation()
        s=a.get_actor_scale3d()
        assert abs(math.remainder(r.yaw-yaw,360.))<.003 and abs(s.x-xy)+abs(s.y-xy)<.001,label
        assert abs(s.z-original.z)<.001 and (a.get_actor_location()-p).length()<.01,label
        assert str(c.get_collision_profile_name())=='NoCollision',label
        print('Trim17G',label,'from',rot.yaw,original,'to',r.yaw,s)
    print('Trim17G OK',len(targets))
trim17g()
