"""Fit test using the two Win64 LOD3 position buffers and Victor's reference rig."""
from pathlib import Path
import json, math, runpy, struct, sys

folder = Path(__file__).resolve().parent
work = folder.parent
sys.dont_write_bytecode = True
sys.path.insert(0,str(work/'act17c'))
from actions import fk, mesh, turn, add


def points(path):
    """Find the long xyz float32 buffer of the baked head, rejecting ambiguous data."""
    data = path.read_bytes()
    candidates = []
    for offset in range(12):
        run = []
        buf = data[offset:offset+12*((len(data)-offset)//12)]
        for x,y,z in struct.iter_unpack('<3f',buf):
            if -50<x<50 and -50<y<50 and 118<z<220:
                run.append((x,y,z))
            else:
                if len(run)>1500:
                    candidates.append(run)
                run = []
    assert len(candidates)==1,(path,[len(group) for group in candidates])
    return candidates[0]


def main():
    project = work.parent/'lab17/Rayon1992'
    base = project/'Saved/Cooked/Windows/Rayon1992/Content/MetaHumans/VictorEpic132'
    face = points(base/'Face/SKM_VictorEpic132_FaceMesh.uexp')
    cards = points(base/'Grooms/Hair_S_BrushCut_CardsMesh_Group0_LOD3.uexp')
    root = runpy.run_path(str(folder/'roots.py'))
    follow = runpy.run_path(str(folder/'follow.py'))
    source = (project/'SourceArt/YardDriver17.dsl').read_text('utf-8-sig')
    graph = root['patch'](follow['patch'](source))
    assert graph == root['patch'](follow['patch'](graph))
    pos,q = fk(mesh,'head')
    vertices, triangles = root['geometry']()
    assert len(vertices)==156 and len(triangles)==264
    for t in triangles:
        assert len(set(t))==3 and min(t)>=0 and max(t)<len(vertices)
    test = []
    for i,(v,n,uv) in enumerate(vertices[6::13]):
        x,y,z = add(pos,turn(q,v))
        scalp = min(face,key=lambda t:math.dist(t,(x,y,z)))
        envelope = max(t[2] for t in cards if abs(t[0]-x)<.6 and abs(t[1]-y)<.75)
        above = z-scalp[2]
        assert -.37 < above < -.32 if i in (0,11) else .21 < above < .29
        assert envelope-z>.7
        test.append([round(x,3),round(y,3),round(z,3),round(above,3),round(envelope-z,3)])
    result=dict(headVertices=len(face),cardVertices=len(cards),vertices=len(vertices),
                triangles=len(triangles),fields=['x','y','z','zMinusScalp','localMaxCardMinusZ'],
                centerSamplesCm=test)
    (folder/'rootfit.json').write_text(json.dumps(result,indent=2)+'\n','utf8')
    print('Reference crown positions passed',len(test),'samples')


if __name__=='__main__':
    main()
