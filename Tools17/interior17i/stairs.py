"""Fit protective steel shells to existing half-landing lights from Stairwell134."""
from pathlib import Path
import numpy as np
from math import sin,cos,pi
import json,hashlib,types,sys
out=Path(__file__).resolve().parent
src=Path(sys.argv[1]) if len(sys.argv)>1 else out.parent/'dom134'
art=Path(sys.argv[2]) if len(sys.argv)>2 else out.parents[1]/'lab17/Rayon1992/SourceArt'
helpers=types.ModuleType('mesh')
helpers.__file__=str(out/'src/mesh.py')
exec(compile((art/'mesh.py').read_text('utf8'),helpers.__file__,'exec'),vars(helpers))
helpers.out=out
# Verify all three illuminated front faces before generating their surround.
heights=[4.062,6.842,9.622]
spec=json.loads((src/'dom134.json').read_text('utf8'))['Stairwell134']
with (src/'Stairwell134.bin').open('rb') as f:
    for name,n,t in spec:
        v=np.fromfile(f,'<f4',count=11*n).reshape(-1,11)
        f.seek(t*4,1)
        if name!='Lamp':continue
        for z in heights:
            points=v[(abs(v[:,1]-23.5605)<.0001)&(abs(v[:,2]-z)<.072)]
            assert len(points)>=4 and abs(points[:,0].max()-.1465)<.0001
assert any(k=='Lamp' for k,n,t in spec)
m=helpers.Mesh('LandingGuard17I')
k='Iron'
helpers.world['materials'][k]={}
base='51473a'
rail='746450'
def box(x,y,z,w,d,h,c=base):
    m.box(k,x,y,z,w,d,h,c)
def wire(a,b,r=.0035,c=rail,N=8):
    m.rod(k,a,b,r,c,N)
# Source coordinates in metres relative to outer face. The wall is at +74.5 mm.
box(0,.066,0,.353,.020,.197,'463e35')
for sign in (-1,1):
    box(.155*sign,.025,0,.019,.067,.180)
    box(0,.023,.077*sign,.295,.063,.016)
    box(.156*sign,-.009,0,.011,.005,.172,rail)
    for z in (-.058,.058):
        wire((.156*sign,-.011,z),(.156*sign,-.015,z),.005,'bcaa85',10)
        box(.156*sign,-.0152,z,.007,.0008,.0012,'3c362d')
for z in (-.075,.075):
    wire((-.148,-.011,z),(.148,-.011,z),.0045)
for x in (-.105,-.035,.035,.105):
    wire((x,-.011,-.078),(x,-.011,.078),.0025)
# Conduit with two metal saddle clamps runs into the ceiling return.
wire((0,.041,.087),(0,.041,.702),.009,'a08e71',10)
wire((0,.041,.084),(0,.041,.115),.016,'675343',10)
for z in (.176,.542):
    box(0,.063,z,.065,.028,.017,'766955')
    box(0,.040,z,.026,.023,.017,'817363')
    for s in (-1,1):
        wire((s*.024,.051,z),(s*.024,.046,z),.004,'ae9b71')
m.save()
layers=helpers.world['meshes'][m.name]
result=dict(key=m.name,layers=layers,heights=heights,hash=hashlib.sha256((out/(m.name+'.bin')).read_bytes()).hexdigest())
(out/'stairs.json').write_text(json.dumps(result,indent=2)+'\n','utf8')
