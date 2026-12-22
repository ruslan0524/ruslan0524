"""Original soundtrack, synthesised here: desert wind, river, low drone, frame drum, reed flute, finger cymbals."""
import numpy as np, wave
from scipy.signal import butter, sosfilt, fftconvolve
R=48000; N=10*R; t=np.arange(N)/R; rng=np.random.default_rng(4)
bp=lambda x,a,b,o=2: sosfilt(butter(o,[a,b],'band',fs=R,output='sos'),x)
L=np.zeros(N); Rr=np.zeros(N); wet=np.zeros(N)
def put(x,at,g,pan=0.,send=0.):
    i=int(at*R); x=x[:max(0,N-i)]*g; L[i:i+len(x)]+=x*np.sqrt((1-pan)/2)*1.414; Rr[i:i+len(x)]+=x*np.sqrt((1+pan)/2)*1.414; wet[i:i+len(x)]+=x*send
ramp=lambda a,b: np.clip((t-a)/(b-a),0,1)
wind=bp(rng.normal(size=N),180,700)*(.6+.4*np.sin(2*np.pi*.17*t+1))*(.35+.65*ramp(6.4,7.4)); put(wind,0,.16,-.3); put(bp(rng.normal(size=N),220,900)*(.6+.4*np.sin(2*np.pi*.13*t))*(.35+.65*ramp(6.4,7.4)),0,.13,.3)
put(bp(rng.normal(size=N),500,2600)*(.6+.4*np.sin(2*np.pi*.8*t)*np.sin(2*np.pi*.31*t))*(1-ramp(3.6,4.1)),0,.05)
D=73.42
drone=sum(np.sin(2*np.pi*D*k*t*(1+d)+k)/k**1.25 for k in (1,2,3,4,5,6) for d in (-.0012,.0011))*np.clip(t/.6,0,1)*(.55+.45*ramp(6.5,8)); put(drone,0,.075,0,.05)
def drum(f=78,d=.42,s=.5): n=int(d*R); x=np.arange(n)/R; return (np.sin(2*np.pi*(f*x+18*(1-np.exp(-x*28))/28*2))*np.exp(-x*9)+s*bp(rng.normal(size=n),300,1600)*np.exp(-x*55)*.6)
def tek(): n=int(.12*R); x=np.arange(n)/R; return bp(rng.normal(size=n),1400,5200)*np.exp(-x*60)+.4*np.sin(2*np.pi*410*x)*np.exp(-x*50)
beat=.375
for b in range(int(10/beat)):
    at=b*beat; s=b%8; lvl=.55 if at<3.75 else 1.
    if at>9.2: break
    if s in(0,3,4): put(drum(),at,.34*lvl,0,.12)
    if s in(1,2,6,7): put(tek(),at,.14*lvl,.25 if s%2 else -.25,.15)
    if at>=3.75 and s in(5,7): put(tek(),at+beat/2,.08,.4,.15)
for at in (3.9,6.9): put(drum(52,1.5,.25),at,.62,0,.35)
def cym(): n=int(1.6*R); x=np.arange(n)/R; return sum(np.sin(2*np.pi*f*x) for f in (3120,4710,6890))*np.exp(-x*4.5)
for at in (0.05,3.9,6.9,8.4): put(cym(),at,.022,.35,.4)
# Phrygian dominant line on D
S={'D':587.33,'Eb':622.25,'F#':739.99,'G':783.99,'A':880.,'Bb':932.33,'C':523.25,'d':1174.66}
def flute(f,d):
    n=int((d+.12)*R); x=np.arange(n)/R; e=np.clip(x/.07,0,1)*np.clip((d+.12-x)/.12,0,1); vib=1+.0065*np.sin(2*np.pi*5.3*x)*np.clip((x-.18)/.25,0,1); ph=2*np.pi*np.cumsum(f*(vib-.03*np.exp(-x*30)))/R
    return e*(np.sin(ph)+.28*np.sin(2*ph)+.12*np.sin(3*ph)+.16*bp(rng.normal(size=n),f*.8,f*2.4))
for n,at,d in [('A',.4,.85),('Bb',1.3,.2),('A',1.5,.2),('G',1.7,.2),('F#',1.9,.75),('G',2.7,.2),('F#',2.9,.2),('Eb',3.1,.25),('D',3.38,.5),
               ('D',4.3,.32),('F#',4.65,.32),('G',5.0,.32),('A',5.4,.7),('Bb',6.15,.2),('A',6.35,.45),('d',7.05,1.0),('Bb',8.1,.22),('A',8.32,.22),('F#',8.54,.3),('Eb',8.86,.24),('D',9.1,.75)]: put(flute(S[n],d),at,.10,.08,.5)
ir=rng.normal(size=(2,int(2.2*R)))*np.exp(-np.arange(int(2.2*R))/R*3.1)
out=np.stack([L+.03*fftconvolve(wet,ir[0])[:N],Rr+.03*fftconvolve(wet,ir[1])[:N]]); out*=np.clip((10-t)/.55,0,1); out=np.tanh(out/np.abs(out).max()*1.25)*.85
with wave.open('out/sound.wav','wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(R); w.writeframes((out.T*32767).astype('<i2').tobytes())
