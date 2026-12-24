"""Render the production draw list offline. This is not a UE capture.

Requires Node with @napi-rs/canvas, a C++17 compiler, Roboto and FFmpeg.
Example: python preview.py --output /tmp/review
"""
import argparse
from pathlib import Path
import subprocess
import tempfile



HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
RENDER = r'''const {createCanvas,loadImage}=require('@napi-rs/canvas');
const fs=require('fs');
const path=require('path');
const {spawn}=require('child_process');
const {once}=require('events');
(async function(){
    const [assetPath,out,kind]=process.argv.slice(1);
    const movie=kind==='movie';
    const scale=movie ? .8 : 1;
    const canvas=createCanvas(1600*scale,900*scale);
    const c=canvas.getContext('2d',{alpha:false});
    c.scale(scale,scale);
    c.textBaseline='top';
    c.lineJoin='round';
    c.lineCap='round';
    c.imageSmoothingQuality='high';
    const art=await Promise.all(['Yard','Garages','Ring'].map(key=>loadImage(path.join(assetPath,key+'.png'))));
    function grid(x,y,w,h){
        // This is a grid registered to the NavPlan15 UVs, without replacing
        // real streets or inventing buildings when the local texture is absent.
        c.save();
        const unit=w/51200;
        const step=unit*(unit>.047?1000:2000);
        const x0=x+19200*unit, y0=y+6400*unit;
        c.strokeStyle='rgba(190,212,190,.11)';c.lineWidth=1;
        c.beginPath();
        for(let i=x0%step;i<1600;i+=step){c.moveTo(i,0);c.lineTo(i,900)}
        for(let j=y0%step;j<900;j+=step){c.moveTo(0,j);c.lineTo(1600,j)}
        c.stroke();
        c.fillStyle='rgba(190,212,190,.25)';
        for(let i=x0%step;i<1600;i+=step)for(let j=y0%step;j<900;j+=step){
            c.fillRect(i-1,j-1,2,2);
        }
        c.restore();
    }
    function foot(x,text,align='left',hue='#95aaa6'){
        c.globalAlpha=1;c.font='500 16px Roboto, Arial, sans-serif';c.fillStyle=hue;
        c.textAlign=align;
        c.fillText(text,x,864);c.textAlign='left';
    }
    const frame=([name,px,py,note,click,ops])=>{
        c.fillStyle='#071214';c.globalAlpha=1;c.fillRect(0,0,1600,900);
        let map=false;
        for(const [kind,x,y,w,h,color,alpha,size,text,weight] of ops){
            c.fillStyle=c.strokeStyle='#'+color.toString(16).padStart(6,'0');
            c.globalAlpha=alpha;
            if(kind===0)c.fillRect(x,y,w,h);
            else if(kind===1){
                c.font=(weight?'700 ':'400 ')+size+'px Roboto, Arial, sans-serif';
                c.fillText(text,x,y);
            }
            else if(kind===2){c.lineWidth=size;c.beginPath();c.moveTo(x,y);c.lineTo(w,h);c.stroke();}
            else if(kind===3){
                if(weight===3){map=true;grid(x,y,w,h);}
                else c.drawImage(art[weight],x,y,w,h);
            }
            else if(kind===4){c.save();c.beginPath();c.rect(x,y,w,h);c.clip();}
            else if(kind===5)c.restore();
            else throw Error('Unsupported draw op '+kind);
        }
        if(movie && px>=0){
            c.save();c.translate(px,py);
            if(click>0){
                c.beginPath();c.arc(0,0,9+25*click,0,2*Math.PI);
                c.strokeStyle='#ffbf67';c.lineWidth=3;c.globalAlpha=1-click;c.stroke();
            }
            c.globalAlpha=1;c.beginPath();c.moveTo(0,0);c.lineTo(3,24);c.lineTo(9,18);
            c.lineTo(15,28);c.lineTo(20,25);c.lineTo(14,15);c.lineTo(23,14);
            c.closePath();c.strokeStyle='#081415';c.lineWidth=3;c.stroke();c.fillStyle='#fff4df';c.fill();
            c.restore();
        }
        if(!map)foot(800,'Предпросмотр интерфейса • без запуска UE','center');
        else {
            foot(81,'Предпросмотр интерфейса • без запуска UE');
            foot(1523,'Схема дорог • без подложки UE','right');
            if(note)foot(800,note,'center','#ffbf67');
        }
        return movie ? canvas.data() : canvas.toBuffer('image/png');
    };
    const cmd=['-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgba',
        '-s','1280x720','-framerate','30','-i','-','-an','-vcodec','libx264','-crf','16',
        '-threads','3','-preset','veryfast','-pix_fmt','yuv420p','-movflags','+faststart',
        path.join(out,'Rayon1992_map_preview.mp4')];
    const scenes=fs.readFileSync(0,'utf-8').trim().split(/\n/).map(x=>JSON.parse(x));
    if(movie){
        const encoder=spawn('ffmpeg',cmd,{stdio:['pipe','ignore','inherit']});
        const done=once(encoder,'exit');
        for(const scene of scenes)
            if(!encoder.stdin.write(Buffer.from(frame(scene))))await once(encoder.stdin,'drain');
        encoder.stdin.end();
        if((await done)[0]!==0)throw Error('FFmpeg failed');
    }else{
        for(const scene of scenes)
            fs.writeFileSync(path.join(out,scene[0]+'.png'),frame(scene));
    }
    console.log(kind,scenes.length);
})().catch(err=>{console.error(err);process.exit(1);});'''


def produce(exe, folder, movie):
    kind='movie' if movie else 'stills'
    scenes=subprocess.check_output([str(exe),kind])
    subprocess.run(['node','-e',RENDER,str(PROJECT/'art'),str(folder.resolve()),kind],
                   input=scenes,check=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--only',choices=('stills','movie'))
    opt=parser.parse_args()
    opt.output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        exe=Path(work)/'draw.exe'
        subprocess.run(['c++','-std=c++17','-Wall','-Wextra','-Werror','-pedantic',
                        '-I',str(PROJECT),'-I',str(PROJECT/'runtime'),str(HERE/'render.cpp'),
                        '-o',str(exe)],check=True)
        if opt.only!='movie':
            produce(exe,opt.output,False)
        if opt.only!='stills':
            produce(exe,opt.output,True)


if __name__=='__main__':
    main()
