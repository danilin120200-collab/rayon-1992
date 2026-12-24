"""Create a separate QA save representing a completed apple transfer, using a fixture previously made by the game. Never edits a player's save."""
from pathlib import Path
import struct,sys,re
w=Path(__file__).resolve().parent
key=sys.argv[1]
assert re.fullmatch(r'p[0-9]+Given',key)
path=w/("run17_"+key)/"Saved/SaveGames/RayonSlot1.sav"
b=(w/"Saves1415/Saved/SaveGames/RayonSlot1.sav").read_bytes()
assert b.startswith(b'GVAS') and b'StoryGiven' not in b
i=b.index(b'StoryFoot14')-4
j=b.index(b'StoryLabel14')-4
field=b[i:j]
assert field.endswith(b'\x10') and b'BoolProperty' in field
after=struct.pack('<i',11)+b'StoryGiven'+field[15:]
b=b[:j]+after+b[j:]
for name,v in [(b'StoryPlayer14',(292.,694.,96.)),(b'StoryPose14',(0.,-41.7,0.)),(b'StoryLook14',(0.,-41.7,0.))]:
 if name in b:
  p=b.index(b'\x18\x00\x00\x00\x08',b.index(name))+5
  b=b[:p]+struct.pack('<ddd',*v)+b[p+24:]
path.parent.mkdir(exist_ok=True,parents=True)
with path.open('xb') as f:f.write(b)
print('Independent StoryGiven test slot created.')
