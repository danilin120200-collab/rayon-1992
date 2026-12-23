from thumb import *
def gap(p):
 x,y,z=sub(p,[HUB[1]-34,-HUB[0]-4,HUB[2]])
 return math.hypot(math.hypot(x,.37*y+.929*z)-17.5,.929*y-.37*z)-1.4
def finger(f,s,d,key):
 c={}
 line=[fk(f,key+'_0%d_'%k+s,c)[0]for k in (1,2,3)]
 p,q=fk(f,key+'_03_'+s,c)
 line.append(add(p,turn(q,[2.15*d,0,0])))
 return [lerp(a,b,j/6) for a,b in zip(line,line[1:]) for j in range(6)]+[line[-1]]
def metric(f,s,d):
 t=finger(f,s,d,'thumb')
 o=sum([finger(f,s,d,k) for k in ('index','middle','ring','pinky')],[])
 return [round(x,3)for x in [min(map(gap,t)),min(map(gap,o)),math.sqrt(min(sum((p-q)**2 for p,q in zip(a,b)) for a in t for b in o))]]
if __name__=='__main__':
 for s,d in sides:GRIP[s][-6:]=solve(s,d)
 for i in range(18):
  f=steering(0,hump(i/17,0,.423,.563,.972))
  print(i,metric(f,'r',-1))
