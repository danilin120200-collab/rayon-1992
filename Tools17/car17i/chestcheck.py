"""Only an offline diagnostic. Approximate exposure of the skinned upper chest,
with a correctly synchronized face and with a one-frame lag at 30 Hz."""
from pathlib import Path
w=Path(__file__).parent
exec((w.parent/'cast17i'/'outer.py').read_text('utf8').split('skin=Skin(')[0])
head=Skin(source(w.parent/'fit17C'/'Face17.fbx'))
E=Skin(source(w.parent/'fit17e'/'Training17E.fbx'))
I=Skin(source(w.parent/'cast17i'/'Training17I.fbx'))
frames=json.loads((w.parent/'act17e'/'keys_BrushC.json').read_text('utf8'))
choose=np.nonzero((head.v[:,1]<0)&(head.v[:,2]<153)&(np.abs(head.v[:,0])<15))[0]
print('upper chest selection',len(choose))
towards=V((.15,-1.,.04)).normalized()
for i in [68,73,75,77,79,81,83,85]:
 tran=transforms(frames[i])
 for name,cloth in [('E',E),('I',I)]:
  garment=BVHTree.FromPolygons(cloth.pose(tran).tolist(),cloth.faces)
  exposed=[]
  for j in (i-2,i-1,i,min(i+1,86)):
   p=head.pose(transforms(frames[j]))[choose]
   exposed.append(sum(garment.ray_cast(V(x),towards)[0] is None for x in p))
  print(name,i,exposed,flush=True)
