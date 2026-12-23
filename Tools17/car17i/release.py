from measure import *
for s,d in sides: GRIP[s][-6:]=solve(s,d)
def release(i,params=(9,34,32,14,9,.5)):
 a,b,c,m,n,t=params
 # Hand briefly opens before it withdraws from the rim.
 alpha=gate(i,t,7)*(1-gate(i,9,16.5-t))
 lift=hump(i,0.,1.5,2.0,5.75)+hump(i,10.75,14.5,15.,16.5)
 f=steering(0,alpha)
 for k in ('index','middle','ring','pinky'):
  for j,deg in enumerate((a,b,c)):
   locally(f,k+'_0%d_r'%(j+1),Z,lift*deg)
 locally(f,'thumb_01_r',Z,m*lift)
 locally(f,'thumb_02_r',Z,n*lift)
 return f
def scan(params=()):
 frames=[release(i,*params) for i in range(18)]
 for i in list(range(0,16))+list(range(52,68)):
  print(i/4,metric(mix(frames[i//4],frames[i//4+1],(i%4)/4),'r',-1))
if __name__=='__main__':scan()
