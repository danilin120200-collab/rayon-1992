import bpy,json,sys
from pathlib import Path
w=Path(__file__).parent
files=sorted((w/'films17').glob('*.mp4'))
report={}
for video in files:
    clip=bpy.data.movieclips.load(str(video))
    width,height=clip.size
    n=clip.frame_duration
    fps=round(clip.fps,4)
    assert width>=800 and height>=540 and n>=6 and fps>0,(video,n,width,height,fps)
    report[video.stem]={'bytes':video.stat().st_size,'count':int(n),'fps':fps,'width':width,'height':height}
    print('DECODED17',video.stem,n,fps,width,height)
    bpy.data.movieclips.remove(clip)
(w/'filmcheck17.json').write_text(json.dumps(report),'utf8')
