"""Read the Blender pose cache and test the face bib's line of sight.
This simulates skinning and UE local-scale composition, not the live face solve.
No UE or Blender process is started by this script.
"""
import os,sys,time,json
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
sys.dont_write_bytecode=True
from pathlib import Path
w=Path(__file__).resolve().parent
sys.path.insert(0,str(w.parent/'motion17'))
import rig
import numpy as np

def loadmesh(name):
    d=json.loads((w/(name+'FitJ.json')).read_text('utf8'))
    xyz=np.array(d['p'])*[1,-1,1]
    weights={b:(np.array(list(map(int,v))),np.array(list(v.values()))[:,None]) for b,v in d['weights'].items()}
    tris=np.array([(f[0],f[j],f[j+1]) for f in d['faces'] for j in range(1,len(f)-1)])
    return xyz,weights,tris
face=loadmesh('head')
cloth=loadmesh('suit')

def rot(q):
    return np.array([rig.turn(q,x) for x in (rig.X,rig.Y,rig.Z)])

def transforms(f,scale):
    memo={}
    def calc(b):
        if b not in memo:
            p,q=f[b][:3],f[b][3:7]
            s=scale.get(b,1.)
            if rig.parents[b]!='None':
                a,r,t=calc(rig.parents[b])
                p=rig.add(a,rig.turn(r,[p[0],p[1]*t,p[2]]))
                q=rig.qmul(r,q)
                s*=t
            memo[b]=(p,q,s)
        return memo[b]
    return calc
def skin(mesh,f,scale):
    xyz,weights,tris=mesh
    result=np.zeros_like(xyz)
    tx=transforms(f,scale)
    for k,(idx,w0) in weights.items():
        a,q=rig.fk(rig.mesh,k)
        b,r,s=tx(k)
        result[idx]+=(((xyz[idx]-a)@rot(q).T * [1.,s,1.])@rot(r)+b)*w0
    return result

def project(v,direction):
    # Ray along (0.15, 1, .04), or back. Per-ray xy projection into frontal X/Z.
    return np.column_stack((v[:,0]-.15*v[:,1],v[:,2]-.04*v[:,1],v[:,1]*direction))
def cast(suit,side):
    a,b,c=project(suit,side)[cloth[2]].transpose(1,0,2)
    lo=np.minimum(np.minimum(a,b),c)
    hi=np.maximum(np.maximum(a,b),c)
    e=b-a
    h=c-a
    det=e[:,0]*h[:,1]-e[:,1]*h[:,0]
    def uncovered(v):
        points=[]
        for i,(x,y,z) in enumerate(project(v,side)):
            m=np.where((lo[:,0]<=x)&(hi[:,0]>=x)&(lo[:,1]<=y)&(hi[:,1]>=y)&(hi[:,2]>=z)&(np.abs(det)>1.e-10))[0]
            x0=x-a[m,0]
            y0=y-a[m,1]
            u=(x0*h[m,1]-y0*h[m,0])/det[m]
            f=(y0*e[m,0]-x0*e[m,1])/det[m]
            if not np.any((u>=0)&(f>=0)&(u+f<=1)&(a[m,2]+u*e[m,2]+f*h[m,2]>=z)):points.append(i)
        return len(points)
    return uncovered
def measure(fs,i,values,deltas=(-1,0)):
    wardrobe=skin(cloth,fs[i],{})
    front=cast(wardrobe,1)
    back=cast(wardrobe,-1)
    x,y,z=face[0].T
    chest=(y>0)&(z<153)&(np.abs(x)<15)
    nape=(y<0)&(z<157)&(np.abs(x)<13)
    peaks=[]
    for s in values:
        row=[]
        for delta in deltas:
            j=i+delta
            c=s(j) if callable(s) else s
            sp={'spine_04':c,'spine_05':1./c,'clavicle_l':c,'clavicle_r':c}
            posed=skin(face,fs[j],sp)
            headp=transforms(fs[j],sp)('head')
            assert abs(headp[2]-1)<.00001
            diff=np.linalg.norm(np.array(headp[0])-rig.fk(fs[j],'head')[0])
            assert diff<.00005,diff
            row.append((front(posed[chest]),back(posed[nape])))
        peaks.append(row)
    print(i,peaks,flush=True)
    return peaks

if __name__=='__main__':
    data=json.loads((w.parent/'act17e/keys_BrushC.json').read_text('utf8'))
    measure(data,79,[1.,.6,.45])
