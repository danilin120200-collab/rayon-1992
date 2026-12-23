"""Match Epic's in-place animation cycles to Victor's hip and limb dimensions."""
from rig import *
def canonical(name):
    fs=[convert(f) for f in read(name)['keys']]
    fs[-1]={b:list(v) for b,v in fs[0].items()}
    return fs
def make():
    jobs={}
    for gait in ('Idle','Walk','Run'):
        srcs={'':'Stand_Idle_Loop'} if gait=='Idle' else {k:gait+'_Loop_'+v for k,v in zip(('','B','L','R'),('F','B','LR','RL'))}
        for sign,n in srcs.items():
            fs=canonical(n)
            clip=gait+sign
            jobs[clip]=n
            check(clip,fs)
            save('keys_'+clip,fs)
    save('jobs17',list(jobs))
    save('cycles_sources',jobs)
if __name__=='__main__':make()
