from pathlib import Path
import bpy, hashlib, json
w=Path(__file__).parent
mp4=w.parent/'outputs/Rayon1992_017c_Workers_Boxers.mp4'
clip=bpy.data.movieclips.load(str(mp4))
a={'size':list(clip.size),'count':int(clip.frame_duration),'fps':float(clip.fps),'sha256':hashlib.sha256(mp4.read_bytes()).hexdigest()}
assert a['size']==[1280,720] and a['count']==452 and a['fps']==30.0,a
print('MP4 check',a)
bpy.data.movieclips.remove(clip)
(w/'decode17h.json').write_text(json.dumps(a,indent=2)+'\n','utf8')
