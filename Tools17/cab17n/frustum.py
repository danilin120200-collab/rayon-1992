"""Run in Blender background. Sample skinned torso in old/new first-person frusta.
This checks vertex locations only. A packaged-game run is still required."""
from pathlib import Path
w=Path(__file__).parent
exec((w.parent/'cast17i'/'outer.py').read_text('utf8').split('skin=Skin(')[0])
I=Skin(source(w.parent/'cast17i'/'Training17I.fbx'))
torso=(I.v[:,2]>111)&(np.abs(I.v[:,0])<17.)
summary={}
for clip,idx in [('DriverC',[0,15,30,45,60]),('RadioC',[3,5,8,10,12,15])]:
    frames=json.loads((w.parent/'act17c'/('keys_'+clip+'.json')).read_text('utf8'))
    for i in idx:
        x=I.pose(transforms(frames[i]))
        p=x[torso]
        seat=np.stack((4-p[:,1],34+p[:,0],p[:,2]),axis=1)
        radio=0. if clip=='DriverC' else math.sin(180*math.pi/180*i/17)**2
        for side in (-43,-32,-16,0,16,32,51):
            for down in (0,10,18,26,36):
                down=min(down,36-min(1,abs(side)*.021)*21)
                glide=radio if abs(side)<16 and down<10 else 0
                t=min(1.,down/32+.65*min(1.,abs(side)/45)**2+.23*glide)
                t=t*t*(3-2*t)
                phi=math.radians(-9.6-down-8.5*glide)
                yaw=math.radians(3.2+side+3.75*glide)
                cp,sp=math.cos(phi),math.sin(phi)
                cy,sy=math.cos(yaw),math.sin(yaw)
                basis=np.array([[cp*cy,-cp*sy,sp],[-sy,-cy,0],[-sp*cy,sp*sy,cp]])
                for mode,eye in [('old',(8.4,35.2,124.2)),('new',(9.8+8.8*t+3.5*(side/51)**2,38.3-7.5*side/51,123.55-2.45*t))]:
                    a,b,c=((seat-eye)@basis.T).T
                    hf=math.tan(math.radians(50.5))
                    for aspect in [16/9,4/3]:
                        mask=(abs(b)<a*hf)&(abs(c)<a*hf/aspect)
                        for near in (1,5,10):
                            key=f'{mode} {aspect:.2f} {near}'
                            entry=summary.setdefault(key,[0,0,''])
                            count=int(np.sum(mask & (a>=near)))
                            entry[0]+=count
                            if count>entry[1]:entry[1:]=[count,f'{clip} {i} {side} {down:.1f}']
print(json.dumps(summary,indent=2))
(w/'frustum.json').write_text(json.dumps(summary,indent=2),'utf8')
