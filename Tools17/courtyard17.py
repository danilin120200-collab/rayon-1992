from pathlib import Path
w=Path(__file__).parent
import bpy,sys,struct
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
width,height=1280,720
sc.render.resolution_x=width
sc.render.resolution_y=height
sc.render.resolution_percentage=100
ed=sc.sequence_editor_create()
seq=ed.strips
tag=sys.argv[-1]
nextframe=1
for source,start in [('Proof17',4),('Motion',0),('Stair16',0)]:
    folder=w/('run17_'+tag+source)/'Saved/Screenshots/Windows'
    frames=sorted(folder.glob('*.png'))[start:]
    assert len(frames)>=90 and all(int(q.stem[-5:])==i+start for i,q in enumerate(frames)),folder
    with frames[0].open('rb') as f:
        sw,sh=struct.unpack('>II',f.read(24)[16:])
    clip=seq.new_image(source,str(frames[0]),channel=1,frame_start=nextframe)
    for p in frames[1:]:clip.elements.append(p.name)
    clip.frame_final_duration=len(frames)
    clip.transform.scale_x=clip.transform.scale_y=min(width/sw,height/sh)
    print('SHOT',source,len(frames),nextframe,sw,sh)
    nextframe+=len(frames)
sc.frame_start=1
sc.frame_end=nextframe-1
sc.view_settings.view_transform='Standard'
sc.view_settings.look='None'
sc.sequencer_colorspace_settings.name='sRGB'
sc.render.use_sequencer=True
sc.render.fps=30
sc.render.fps_base=1.
sc.render.image_settings.file_format='FFMPEG'
sc.render.ffmpeg.format='MPEG4'
sc.render.ffmpeg.codec='H264'
sc.render.ffmpeg.constant_rate_factor='PERC_LOSSLESS'
sc.render.ffmpeg.ffmpeg_preset='GOOD'
sc.render.ffmpeg.audio_codec='NONE'
sc.render.threads_mode='FIXED'
sc.render.threads=4
out=w/'films17'/'Rayon1992_017_Courtyard.mp4'
out.parent.mkdir(exist_ok=True)
sc.render.filepath=str(out)
bpy.ops.render.render(animation=True)
movie=bpy.data.movieclips.load(str(out))
assert movie.frame_duration==nextframe-1 and tuple(movie.size)==(width,height)
assert abs(movie.fps-30)<.01
print('VERIFIED',movie.name,movie.frame_duration,list(movie.size),movie.fps,out.stat().st_size)
