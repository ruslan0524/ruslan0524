"""Sound for the 28 s Reel: the first 8 s of snd.py go on with rain, a warm theme and soft UI sounds. No voice: 15.3-19 s is left quiet for it."""
import re
src=open('snd.py').read().split("o[-int(.12*sr):]")[0].replace("N=8*sr","N=28*sr").replace("range(330)","range(800)").replace("r.uniform(0,7.95)","r.uniform(0,19.3)")
src=src.replace("    o[:,c]+=rain*(1+.15*np.sin(t*.9+c))","    o[:,c]+=rain*(1+.15*np.sin(t*.9+c))*np.interp(t,[0,7.9,8.0,8.3,11,19.2,19.7,28],[1,1,.35,.7,.6,.45,0,0])")
exec(src)
def tone(f,d,dec,h=((1,1),(2,.3),(3,.12))): u=np.arange(int(d*sr))/sr; return sum(a*np.sin(2*np.pi*f*k*u)*np.exp(-u*dec*(1+.5*(k-1))) for k,a in h)*np.minimum(u/.004,1)
hz=lambda m:440*2**((m-69)/12)
mus=np.zeros((N,2)); keep=o; 
def pad(ms,at,d,g):
    u=np.arange(int(d*sr))/sr; e=np.minimum(u/.5,1)*np.minimum((d-u)/.6,1).clip(0)
    for i,m in enumerate(ms):
        x=lp(sum(np.sin(2*np.pi*hz(m)*(1+dt)*u+p)+.35*np.sin(4*np.pi*hz(m)*(1+dt)*u) for dt,p in ((-.0016,0),(.0015,1.7))),1500)*e*g; a=int(at*sr); x=x[:N-a]; q=.25*(-1)**i
        mus[a:a+len(x),0]+=x*(1-q); mus[a:a+len(x),1]+=x*(1+q)
def pl(m,at,g,p=0): # pluck with echoes
    for k in range(4):
        x=tone(hz(m),1.2,4.5)*g*.42**k; a=int((at+k*.3)*sr); x=x[:max(0,N-a)]
        if len(x): q=p*(-1)**k; mus[a:a+len(x),0]+=x*(1-q); mus[a:a+len(x),1]+=x*(1+q)
B=.6 # 100 bpm
ch=[(8.15,3.05,(53,60,64,69)),(11.2,2.4,(55,59,62,67)),(13.6,2.4,(57,60,64,72)),(16.0,3.6,(53,57,60,64)),(19.5,2.0,(48,55,64,67)),(21.5,2.0,(55,59,62,71)),(23.5,2.1,(57,60,64,69)),(25.4,2.6,(48,55,60,64,67,72))]
for at,d,c in ch:
    pad(c,at,d+.5,.020 if at<19 else .030)
    n=int(d/(B/2)) if at<25 else 5
    for i in range(n): pl(c[(i*2+i//4)%len(c)]+12,at+i*B/2,(.032 if at<11.2 else .022 if at<19 else .055),.4)
    if at>=19: # soft beat for the morning
        for i in range(int(d/B)): u=np.arange(int(.22*sr))/sr; add(np.sin(2*np.pi*(48*u+3.2*(1-np.exp(-u*30))))*np.exp(-u*16),at+i*B,.30); h=bp(r.randn(int(.05*sr)),6000,12000)*np.exp(-np.arange(int(.05*sr))/sr*90); add(h,at+i*B+B/2,.10,.3)
o+=mus*np.interp(t,[0,15.2,15.5,18.9,19.4,28],[1,1,.55,.55,1,1])[:,None]
add(whoosh(.5,500,5000),7.75,.35); add(tone(880,1.3,4),8.05,.2,-.2); add(tone(1318.5,1.4,4),8.2,.2,.2)
add(pop(330),8.36,.28,-.3); add(whoosh(.5,300,3000),10.85,.4); add(pop(330),11.47,.28); add(whoosh(1.1,250,1500),12.0,.2)
add(tone(659,.25,18),11.75,.10); add(tone(988,.3,16),13.78,.16); add(whoosh(.35,900,5000),13.9,.16)         # record, send
add(tone(784,.9,5),14.3,.15,-.2); add(tone(1175,1.,5),14.42,.17,.2); add(pop(420),15.3,.4)                 # answer, bubble
add(whoosh(.7,400,6000),19.15,.4)
for i in range(11): # birds
    a=19.8+i*.37+r.uniform(0,.2); f=r.uniform(3000,4600)
    for k in range(r.choice([2,3])): u=np.arange(int(.07*sr))/sr; add(np.sin(2*np.pi*(f*u+r.uniform(-7000,9000)*u*u))*np.sin(np.pi*u/.07)**2,a+k*.1,.035,r.uniform(-.7,.7))
for a,f in ((20.0,330),(20.75,392),(21.5,494)): add(pop(f),a,.38,.3)
u=np.arange(int(1.*sr))/sr; add(whoosh(.8,300,2500),23.05,.3); add(np.sin(2*np.pi*(46*u+4*(1-np.exp(-u*14))))*np.exp(-u*5),23.65,.55)
for i,m in enumerate((84,88,91,96,100)): add(tone(hz(m),1.6,3.5),23.7+i*.07,.045,(-1)**i*.5)
add(pop(392),24.25,.3); add(pop(523),24.55,.42); add(pop(440),25.0,.25); c=tone(1800,.05,90); add(c,25.9,.22); add(c,25.98,.12)
o*=np.interp(t,[0,27.2,27.98,28],[1,1,0,0])[:,None]
o=np.tanh(o*1.5)/1.1; o*=.8/abs(o).max(); wavfile.write('reel.wav',sr,(o*32767).astype('i2'))
for a,b in ((0,4),(4,8),(8,11.2),(11.2,15.3),(15.3,19.5),(19.5,23.5),(23.5,28)): x=o[int(a*sr):int(b*sr)]; print(a,b,'rms %.1f dB'%(20*np.log10(np.sqrt((x**2).mean()))),'peak %.2f'%abs(x).max())
