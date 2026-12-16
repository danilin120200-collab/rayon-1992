
"""SIE post-doorcheck for both staircase flights, the turns, vestibule and yard."""
import unreal
def trace(world,p,q,head,ignore):
    z=max(p[2],q[2])+head
    hit=unreal.SystemLibrary.capsule_trace_single(world,
        unreal.Vector(p[0],p[1],z),unreal.Vector(q[0],q[1],z),42,96,
        unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,unreal.DrawDebugTrace.NONE,True)
    assert not hit,"Stair route blocked from %s to %s (%s)"%(p,q,hit)
def check_stair_window_route(world,ignore):
    up=[(210,0,270)]+[(256+32*i,0,255-15*i) for i in range(9)]+[(610,0,135)]
    down=[(610,220,135)]+[(512-32*i,220,120-15*i) for i in range(9)]+[(148,220,0)]
    for path in (up,down):
        for a,b in zip(path,path[1:]):trace(world,a,b,122,ignore)
    for a,b in (((610,0,135),(610,220,135)),((148,220,0),(-127,220,0)),((-127,220,0),(-127,510,0))):
        trace(world,a,b,99,ignore)
    unreal.log("RAYON_STAIR_WINDOW_ROUTE_PASS 84x192cm capsule clear both flights, turn, vestibule and yard")
