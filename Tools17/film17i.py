"""Blender VSE assembles consecutive engine screenshots, one original frame per output frame."""
import bpy,sys,os
from pathlib import Path
w=Path(__file__).parent
import json
runs=['i1ForgeF','i1ClubF']
title='Rayon1992_017i_Workers_Boxers'
width=1280;height=720;fps=30
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
ed=sc.sequence_editor_create()
seq=getattr(ed,'strips',None) or getattr(ed,'sequences',None)
if seq is None:seq=ed.strips
start=1
report={}
for key in runs:
    files=sorted((w/('run17_'+key)/'Saved/Screenshots/Windows').glob('*.png'))
    assert len(files)==226,key
    assert all(int(q.stem[-5:])==i for i,q in enumerate(files))
    trace=(w/('run17_'+key+'.log')).read_text('utf8',errors='ignore')
    assert '17F.Boris.Bound' in trace and '17F.Sergey.Bound' in trace and 'LogExit: Exiting' in trace,key
    assert 'LogScript: Warning' not in trace,key
    first=0
    files=files[first:]
    s=seq.new_image(key,str(files[0]),channel=1,frame_start=start)
    for p in files[1:]:s.elements.append(p.name)
    s.frame_final_duration=len(files)
    report[key]={'firstFrame':first,'frames':len(files),'offset':(start-1)/fps,'duration':len(files)/fps}
    start+=len(files)
sc.frame_start=1;sc.frame_end=start-1
sc.view_settings.view_transform='Standard'
sc.view_settings.look='None'
sc.sequencer_colorspace_settings.name='sRGB'
sc.render.resolution_x=width;sc.render.resolution_y=height;sc.render.resolution_percentage=100
sc.render.use_sequencer=True
sc.render.fps=fps;sc.render.fps_base=1.
sc.render.image_settings.file_format='FFMPEG'
sc.render.ffmpeg.format='MPEG4'
sc.render.ffmpeg.codec='H264'
sc.render.ffmpeg.constant_rate_factor='HIGH'
sc.render.ffmpeg.ffmpeg_preset='GOOD'
sc.render.ffmpeg.audio_codec='NONE'
sc.render.threads_mode='FIXED';sc.render.threads=4
out=w.parent/'outputs'/(title+'.mp4')
out.parent.mkdir(exist_ok=True)
sc.render.filepath=str(out)
bpy.ops.render.render(animation=True)
assert out.exists() and out.stat().st_size>10000
clip=bpy.data.movieclips.load(str(out))
assert tuple(clip.size)==(width,height)
assert abs(clip.fps-fps)<.01 and clip.frame_duration==sc.frame_end
(w/'Film17I.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
print('VIDEO17',title,sc.frame_end,fps,width,height,out.stat().st_size)
