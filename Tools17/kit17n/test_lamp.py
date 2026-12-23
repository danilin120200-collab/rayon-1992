"""Evaluate the generated lamp expressions against deterministic HUD fixtures.
This exercises the actual emitted branches, not a second version of kit logic.
An engine run remains necessary for input routing, shader and save tests.
"""
from pathlib import Path
import re, runpy, operator
lamp=runpy.run_path(str(Path(__file__).with_name('lamp.py')))
def parse(source):
    stack=[[]]
    for token in re.findall(r'\(|\)|"[^"]*"|[^\s()]+',source.replace(chr(96),'')):
        if token=='(':stack.append([])
        elif token==')':
            expr=stack.pop()
            stack[-1].append(expr)
        else:stack[-1].append(token)
    assert len(stack)==1
    return stack[0]
steps=parse(lamp['changes']())
fields={'self.'+s for s in lamp['FLAGS']}
def key(name):return '/Game/Logic/BP_BlockHUD.'+name
def testing(qa=None):
    state={s:False for s in fields}
    state.update({key(k):0 for k in ('UseMode','NavOpen','Blink14','BlinkAt14','Damage','WearCrumpleF','PumpTime14','OpticF15','OpticB15','FakeLeft14','FakeRight15')})
    for k in lamp['CORNERS']:state[key('Broken'+k+'15')]=False
    state['self.ProbeHood17N']=qa=='RayonRepair'
    state['self.ProbeSignals17N']=qa=='RayonPilot14'
    env={}
    log=[]
    def calc(e):
        if not isinstance(e,list):
            if e in ('true','false'):return e=='true'
            if e.startswith('"'):return e[1:-1]
            if e=='now':return time[0]
            if e in env:return calc(env[e])
            return float(e)
        op=e[0]
        if op=='set':
            name=e[1]
            assert name in state,name
            state[name]=calc(e[-1])
        elif op=='if':
            if calc(e[1]):
                for action in e[2:]:calc(action)
        elif op=='bind':
            env[e[1]]=e[2]
        elif op in state:return state[op]
        elif op=='and':return all(map(calc,e[1:]))
        elif op=='or':return any(map(calc,e[1:]))
        elif op=='not':return not calc(e[1])
        elif op in ('>=','>','<=','<','==','-'):
            return {'>=':operator.ge,'>':operator.gt,'<=':operator.le,'<':operator.lt,'==':operator.eq,'-':operator.sub}[op](*map(calc,e[1:]))
        elif op=='KismetSystemLibrary.PrintString':log.append(calc(e[1]))
        elif op=='KismetSystemLibrary.ParseParam':return qa==calc(e[-1])
        elif op.startswith('PlayerController.'):return calc(e[-1][-1]) in keys
        else:raise ValueError(op)
    time=[0]
    keys=set()
    def tick(n,held=()):
        for _ in range(n):
            time[0]+=1/60
            keys.clear()
            keys.update(held)
            for x in steps:calc(x)
            for side,event in [(-1,'FakeLeft14'),(1,'FakeRight15')]:
                if state[key(event)]:
                    state[key(event)]=False
                    state[key('Blink14')]=0 if state[key('Blink14')]==side else side
                    state[key('BlinkAt14')]=time[0]
            for panel in 'FB':
                x=4 if state[key('Blink14')]==-1 else 8 if state[key('Blink14')]==1 else 0
                state[key('Optic'+panel+'15')]=x+sum(2**j*state[key('Broken'+panel+q+'15')] for j,q in enumerate('LR',4))
    return tick,state,log

for mask in range(16):
    tick,s,log=testing()
    corners=[key('Broken'+c+'15') for c in lamp['CORNERS']]
    start=[bool(mask&(1<<i)) for i in range(4)]
    for _ in range(2):
        for k,v in zip(corners,start):s[k]=v
        s[key('UseMode')]=10
        tick(2)
        for k in corners:s[k]=False
        s[key('UseMode')]=0
        tick(2)
        assert [s[k] for k in corners]==start
    assert log.count('17N.Repair.KeepLenses')==2
tick,s,log=testing('RayonRepair')
s[key('Damage')]=1.
s[key('WearCrumpleF')]=.95
tick(3)
s[key('UseMode')]=10
tick(35)
for k in corners:s[k]=False
s[key('UseMode')]=0
tick(2)
assert '17N.Repair.PanelsFLBR' in log,log
print('All 16 masks x 2 visits, repair proof',log)
tick,s,log=testing('RayonPilot14')
s[key('UseMode')]=3
s[key('FakeLeft14')]=True
tick(250)
assert '17N.Indicator.LtoR.BothPanels' in log and '17N.Indicator.Cancelled' in log,log
print('Pilot fixture',log)
tick,s,log=testing()
tick(2,['Left'])
s[key('UseMode')]=3
tick(2,['Left'])
assert not log
tick(1)
tick(45,['Left'])
assert s[key('Blink14')]==-1
tick(3,['Right'])
assert s[key('Blink14')]==1
tick(1)
tick(3,['Right'])
assert s[key('Blink14')]==0
tick(1)
s[key('NavOpen')]=True
tick(3,['Left'])
s[key('NavOpen')]=False
s[key('PumpTime14')]=.5
tick(3,['Right'])
assert s[key('Blink14')]==0 and len(log)==3
print('Hold, reverse, cancel, menu/fuelling gates OK')
