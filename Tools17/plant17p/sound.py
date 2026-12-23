"""An original periodic spindle, chuck clatter, gearbox, cutter and pneumatic bed."""
import numpy as np, wave
from pathlib import Path
rate=32000
n=rate*12
t=np.arange(n)/rate
rng=np.random.default_rng(199208)
f=np.arange(n//2+1)/12
def noise(lo,hi):
    v=np.fft.irfft(np.fft.rfft(rng.normal(size=n))*np.minimum(1.,np.minimum(f/lo,hi/(f+1))**3))
    return v/v.std()
a=t*2*np.pi
s=np.sin
base=.38*s(a*100+.044*s(a*13))+.15*s(a*200)+.22*s(a*49.75)+.09*s(a*300)
motor=.18*noise(60,300)+.14*noise(180,1200)*(.8+.2*s(12*a))+.07*noise(1900,5300)
rot=.08*s(893*a+14*s(a/3))+.044*s(1786*a+28*s(a/3))
engage=np.clip(.71+.74*s(a/6-1.6)+.25*s(3*a/4),0,1)
blade=engage*(.15*noise(1000,4600)+.07*s(2075*a+44*s(a/2))+.055*s(1390*a))*(.82+.18*s(63*a))
mix=base+motor+rot+blade
for off in (.29,2.4,4.73,6.1,7.53,9.95,11.1):
    for delay,ratio in ((0,1),(.091,.3),(.22,.6),(.389,.18)):
        dt=(t-off-delay)%12
        mix+=ratio*(1-np.exp(-1500*dt))*np.exp(-22*dt)*(.38*noise(220,3200)+.36*s(2*np.pi*dt*510)+.43*s(2*np.pi*dt*745))
for off in (2.47,7.29,11.17):
    dt=(t-off)%12
    mix+=.35*(1-np.exp(-140*dt))*np.exp(-6*dt)*noise(1600,4800)
for k,weight in [(1013,.12),(2583,.09),(3711,.07)]:mix+=np.roll(mix,k)*weight
samples=(np.tanh(.53*mix)*27200).astype('<i2')
with wave.open(str(Path(__file__).with_name('VectorMill17P.wav')),'wb') as fp:
    fp.setparams((1,2,rate,n,'NONE','not compressed'));fp.writeframes(samples.tobytes())
print('RMS',samples.std(),'peak',np.abs(samples).max(),'splice',abs(int(samples[-1])-int(samples[0])),'99th delta',np.percentile(np.abs(np.diff(samples)),99))
