"""Blender VSE assembles consecutive engine screenshots, one original frame per output frame."""
import bpy,sys,os
from pathlib import Path
w=Path(__file__).parent
args=sys.argv[sys.argv.index('--')+1:]
folder,title,fps,width,height,start,end=args[:7]
width=int(width);height=int(height);fps=int(fps)
files=sorted((w/('run17_'+folder)/'Saved/Screenshots/Windows').glob('*.png'))[int(start):int(end) or None]
assert len(files)>2,folder
assert all(int(q.stem[-5:])==int(files[0].stem[-5:])+i for i,q in enumerate(files))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
ed=sc.sequence_editor_create()
seq=getattr(ed,'strips',None) or getattr(ed,'sequences',None)
if seq is None:seq=ed.strips
s=seq.new_image('UE frames',str(files[0]),channel=1,frame_start=1)
for p in files[1:]:s.elements.append(p.name)
s.frame_final_duration=len(files)
sc.frame_start=1;sc.frame_end=len(files)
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
out=w.parent/'outputs'/'17P2'/'QA'/(title+'.mp4')
out.parent.mkdir(exist_ok=True)
sc.render.filepath=str(out)
bpy.ops.render.render(animation=True)
assert out.exists() and out.stat().st_size>10000
movie=bpy.data.movieclips.load(str(out))
assert movie.frame_duration==len(files)
assert tuple(movie.size)==(width,height)
print('VIDEO17P2',title,len(files),fps,width,height,out.stat().st_size)
