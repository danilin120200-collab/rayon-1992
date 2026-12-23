"""Retain the detailed 17N dashboard. Extract original lever by connected shells,
recentre at the gaiter, and recess the split B-pillar insert beneath the belt line.
Source vertices are stored (left, -forward, up) in metres.
"""
from pathlib import Path
w=Path(__file__).resolve().parents[1]
def inputs():
 scope={'__file__':str(w/'cab17n'/'geometry.py'),'__name__':'cab17p'}
 for part in ('geometry.py','author.py'):
  code=(w/'cab17n'/part).read_text('utf-8-sig').replace('from geometry import *','')
  exec(compile(code,part,'exec'),scope)
 return scope
def generate():
 import hashlib,struct
 g=inputs()
 out={}
 for name,src,dst in [('cabin','Press134Cabin132','Shell17P'),('flank','Press134FlankL11','FlankL17P')]:
  data=[]
  for key,v,t in g['load'](src):
   if key=='Iron':
    pillar=set();moving=set()
    for inds in g['islands'](v,t):
     (x,y,z),(X,Y,Z)=g['box'](v,inds)
     if x>.718 and X<.801 and y>.014 and Y<.072 and .409<z and Z<.985:
      pillar.update(inds)
     if name=='cabin' and x>=-.028 and X<=.028 and y>=-.381 and Y<-.28 and z>.52 and Z<.8:
      print(len(inds),min(inds), (x,y,z),(X,Y,Z));moving.update(inds)
    assert pillar,src
    print(name,len(pillar),'pillar vertices',len(moving),'lever vertices')
    for j in pillar:
     x,y,z,*rest=v[j]
     # Hidden above the interior door panel rather than emerging outside the window.
     a=max(0,min(1,(z-.43)/.54))
     v[j]=(x-.049*a,y,z-.063*a,*rest)
    if name=='cabin':
     assert len(moving)==191,(len(moving),min(moving),max(moving))
     rod,tri=g['compact'](v,t,set(range(len(v)))-moving)
     rod=[(x,y+.3475,z-.605,*rest)for x,y,z,*rest in rod]
     out['Gear17P']=[(key,rod,tri)]
     v,t=g['compact'](v,t,moving)
     v,t=g['shell'](key,v,t)
   data.append((key,v,t))
  out[dst]=data
 meshes={}
 for name,data in out.items():
  digest=hashlib.sha256()
  for key,v,t in data:
   assert all(0<=j<len(v) for row in t for j in row)
   digest.update(b''.join(struct.pack('<11f',*row) for row in v))
   digest.update(b''.join(struct.pack('<3I',*row) for row in t))
  meshes[name]=(digest.hexdigest(),data)
 return meshes
if __name__=='__main__':
 for key,(h,layers) in generate().items():print(key,h,len(layers),sum(len(t)for _,v,t in layers))
