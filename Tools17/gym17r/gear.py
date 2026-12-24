"""Bake prop meshes with Blender's bundled Python and the 17Q mesh writer."""
from pathlib import Path
import runpy,json
from math import sin,cos,pi
here=Path(__file__).resolve().parent
g=runpy.run_path(str(here.parent/'people17q'/'gear.py'))
start,save,egg,pipe,block,ink,metal,ivory,coffee=(g[k] for k in ('start','save','egg','pipe','block','ink','metal','ivory','coffee'))
save.__globals__['here']=here

def plane(path,r,col):
 pipe(path,r,col,m=8,axis=(0,1,0))
def leather():
 start()
 # The origin sits inside the closed fist. Padding hangs from the laced
 # cuffs. There is no rigid stack of folded clothes following the wrist.
 for s in (-1,1):
  x=5.96*s
  z=-16.1+s*.87
  plane([(0,0,.1),(1.34*s,.12,-.56),(x,.45,z+8.8)],.26,ivory)
  plane([(x,.4,z+7.3),(x,.4,z+9.63)],.56,coffee)
  egg((x,.4,z+5.73),(5.14,4.25,4.07),(.18,.008,.003),26,14,.64,-s*.06)
  egg((x,.45,z+5.96),(5.28,4.38,1.31),ivory,26,10,.70,-s*.06)
  egg((x,0,z-2),(5.73,5.86,7.17),(.33,.015,.008),32,18,.77,s*.12)
  egg((x+3.46*s,-3.53,z-.68),(2.78,2.68,4.4),(.205,.012,.007),22,14,.93,s*.18)
  for level,rad,col in ((-4.25,5.58,coffee),(4.36,5.13,coffee),(7.5,4.97,coffee)):
   pipe([(x+rad*cos(i*pi/16),(.38 if level>0 else 0)+rad*(.842 if level>0 else 1)*sin(i*pi/16),z+level) for i in range(32)],.126,col,m=6,closed=True)
  # Leather piping, stitched oval and a small cream star on each knuckle.
  egg((x,-5.75,z-1.6),(2.04,.26,1.57),ivory,24,10)
  egg((x,-5.84,z-1.6),(1.84,.26,1.35),coffee,24,10)
  pipe([(x+(1 if i%2==0 else .44)*sin(i*pi/5),-6.1,z-1.60+(1 if i%2==0 else .44)*cos(i*pi/5)) for i in range(10)],.09,ivory,m=6,axis=(0,1,0),closed=True)
  for k in range(3):
   y=-3.93
   plane([(x-1.12,y,z+5+k*.84),(x+1.12,y,z+5.69+k*.84)],.107,coffee)
   plane([(x-1.12,y,z+5.69+k*.84),(x+1.12,y,z+5+k*.84)],.107,coffee)
 egg((0,.0,0),(.9,.65,.68),ivory)
 save('Bundle17R')

def hook():
 start()
 # Underside of the existing shelf at world Z 153.4, reachable from the
 # opening. Thin brass hook below a screwed flange holds the laces.
 block((0,10,17.90),(2.05,3.8,.34),coffee)
 for j in (7.2,12.8):egg((0,j,17.53),(.47,.47,.23),metal,10,6)
 pipe([(0,10,17.6),(0,10,1.4),(0,9,.04),(0,7,-.65),(0,.2,-.65),(0,-1.0,-.35),(0,-1.45,.88)],.5,metal,axis=(1,0,0),m=12)
 egg((0,-1.45,.91),(.62,.62,.62),metal)
 save('Hook17R')

def badge():
 start()
 x,y,z=19.9,-.76,145.76
 block((x,y,z),(14.6,.41,4.19),coffee)
 block((x,y-.45,z),(14.00,.10,3.77),ivory)
 block((x,y-.61,z),(13.48,.10,3.28),(.14,.02,.009))
 for xx in [7.09,32.71]:
  egg((xx,y-.76,z),(.32,.18,.32),metal,12,8)
  plane([(xx-.18,y-.91,z+.09),(xx+.18,y-.91,z-.09)],.04,coffee)
 # ИВАН, viewed along +Y. Existing number 28 stays above the ventilation.
 letters=[[[(-1,1),(-1,-1),(1,1),(1,-1)]],
          [[(-1,-1),(-1,1),(.34,1),(.79,.84),(.93,.53),(.79,.19),(.30,0),(-1,0)],[(.30,0),(.82,-.18),(1,-.53),(.85,-.82),(.38,-1),(-1,-1)]],
          [[(-1,-1),(0,1),(1,-1)],[(-.64,-.34),(.64,-.34)]],
          [[(-1,-1),(-1,1)],[(1,-1),(1,1)],[(-1,.03),(1,.03)]]]
 for i,glyph in enumerate(letters):
  for stroke in glyph:
   path=[(x-(i-1.5)*5.05-u*1.65,y-.795,z+2.18*v) for u,v in stroke]
   for a,b in zip(path,path[1:]):plane([a,b],.31,ivory)
   for p in path:egg(p,(.31,.31,.31),ivory,8,6)
 save('Plate17R')

if __name__=='__main__':
 leather();hook();badge()
 (here/'gear.json').write_text(json.dumps(g['report'],indent=2),'utf8')
