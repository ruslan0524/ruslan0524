"""Cuts the voice lines onto the timeline, writes src/timeline.js (word times for lip sync and subtitles) and mixes the synthesised score."""
import numpy as np, subprocess, json, wave
from scipy.signal import butter, sosfilt, fftconvolve
R=48000; T=30.0; N=int(T*R); t=np.arange(N)/R; rng=np.random.default_rng(3)
W={'u':[("Tabriklayman.",.08,1.28),("Men",1.6,1.76),("bunga",1.88,2.16),("qirq",2.48,2.8),("yil",2.88,3.04),("sarfladim.",3.16,3.84),
 ("Yulduzlar",5.92,6.4),("ham",6.48,6.64),("o‘chadi.",6.68,7.44),("Birortasi",7.76,8.56),("uzr",8.64,8.88),("so‘ramaydi.",8.92,9.72),
 ("Lekin",10.951,11.2),("qara…",11.28,12.12),("Shuncha",12.56,13),("bo‘shliq",13.04,13.44),("ichida…",13.52,14.32),("choy",14.64,14.88),("hali",14.96,15.12),("issiq.",15.2,16.16),
 ("Yalpizli.",17.04,18.04),("Ma’no",18.4,18.64),("qidirma,",18.72,19.093),("bolam.",19.147,19.84),("Ich,",19.92,20.36),("sovib",20.56,20.8),("qoladi.",20.88,21.4)],
 's':[("Ustoz,",.144,.52),("hisobladim!",.64,1.4),("Koinot",1.6,1.92),("cheksiz.",2,2.64),("Biz",2.8,2.96),("esa…",3.12,3.56),("hech",3.92,4.16),("kimmiz.",4.24,4.76),
 ("Unda",6.45,6.56),("hammasi",6.88,7.28),("behudami?",7.4,7.96),("Yalpizlimi?",9.193,9.96),("Ustoz…",11.12,11.88),("yana",12.08,12.32),("bormi?",12.36,12.86)]}
# who, source start, source end, place on timeline, tempo, words per subtitle card
SEG=[('s',.05,4.85,.05,1.12,[2,2,2,2]),('u',.0,4.0,4.45,1.09,[1,2,3]),('s',6.38,8.05,8.35,1,[3]),('u',5.8,9.85,10.85,1,[3,3]),
     ('u',10.86,16.3,15.35,1,[2,3,3]),('s',9.1,10.02,21.2,1,[1]),('u',16.95,21.44,22.6,1,[1,3,1,2]),('s',11.02,12.88,27.75,1,[1,2])]
def load(p,af): return np.frombuffer(subprocess.run(['ffmpeg','-v','error',*p,'-af',af,'-ac','1','-ar',str(R),'-f','f32le','-'],capture_output=True,check=True).stdout,np.float32).astype(float)
SRC={'u':'audio/ustoz.mp3','s':'audio/shogird.mp3'}; PITCH={'u':2**(-1/12),'s':2**(2.4/12)}
vo=np.zeros(N); cards=[]
for who,a,b,at,tempo,split in SEG:
    x=load(['-i',SRC[who]],f"atrim={a}:{b},asetpts=PTS-STARTPTS,rubberband=tempo={tempo}:pitch={PITCH[who]}:formant={'preserved' if who=='u' else 'shifted'},highpass=f=75")
    f=int(.02*R); x[:f]*=np.linspace(0,1,f); x[-f*2:]*=np.linspace(1,0,f*2); x*=.11/np.sqrt(np.mean(x[np.abs(x)>.02]**2)); i=int(at*R); x=x[:N-i]; vo[i:i+len(x)]+=x
    ws=[[w,round(at+(p-a)/tempo,3),round(at+(q-a)/tempo,3)] for w,p,q in W[who] if p>=a-.01 and q<=b+.05]; assert len(ws)==sum(split),(ws,split)
    k=0
    for n in split: cards.append({'who':who,'words':ws[k:k+n]}); k+=n
    print(who,at,round(at+(b-a)/tempo,2),round(20*np.log10(np.abs(x).max()),1))
