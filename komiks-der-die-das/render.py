import cv2,numpy as np,sys,math
from PIL import Image,ImageDraw,ImageFont,ImageFilter
cv2.setNumThreads(1)
S=1.6;W,H=756,1344;OW,OH=1080,1920;K=OW/W;FPS=30
Z=np.load('L.npz'); L={k:Z[k] for k in Z.files}
F=lambda n,s:ImageFont.truetype('fonts/'+n+'.ttf',s)
U,V=np.meshgrid((np.arange(OW)-OW/2)/K,(np.arange(OH)-OH/2)/K); U=U.astype('f4');V=V.astype('f4')
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def desk(y): return .95+.55*np.clip((y-880)/464,0,1)
def dbg(y): e=ss(740,890,y); return .3*(1-e)+desk(y)*e
def g2(X,Y,x,y,sx,sy): return np.exp(-(((X-x)/sx)**2+((Y-y)/sy)**2)/2)
def cam(z,c,dfun):
    y0=c[1]+V/z; d=dfun(y0); zz=1+(z-1)*d; return c[0]*d+378*(1-d)+U/zz, c[1]*d+672*(1-d)+V/zz
def samp(a,X,Y): return cv2.remap(a,((X+.5)*S-.5).astype('f4'),((Y+.5)*S-.5).astype('f4'),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
R=np.random.RandomState(4)
ST=[(R.rand()*820-30,R.rand(),R.uniform(1000,1500),R.uniform(26,70),R.uniform(.25,.7),R.choice([1,1,2])) for _ in range(95)]
RUN=[(R.uniform(300,750),R.rand(),R.uniform(60,150),R.uniform(1.6,3),R.rand()*9) for _ in range(26)]
def rain(t):
    c=np.zeros((int(H*S*.62),L['a_gl'].shape[1]),'u1'); r=c.copy()
    for x,p,v,l,a,w in ST:
        y=(p*1100+v*t)%1100-120; xx=x-(y*.07)
        cv2.line(c,(int(xx*S*8),int(y*S*8)),(int((xx-l*.07)*S*8),int((y+l)*S*8)),int(255*a),int(w),cv2.LINE_AA,3)
    for x,p,v,w,q in RUN:
        tt=t+.35*math.sin(t*2.1+q); y=(p*860+v*tt)%860-40; xs=lambda yy:x+3*math.sin(yy*.045+q)
        for i in range(9):
            y1=y-i*7; cv2.line(r,(int(xs(y1)*S*8),int(y1*S*8)),(int(xs(y1-7)*S*8),int((y1-7)*S*8)),int(150*(1-i/9)),int(w*1.2),cv2.LINE_AA,3)
        cv2.circle(r,(int(xs(y)*S*8),int(y*S*8)),int(w*S*8),235,-1,cv2.LINE_AA,3)
    out=np.zeros((L['a_gl'].shape),'f4'); out[:c.shape[0]]=np.maximum(c.astype('f4')*.55,r); return out
def lamp(t):
    f=.985+.02*math.sin(t*9.1)+.012*math.sin(t*23.7)
    for c in (1.72,1.86,6.1): f-=.34*math.exp(-((t-c)/.035)**2)
    return f
def flash(t): return max((math.exp(-(t-c)/d) if t>=c else 0)*a for c,d,a in ((3.18,.07,.8),(3.34,.22,1.)))
def fig(k,t,X,Y):
    b=math.sin(2*math.pi*t/3.2); X=X.copy();Y=Y.copy()
    if k=='a':
        Y+=1.5*b*g2(X,Y,230,860,150,110); X-=(X-230)*.004*b*g2(X,Y,230,900,130,120)
        n=ss(.4,2.2,t)*2.6+.9*b; Y-=n*g2(X,Y,350,640,95,85)*np.clip((800-Y)/90,0,1)
        # the pen
        w=min(1,max(0,(2.5-t)*3))*(1 if t>.15 else 0); wt=g2(X,Y,455,985,42,26); X-=wt*w*(1.9*math.sin(t*17)+2.2*math.sin(t*2.6)); Y-=wt*w*1.5*math.sin(t*21+1)
        bl=max(math.exp(-((t-1.05)/.06)**2),math.exp(-((t-2.95)/.075)**2))
        for ex,ey,sx in ((352,679,13),(385,684,9)): Y-=bl*6.2*g2(X,Y,ex,ey-1,sx,5.0)
    else:
        q=t-4; Y+=1.7*b*g2(X,Y,340,960,170,100)
        sh=2.4*math.sin(q*1.9)+.7*math.sin(q*7.3); X-=sh*g2(X,Y,365,650,140,150)*np.clip((900-Y)/160,0,1)
        Y-=2.2*ss(.3,1.6,q)*g2(X,Y,365,640,130,120)
        br=ss(.6,1.,q)*(1+.35*math.sin(q*3)); Y-=br*1.9*g2(X,Y,390,672,34,9)
        bl=math.exp(-((q-1.9)/.09)**2)+math.exp(-((q-3.0)/.07)**2)
        for ex,ey in ((362,697),(418,690)): Y-=bl*2.8*g2(X,Y,ex,ey-1,13,4.6)
    return X,Y
def text(lines,pad=30): return lines
def spr(txt,col,sz):
    f=F('comic-neue-latin-700-italic',sz*2); bb=f.getbbox(txt,stroke_width=8); w,h=bb[2]-bb[0]+140,bb[3]-bb[1]+140; o=(70-bb[0],70-bb[1])
    gl=Image.new('L',(w,h)); ImageDraw.Draw(gl).text(o,txt,255,f,stroke_width=14,stroke_fill=255); gl=gl.filter(ImageFilter.GaussianBlur(20))
    im=np.zeros((h,w,4),'f4'); a=np.asarray(gl,'f4')/255; im[...,:3]=col; im[...,3]=a*.95
    for sw,c in ((14,(22,16,14)),(6,(255,255,255))):
        m=Image.new('L',(w,h)); ImageDraw.Draw(m).text(o,txt,255,f,stroke_width=sw,stroke_fill=255); m=np.asarray(m,'f4')[...,None]/255*(.75 if sw==14 else 1)
        im[...,:3]=im[...,:3]*(1-m)+np.array(c,'f4')*m; im[...,3:]=im[...,3:]*(1-m)+m
    im[...,:3]*=im[...,3:]; return cv2.resize(im,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)
OR=(40,140,255);PU=(255,70,150)
WORDS=[('der?',OR,92,0.),('das?',PU,92,72.),('Dativ?',PU,78,144.),('die?',OR,92,216.),('Akkusativ?',OR,70,288.),('?',OR,84,36),('?',(150,150,150),60,180),(',',(150,150,150),70,108),('?',(150,150,150),52,252),(',',(150,150,150),64,324)]
SP=[spr(w[0],w[1],w[2]) for w in WORDS]
def paste(img,sp,x,y,s,rot,al):
    h,w=sp.shape[:2]; M=cv2.getRotationMatrix2D((w/2,h/2),rot,s); M[0,2]+=x-w/2; M[1,2]+=y-h/2
    r=cv2.warpAffine(sp,M,(OW,OH),flags=cv2.INTER_LINEAR)*al; return img*(1-r[...,3:])+r[...,:3]
def ang(q): return 26*q+20*max(0,q-1.2)**2
def orbit(img,q,front,z,cx,cy):
    if q<0: return img
    lay=np.zeros((OH,OW),'u1'); dk=lay.copy(); A=ang(q); g=ss(0,.6,q)*(1-ss(3.55,3.9,q))
    for i in range(16):
        rr=.62+.05*(i%9); rx,ry=330*rr*1.18*z,150*rr*z; st=(i*97+A*1.7*(1+.04*(i%5)))%360; ln=38+17*(i%4); off=(i%3-1)*34
        n=16; pts=[]
        for j in range(n+1):
            a=math.radians(st+ln*j/n); pts.append((cx+rx*math.cos(a)-ry*.28*math.sin(a),cy+off+ry*math.sin(a)-rx*.10*math.cos(a),math.sin(a)))
        for j in range(n):
            if (pts[j][2]>0)!=front: continue
            w=int(1+(9 if i%4==0 else 4)*math.sin(math.pi*(j+.5)/n)); p=tuple(int(v*8) for v in pts[j][:2]);p2=tuple(int(v*8) for v in pts[j+1][:2])
            cv2.line(dk,(p[0]+16,p[1]+24),(p2[0]+16,p2[1]+24),150,w+1,cv2.LINE_AA,3); cv2.line(lay,p,p2,235,w,cv2.LINE_AA,3)
    a=dk[...,None].astype('f4')/255*g*.8; img=img*(1-a); a=lay[...,None].astype('f4')/255*g*.75; img=img*(1-a)+np.array([225,218,212],'f4')*a
    it=[]
    for i,(w,c,sz,p) in enumerate(WORDS):
        a=math.radians(p+A+195); s=math.sin(a)
        if (s>0)!=front: continue
        q0=q-.09*i; 
        if q0<=0: continue
        pop=1+(-math.exp(-9*q0)*math.cos(16*q0)); small=i>4; rx,ry=(345,128) if not small else (395,185)
        it.append((s,SP[i],cx+rx*z*math.cos(a)*(0.85 if i==4 else 1),cy+(-12 if not small else 25)+ry*z*s-34*z*math.cos(a)+7*math.sin(q*3+i),z*pop*(1.0+.2*s),7+5*math.sin(q*2.3+i*2),g_word(q)*(.93+.07*s)))
    for x in sorted(it,key=lambda v:v[0]): img=paste(img,*x[1:])
    return img
def g_word(q): return 1-ss(3.55,3.95,q)*.85
CREAM=(214,238,250);INK=(20,16,15)
def box_caption():
    im=Image.new('RGBA',(760,270)); d=ImageDraw.Draw(im); d.polygon([(26,30),(706,18),(716,226),(16,236)],fill=(15,16,20,255)); d.polygon([(12,16),(692,4),(702,212),(2,222)],fill=(15,16,20,255)); d.polygon([(19,23),(685,11),(695,205),(9,215)],fill=(250,238,214,255))
    d.text((44,18),'00:40',(196,72,20),F('bangers-latin-400-normal',104)); d.text((44,132),'Ertaga A1 imtihoni...',(20,16,15),F('comic-neue-latin-700-normal',60),stroke_width=1,stroke_fill=(20,16,15)); return im
def bubble():
    im=Image.new('RGBA',(1880,900)); d=ImageDraw.Draw(im); e=lambda o,c:(d.rounded_rectangle((60-o,250-o,1820+o,760+o),220,fill=c),d.polygon([(760-o*1.5,275),(930,30-o*2.2),(985+o*1.6,275)],fill=c))
    d.rounded_rectangle((76,268,1840,786),220,fill=(0,0,0,120)); e(13,(15,16,20,255)); e(0,(255,253,247,255))
    f=F('comic-neue-latin-700-normal',116); d.text((940,372),'Yana adashdim...',(20,16,15),f,anchor='mm',stroke_width=3,stroke_fill=(20,16,15))
    parts=[('Qaysi biri ',(20,16,15)),('der',(208,84,10)),(', qaysi biri ',(20,16,15)),('das',(116,50,220)),('?!',(20,16,15))]; tot=sum(f.getlength(p) for p,_ in parts); s=min(1,1620/tot); f=F('comic-neue-latin-700-normal',int(116*s)); x=940-sum(f.getlength(p) for p,_ in parts)/2
    for p,c in parts: d.text((x,560),p,c,f,anchor='lm',stroke_width=3,stroke_fill=c); x+=f.getlength(p)
    return im.resize((940,450),Image.LANCZOS)
def tosp(im): a=np.asarray(im).astype('f4'); o=np.dstack([a[...,2],a[...,1],a[...,0],a[...,3]/255]); o[...,:3]*=o[...,3:]; return o
CX,CY=450,385
CAP,BUB=tosp(box_caption()),tosp(bubble())
vig=(1-.32*np.clip(((U/378)**2*.6+(V/672)**2*.8)-.35,0,1))[...,None]
def scene(k,t):
    if k=='a':
        e=ss(0,4.6,t); z=1.05+.13*e; c=(378+(352-378)*e,672+(700-672)*e+1.5*math.sin(t*1.1)); hx=hy=0
    else:
        q=t-4; e=ss(0,4.2,q); z=1.08+.10*e; k_=math.exp(-q*7)*14; hx,hy=k_*math.sin(q*70),k_*math.cos(q*57); c=(378-6*e+hx,672+10*e+hy+1.5*math.sin(t*1.3))
    X,Y=cam(z,c,dbg)
    if k=='a': # the painted steam drifts
        m=g2(X,Y,583,795,30,42); up=(850-Y).clip(0,110)/110; X=X+m*up*(6*np.sin(Y*.075+t*4.2)+3*np.sin(Y*.14+t*6.3))
    img=samp(L[k+'_bg'],X,Y); gl=samp(L[k+'_gl'],X,Y)[...,None]/255; fl=flash(t); gf=samp(L[k+'_gf'],X,Y)[...,None]/255 if fl>.01 else 0
    r=samp(rain(t),X,Y)[...,None]/255; img=img*(1+gf*(.5*fl)); img=img+(np.array([255,238,214],'f4')-img)*r*gl*.62+gf*fl*np.array([62,48,34],'f4')
    tw=1+.35*math.sin(t*2.3)*g2(X,Y,505,560,26,26)[...,None]*gl; img=img*tw
    hc=None
    if k=='b':
        zz=1+(z-1); hc=(540+(372-c[0])*zz*K,960+(432-c[1])*zz*K); img=orbit(img,t-4.12,False,z*.98,*hc)
    X2,Y2=cam(z,c,desk); X2,Y2=fig(k,t,X2,Y2)
    a=samp(L[k+'_fg'],X2,Y2)[...,None]/255; f=samp(L[k+'_im'],X2,Y2); img=img*(1-a)+f*a
    wm=samp(L[k+'_warm'],X,Y)[...,None]; img*=1+wm*(lamp(t)-1)*1.5; img*=1+.10*fl
    if k=='a':
        # extra curls of steam
        for i in range(3):
            p=(t*.42+i/3)%1; x=583+9*math.sin(p*7+i*2); y=842-125*p; img+=(g2(X,Y,x+6*np.sin(Y*.06+t*2+i),y,7+13*p,20)*34*math.sin(math.pi*p))[...,None]*np.array([.85,.95,1],'f4')
        # dust in the light
        for i in range(14):
            x=440+(i*53)%250+8*math.sin(t*.7+i); y=690+((i*71)%190-t*9)%190; img+=(g2(X,Y,x,y,1.3,1.3)*70*(.5+.5*math.sin(t*1.7+i*2)))[...,None]*np.array([.5,.8,1],'f4')
    else:
        img=orbit(img,t-4.12,True,z*.98,*hc)
        p=ss(7.35,7.75,t)*(.9+.1*math.sin(t*30)); 
        if p>0: img=img*(1-.25*p)+(np.exp(-(((X-600)/330)**2+((Y-1230)/420)**2))*p)[...,None]*np.array([235,70,150],'f4')*.8
    img*=vig
    if k=='a':
        q=t+.12; pop=1-math.exp(-13*q)*math.cos(15*q); img=paste(img,CAP,CX,CY,pop,0,1)
    elif t>4.95:
        q=t-4.95; pop=1-math.exp(-11*q)*math.cos(17*q); img=paste(img,BUB,540,1395+3*math.sin(t*2),pop,0,min(1,q*12))
    return img
def frame(i):
    t=i/FPS; T0=4.0
    if t<T0: img=scene('a',t)
    else:
        p=(t-T0)/.27
        img=scene('b',t)
        if p<1:
            old=scene('a',t); x=(1-(1-p)**3)*(OW+520)-260; d=(U*K+540)+(V*K)*.22-x+0
            m=np.clip(-d,0,1)[...,None]; img=img*m+old*(1-m); b=np.clip(26-abs(d),0,1)[...,None]; img=img*(1-b)+np.array(INK,'f4')*b; b=np.clip(17-abs(d),0,1)[...,None]; img=img*(1-b)+np.array(CREAM,'f4')*b
    return np.clip(img,0,255).astype('u1')
if __name__=='__main__':
    if sys.argv[1]=='s':
        for i in map(int,sys.argv[2:]): cv2.imwrite(f's{i:03d}.jpg',frame(i))
    else:
        n,m=int(sys.argv[1]),int(sys.argv[2])
        for i in range(n,240,m): cv2.imwrite(f'f/{i:04d}.jpg',frame(i),[1,96])
