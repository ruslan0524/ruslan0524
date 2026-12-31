import numpy as np
from scipy.signal import butter,sosfilt
from scipy.io import wavfile
sr=48000;N=8*sr;t=np.arange(N)/sr;r=np.random.RandomState(2)
bp=lambda x,a,b,o=2:sosfilt(butter(o,[a,b],'band',fs=sr,output='sos'),x)
lp=lambda x,a:sosfilt(butter(2,a,fs=sr,output='sos'),x)
o=np.zeros((N,2))
def add(x,at,g=1,pan=0):
    i=int(at*sr); x=x[:N-i]; o[i:i+len(x),0]+=x*g*min(1,1-pan); o[i:i+len(x),1]+=x*g*min(1,1+pan)
for c in (0,1):
    n=r.randn(N); rain=bp(n,500,6500)*.045+lp(n,350)*.09
    o[:,c]+=rain*(1+.15*np.sin(t*.9+c))
for _ in range(330): # drops on the glass
    d=int(.02*sr); u=np.arange(d)/sr; add(np.sin(2*np.pi*r.uniform(1400,4200)*u)*np.exp(-u*r.uniform(180,420)),r.uniform(0,7.95),r.uniform(.006,.035),r.uniform(-.8,.8))
def tick(f): u=np.arange(int(.06*sr))/sr; return (np.sin(2*np.pi*f*u)+.5*np.sin(2*np.pi*f*2.7*u)+.5*r.randn(len(u))*np.exp(-u*600))*np.exp(-u*95)
for i in range(8): add(tick(2100 if i%2==0 else 1650),.25+i*.5,.17,.25)
for i in range(13): add(tick(2100 if i%2==0 else 1650),4.3+i*.25,.09+.004*i,.25)
# thunder far away, after the flash
u=np.arange(int(2.6*sr))/sr; add(lp(r.randn(len(u)),110)*np.minimum(u/.12,1)*np.exp(-u*1.7)*(1+.5*np.sin(u*13)),3.45,1.9)
def whoosh(d,lo,hi):
    n=int(d*sr);u=np.arange(n)/n;x=r.randn(n);k=8;y=0
    for j in range(k): f=lo*(hi/lo)**(j/(k-1)); y=y+bp(x,f*.75,f*1.3)*np.exp(-((u-(j+.5)/k)/.13)**2)
    return y*np.sin(np.pi*u)
add(whoosh(.5,300,3800),3.8,.75)
u=np.arange(int(.5*sr))/sr; add(np.sin(2*np.pi*(52*u+18*(1-np.exp(-u*18))/18*2))*np.exp(-u*9),4.03,.55)
m=t-4.15; e=np.clip(m/1.5,0,1)*np.clip((7.5-t)/.3,0,1)*(m>0)
ten=sum(np.sin(2*np.pi*f*t+3*np.sin(t*.7))*a for f,a in ((55,1),(58.27,.6),(82.4,.35),(110,.25),(116.5,.2))); o+=(lp(ten,420)*e*.085*(1+.25*np.sin(2*np.pi*(3*t+.25*np.clip(m,0,9)**2))))[:,None]
for i in range(5): add(whoosh(.42,500,2600),4.55+i*.62,.16+.03*i,.8*(-1)**i)
def pop(f): u=np.arange(int(.1*sr))/sr; return np.sin(2*np.pi*(f*u+f*.9*u*u*8))*np.exp(-u*45)
add(pop(330),.02,.3,-.3); add(pop(420),4.95,.42)
for k,(f,at) in enumerate(((880,7.38),(1318.5,7.5))):
    u=np.arange(int(1.*sr))/sr; add((np.sin(2*np.pi*f*u)+.25*np.sin(4*np.pi*f*u)*np.exp(-u*9))*np.minimum(u/.004,1)*np.exp(-u*5),at,.26,.2)
o[-int(.12*sr):]*=np.linspace(1,0,int(.12*sr))[:,None]
o=np.tanh(o*1.5)/1.1; o*=.8/abs(o).max(); wavfile.write('s.wav',sr,(o*32767).astype('i2'))
