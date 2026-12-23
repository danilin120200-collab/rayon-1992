"""Blender garment revision E. All inputs are read-only source exports and D's pattern."""
from pathlib import Path
src=Path(__file__).parent.parent/'fit17C'/'weld.py'
code=src.read_text('utf8')
def edit(before,after):
    global code
    assert code.count(before)==1, before
    code=code.replace(before,after)
edit("w/(n+'.fbx')","w.parent/'fit17C'/(n+'.fbx')")
edit("Training17D.fbx","Training17E.fbx")
edit("paletteD.json","paletteE.json")
# Match the density of the two cloth islands. Keep the waistband, tape,
# trouser and piping UV unaltered. Move the sleeve UV cut under the arm.
edit('baseline()\n\nbase_count=', '''baseline()
for idx,material in enumerate(M):
    if material==jacket:
        UV[idx]=[(u*1.585,v*1.585) for u,v in UV[idx]]
base_count=''')
edit('a,b=i/N*.61,(i+1)/N*.61\n                    x,y=distance[j-1]*.016,t*.016',
'''a,b=((i+20)%N)/N*.492,(((i+20)%N)+1)/N*.492
                    x,y=distance[j-1]*.01384,t*.01384''')
# Soften sharp weight jumps from skin helper bones. Vertices across the
# garment share a low-pass envelope that retains the axial twist bones.
edit("raw=np.array(radii)",'''raw=np.array(radii)
        names=sorted({b for ring in controls for v in ring for b in v})
        mat=np.array([[[wt.get(b,0.) for b in names] for wt in ring] for ring in controls])
        smat=mat.copy()
        for _ in range(4):
            smat=(np.roll(smat,-1,1)+np.roll(smat,1,1)+2*smat)*.25
        for _ in range(5):
            smat[1:-1]=(smat[:-2]+2*smat[1:-1]+smat[2:])*.25
        for j,t in enumerate(distance):
            power=smooth((t-16.)/6.)*smooth((47.-t)/6.)
            if not power:continue
            for i in range(N):
                controls[j][i]=dict(zip(names,blend(mat[j,i],smat[j,i],power)))''')
edit("dr+=exp(-((t-30)/5.5)**2)*(.31*sin(1.63*t+2.55*cos(a)+.21*side)+.13*sin(t*.71-a))","dr+=exp(-((t-30)/5.5)**2)*(.105*sin(1.20*t+2.55*cos(a)+.21*side)+.086*sin(t*.65-a))")
edit("ring_r=np.maximum(raw-.31,r)",'''ring_r=np.maximum(raw-.31,r)
        for rep in range(3):
            ring_r[14:34]=(ring_r[13:33]+2*ring_r[14:34]+ring_r[15:35])*.25''')
# C1 quadratic path avoids the reversed curvature on either side of the
# elbow that the incoming pattern's cubic endpoint blend creates.
edit('if t<15:return A+D*t','if t<=L-10.:return A+D*t')
edit('if t>=L+8: return B+E*(t-L)','if t>=L+10.:return B+E*(t-L)')
edit('return (A+D*t).lerp(B+E*(t-L),smooth((t-L+8)/16))','''u=(t-L+10.)/20.
            return B-D*(10.*(1.-u)**2)+E*(10.*u**2)''')
edit('radius=ring_r[j,i]+excess+dr','radius=ring_r[j,i]+excess+exp(-((t-30.5)/6.7)**2)*(.21+.315*max(0.,-v.y))+dr')
exec(compile(code,str(src),'exec'))