json_s=json.dumps(cards,ensure_ascii=False); open('src/timeline.js','w').write('export const CARDS='+json_s+';\n')
bp=lambda x,a,b,o=2: sosfilt(butter(o,[a,b],'band',fs=R,output='sos'),x); lp=lambda x,a: sosfilt(butter(2,a,'low',fs=R,output='sos'),x)
nz=lambda n: rng.normal(size=n); mus=np.zeros(N); fx=np.zeros(N); kf=lambda p: np.interp(t,*zip(*p))
def add(b,x,at,g=1): i=int(at*R); x=x[:max(0,N-i)]; b[i:i+len(x)]+=x*g
f=lambda m: 440*2**((m-69)/12)
# cold hum for the void, cut dead when the tea is poured
hum=sum(np.sin(2*np.pi*k*t+p) for k,p in((55,0),(55.4,1),(82.5,2),(110.3,3)))*.5+lp(nz(N),260)*2.2
mus+=hum*.030*kf([(0,1),(14.9,.9),(15.3,0),(30,0)])
def ep(m,d):  # soft electric piano with tape wobble
    n=int(d*R); x=np.arange(n)/R; ph=2*np.pi*f(m)*x+.35*np.sin(2*np.pi*.9*x); return (np.sin(ph+1.1*np.exp(-x*5)*np.sin(2*ph))+.25*np.sin(ph/2))*np.exp(-x*1.05)*np.clip(x/.012,0,1)
for at,ch in((.0,(45,60,64,67,71)),(2.0,(41,60,64,69)),(4.4,(38,60,65,69,72)),(6.3,(40,59,62,68)),(8.1,(45,60,64,71)),(10.2,(41,57,64,67)),(12.6,(38,57,60,65))):
    for j,m in enumerate(ch): add(mus,ep(m,3),at+j*.03,.030)
for at,ch in((22.45,(41,57,60,64,67)),(24.35,(43,59,62,65,69)),(26.2,(48,59,64,67,71)),(28.1,(45,60,64,67,71))):
    for j,m in enumerate(ch): add(mus,ep(m,3.2),at+j*.035,.036)
for b in range(16):  # brushed lo-fi beat, only in the last shot
    at=22.45+b*.47
    if at>29.6: break
    n=int(.2*R); x=np.arange(n)/R
    if b%4 in(0,): add(mus,np.sin(2*np.pi*(52*x+5*(1-np.exp(-x*30))/3))*np.exp(-x*16),at,.12)
    if b%4==2: add(mus,bp(nz(n),900,4200)*np.exp(-x*26),at,.10)
    add(mus,bp(nz(n),6000,11000)*np.exp(-x*70),at,.035)
def rustle(d): n=int(d*R); x=np.arange(n)/R; return bp(nz(n),1800,7500)*np.abs(np.sin(2*np.pi*5.5*x+1))**3*np.clip((d-x)/.1,0,1)
add(fx,rustle(2.6),.0,.05); add(fx,rustle(.5),3.9,.05)
n=int(1.1*R); x=np.arange(n)/R; add(fx,bp(nz(n),350,1500)*np.sin(np.pi*x/1.1)**2,9.95,.07)               # sigh
x=np.arange(int(1.1*R))/R; add(fx,np.sin(2*np.pi*(1500*x-600*x*x))*np.exp(-x*3.2),11.75,.035)            # star going out
n=int(3.3*R); x=np.arange(n)/R; pour=bp(nz(n),500,2600)*.35
for _ in range(150):
    m=int(.05*R); y=np.arange(m)/R; q=rng.uniform(0,3.2); i=int(q*R); fr=rng.uniform(420,800)+q*190; b=np.sin(2*np.pi*(fr*y+fr*4*y*y))*np.exp(-y*75); pour[i:i+m]+=b[:n-i]*rng.uniform(.3,1)
add(fx,pour*np.clip(x/.15,0,1)*np.clip((3.3-x)/.25,0,1),15.25,.085)
def sip(): n=int(.5*R); x=np.arange(n)/R; return bp(nz(n),1500,5200)*np.sin(np.pi*x/.5)*(.6+.4*np.sin(2*np.pi*34*x))
add(fx,sip(),23.75,.05); add(fx,sip(),27.15,.05)
def clink(): x=np.arange(int(.5*R))/R; return sum(np.sin(2*np.pi*q*x)*np.exp(-x*k) for q,k in((2350,16),(3820,22),(5900,30)))
add(fx,clink(),18.75,.03); add(fx,clink(),28.6,.022)
ir=nz(int(1.6*R))*np.exp(-np.arange(int(1.6*R))/R*4.2); wet=fftconvolve(mus+fx*.6+vo*.10,ir)[:N]*.016
env=lp(np.abs(vo),6); duck=1-.45*np.clip(env/.03,0,1)
bed=(mus+wet)*duck+fx; fade=np.clip((T-t)/.12,0,1)*np.clip(t/.01,0,1)
d=int(.011*R); L=vo+bed; Rr=vo+np.concatenate([np.zeros(d),bed[:-d]])*.95
out=np.stack([L,Rr])*fade; out=np.tanh(out*1.6/np.abs(out).max()*.8)
with wave.open('out/sound.wav','wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(R); w.writeframes((out.T*32000).astype('<i2').tobytes())
