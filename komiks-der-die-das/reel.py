"""The whole 28 s Reel. reel.py s <frames...> = stills; reel.py <n> <m> = every m-th frame from n into f/"""
import sys,os,render as r
from render import *
Z2=np.load('L2.npz'); L.update({k:Z2[k] for k in Z2.files}); N=840; ALT=os.environ.get('ALT')
T=dict(c=8.,d=11.2,e=19.5,f=23.5)
def sp(n):
    a=cv2.imread('sp/'+n+'.png',-1).astype('f4'); a[...,3]/=255; a[...,:3]*=a[...,3:]; return a
C={n[:-4]:sp(n[:-4]) for n in os.listdir('sp')}
r.CX,r.CY=345,350; r.CAP,r.BUB=C['cap1'],C['bub2']
def put(img,n,x,y,q,dy=0,rot=0,z=1.):
    """pop in at local time q; x,y = centre"""
    if q<=0: return img
    s=1-math.exp(-12*q)*math.cos(15*q); return paste(img,C[n],x,y+dy,max(.05,s)*z,rot,min(1,q*12))
def glass(img,k,t,X,Y,amt=.62):
    gl=samp(L[k+'_gl'],X,Y)[...,None]/255; ra=samp(rain(t),X,Y)[...,None]/255; return img+(np.array([255,238,214],'f4')-img)*ra*gl*amt
samp=lambda a,X,Y: r.samp(a,X,Y).astype('f4')
VIO=np.array([255,95,165],'f4')
def sc_c(t):
    q=t-T['c']; e=ss(0,3.2,q); push=ss(2.75,3.3,q)**2; z=1.16-.07*ss(0,2.2,q)+.75*push; c=(378+(470-378)*push+8*e,690+(880-690)*push+1.5*math.sin(t*1.1))
    X,Y=cam(z,c,dbg); m=g2(X,Y,583,795,30,42); u=(850-Y).clip(0,110)/110; X=X+m*u*(6*np.sin(Y*.075+t*4.2)+3*np.sin(Y*.14+t*6.3))
    img=glass(samp(L['c_bg'],X,Y),'c',t,X,Y)
    X2,Y2=cam(z,c,desk); b=math.sin(2*math.pi*q/3); Y2=Y2+1.5*b*g2(X2,Y2,230,860,150,110)
    n=2.6*math.exp(-q*2.2)*math.cos(q*5)+1.2*b; Y2=Y2-n*g2(X2,Y2,345,650,95,85)*np.clip((800-Y2)/90,0,1)
    bl=math.exp(-((q-.95)/.065)**2)+math.exp(-((q-2.35)/.06)**2)
    for ex,ey,sx in ((343,678,12),(385,687,8)): Y2=Y2-bl*7.2*g2(X2,Y2,ex,ey-1,sx,6.5)
    a=samp(L['c_fg'],X2,Y2)[...,None]/255; img=img*(1-a)+samp(L['c_im'],X2,Y2)*a
    wm=samp(L['c_warm'],X,Y)[...,None]; img*=1+wm*(lamp(t+2.6)-1)*1.5
    k=.55+.45*math.sin(q*3.4-1.2); on=1.5*math.exp(-q*1.4)+.55*k; img+=(g2(X2,Y2,455,845,95,75)*46*on)[...,None]*VIO/255+(g2(X2,Y2,350,700,70,90)*12*on)[...,None]*VIO/255
    for i in range(3): # rings leaving the phone
        p=(q*.75+i/3)%1; d=np.hypot(X2-478,(Y2-850)); img+=(np.exp(-((d-20-120*p)/2.4)**2)*np.clip((845-Y2)/30,0,1)*110*(1-p)*min(1,q*2))[...,None]*VIO/255
    for i in range(16):
        p=(q*.35+i*.137)%1; img+=(g2(X,Y,450+((i*47)%120-60)*(.4+p),835-170*p,1.5,1.5)*170*math.sin(math.pi*p))[...,None]*np.array([1,.6,.85],'f4')
    img*=vig; img=put(img,'cap3',345,350,q-.35)
    return img
Q=np.float32([[522.2,745.],[737.,765.7],[649.8,1265.8],[437.,1229.4]])/K
SC={n:cv2.imread('scr_'+n+'.png') for n in ('rec1','rec2','rec3','card')}; sh,sw=SC['card'].shape[:2]; sh2=sh*sw//sw
SC={k:cv2.GaussianBlur(v,(0,0),.6) for k,v in SC.items()}; HS=cv2.getPerspectiveTransform(np.float32([[0,0],[sw,0],[sw,sh],[0,sh]]),Q)
def screen(q):
    if q<3.0:
        s=SC['rec%d'%min(3,1+int(max(0,q-.6)))].copy()
        if q>2.55: p=(q-2.55)/.45; o=s.copy(); cv2.circle(o,(int(sw*.73),int(sh*.848)),int(30+150*p),(255,255,255),-1,cv2.LINE_AA); s=cv2.addWeighted(o,.45*(1-p),s,1-.45*(1-p),0)
        return s
    p=ss(3.,3.4,q); 
    if p>=1: return SC['card']
    a=SC['rec3'].astype('f4'); n=int((1-p)*260); b=np.full_like(a,a[3,3].tolist() if 0 else 243.); b[n:]=SC['card'][:sh-n]; b[int(sh*.92):]=SC['card'][int(sh*.92):]; return (a*(1-p)+b*p).astype('u1')
def sc_d(t):
    q=t-T['d']; e=ss(.9,2.1,q); e2=ss(3.0,4.4,q); z=1.30-.28*ss(0,.5,q)+.03*q*(1-e)+1.05*e+1.0*e2+.02*max(0,q-4.4); th=math.radians(8.6)*max(e*.8,0)+math.radians(8.6)*.2*e2
    tx,ty=378+(410-378)*e+(424-410)*e2,672+(705-672)*e+(648-705)*e2; oy=(0+18*e+(-60)*e2)/1
    ct,st=math.cos(th),math.sin(th); u=U/z; v=(V-oy)/z; X=(tx+ct*u-st*v).astype('f4'); Y=(ty+st*u+ct*v).astype('f4')
    img=glass(samp(L['d_im'],X,Y),'d',t,X,Y); wm=samp(L['d_warm'],X,Y)[...,None]*np.clip((X-500)/80,0,1)[...,None]; img*=1+wm*(lamp(t)-1)
    d=np.hypot((X-413),(Y-630)*.8); ar=samp(L['d_arc'],X,Y); talk=1 if q<2.6 or 3.5<q<7.2 else .35
    img=img*(1-.45*ar*(.5-.5*np.sin(d*.16-t*11)))[...,None]+(ar*(.5+.5*np.sin(d*.16-t*11))*95*talk)[...,None]*np.array([1,.72,.95],'f4')
    # out->image is [x,y]; image->out for the screen homography
    A=np.array([[ct,st,0],[-st,ct,0],[0,0,1.]])@np.array([[1,0,-tx],[0,1,-ty],[0,0,1.]]); B=np.array([[z*K,0,OW/2],[0,z*K,OH/2+oy*K],[0,0,1.]]); M=B@A@HS
    sc=screen(q); f=z*150*K/sw
    if f<.7: sc=cv2.GaussianBlur(sc,(0,0),.32/f)
    s=cv2.warpPerspective(sc,M,(OW,OH),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).astype('f4')
    m=cv2.remap(L['d_scr'],((X+.5)*4-.5).astype('f4'),((Y+.5)*4-.5).astype('f4'),cv2.INTER_LINEAR).astype('f4')[...,None]/255
    gd=.95+.05*np.sin((X+Y)*.02-t*2)[...,None]; s=s*(1-.10*(1-e2))*gd+np.array([18,6,10],'f4')*(1-e2); img=img*(1-m)+s*m
    img*=1-(1-vig)*.8; img=put(img,'cap4',540,300,q-.25); img=put(img,'bub4',540,1450,q-4.1,3*math.sin(t*2)); return img
def sc_e(t):
    q=t-T['e']; e=ss(-.3,4.2,q); z=1.12-.05*e; dx=16-32*e
    X,Y=378+dx*.55+U/(1+(z-1)*.8),672+V/(1+(z-1)*.8); sk=samp(L['e_sky'],X,Y); X1=X-sk*(9*q)-sk*2*np.sin(Y*.02+t)
    img=samp(L['e_bg'],X1,Y); gl=.5+.5*math.sin(q*.9); img+=(np.exp(-(((X-560)/330)**2+((Y-600)/200)**2)))[...,None]*np.array([18,52,70],'f4')*(.45+.4*gl)
    for i in range(5): # birds
        x=330+i*31+q*38+9*math.sin(i*4.); y=390-i*13-q*9+7*math.sin(i*2.3); fl=5*math.sin(q*13+i*1.3)
        p=np.array([[-9,-fl],[-3,0],[0,1.5],[3,0],[9,-fl]])*(.75+.07*i); o=np.stack([(p[:,0]+x-378-dx*.55)*(1+(z-1)*.8)*K+OW/2,(p[:,1]+y-672)*(1+(z-1)*.8)*K+OH/2],1); im8=np.zeros((OH,OW),'u1'); cv2.polylines(im8,[(o*8).astype(int)],False,235,3,cv2.LINE_AA,3); img=img*(1-im8[...,None]/255*.8)+np.array([70,58,60],'f4')*im8[...,None]/255*.8
    X2,Y2=378-dx*.35+U/z,672+V/z; b=math.sin(2*math.pi*q/3.4); Y2=Y2+1.6*b*g2(X2,Y2,290,860,170,130); X2=X2-1.6*math.sin(q*1.1)*g2(X2,Y2,315,590,90,95)*np.clip((760-Y2)/80,0,1)
    bl=math.exp(-((q-.9)/.065)**2)+math.exp(-((q-2.9)/.065)**2)
    for ex,ey,sx in ((318,594,12),(374,599,9)): Y2=Y2-bl*6*g2(X2,Y2,ex,ey-1,sx,5)
    m=g2(X2,Y2,430,890,20,30); u=(925-Y2).clip(0,80)/80; X2=X2+m*u*(5*np.sin(Y2*.09+t*4)+2*np.sin(Y2*.17+t*6))
    a=samp(L['e_fg'],X2,Y2)[...,None]/255; f=samp(L['e_im'],X2,Y2)
    # steam above the mug is part of the background, except over the body
    img=img*(1-a)+f*a; img*=1-(1-vig)*.4
    for i,(n,y,tt) in enumerate((('f1',330,.5),('f2alt' if ALT else 'f2',482,1.25),('f3',634,2.))):
        w=C[n].shape[1]; img=put(img,n,1000+30-w/2+260*math.exp(-9*max(0,q-tt)),y,q-tt)
    return img
RF=np.random.RandomState(9); DR=[(RF.uniform(-20,790),RF.rand(),RF.uniform(520,900),RF.uniform(22,55),RF.uniform(.12,.4)) for _ in range(60)]
SPK=[(RF.uniform(0,756),RF.rand(),RF.uniform(.12,.3),RF.uniform(1.2,2.6),RF.rand()*6) for _ in range(46)]
def sc_f(t):
    q=t-T['f']; z=1.10-.07*ss(0,4,q); X,Y=378+U/z,740+(V-68*1)/z; X=X.astype('f4');Y=Y.astype('f4'); img=samp(L['f_im'],X,Y)
    an=np.arctan2(X-378,1180-Y); rays=(.5+.5*np.sin(an*17+t*.5))*(.5+.5*np.sin(an*7-t*.35)); d=np.hypot(X-378,Y-1200); img+=(rays*np.exp(-d/250)*np.clip((1235-Y)/60,0,1)*72*ss(.1,1.2,q))[...,None]*np.array([.42,.72,1],'f4')
    c=np.zeros((OH,OW),'u1')
    for x,p,v,l,a in DR:
        y=(p*1300+v*t)%1300-60; xx=x-y*.13; cv2.line(c,(int((xx-U[0,0]*0)*K*8),int(y*K*8)),(int((xx-l*.13)*K*8),int((y+l)*K*8)),int(255*a),2,cv2.LINE_AA,3)
    img+=(255-img)*c[...,None].astype('f4')/255*.45
    o=np.zeros((OH//2,OW//2),'f4')
    for x,p,v,s,ph in SPK:
        pr=(p+v*q)%1; xx=(x+14*math.sin(t+ph))*K/2; yy=(1340-520*pr)*K/2; cv2.circle(o,(int(xx*8),int(yy*8)),int(s*8),math.sin(math.pi*pr)*(.6+.4*math.sin(t*4+ph)),-1,cv2.LINE_AA,3)
    o=cv2.resize(o+cv2.GaussianBlur(o,(0,0),5)*2.2,(OW,OH)); img+=o[...,None]*np.array([90,175,255],'f4')
    g=ss(0,.5,q)*(1+.08*math.sin(t*2.4)); img+=(np.exp(-((U/170)**2+((V+300)/125)**2))*g*92)[...,None]*np.array([1,.55,.72],'f4')
    img=put(img,'mark',540,500,q-.15); img=put(img,'word',540,735,q-.35); img=put(img,'h1',540,965,q-.75); img=put(img,'h2',540,1115,q-1.05,z=1+.02*math.sin(t*3))
    if q>1.5: img=put(img,'pill',540,1322,q-1.5,z=1+.03*max(0,math.sin((q-1.9)*4.2)))
    return put(img,'bot',540,1455,q-1.9)
def mix(a,b,p,flash,col=(255,255,255)):
    m=a*(1-p)+b*p; k=math.sin(math.pi*p)*flash; return m*(1-k)+np.array(col,'f4')*k
def reel(i):
    t=i/FPS
    if t<T['c']-.12: return frame(i)
    if t<T['c']+.22: # violet flash
        p=ss(T['c']-.12,T['c']+.22,t); return np.clip(mix(frame(min(i,239)).astype('f4') if p<.5 else 0*vig+0.,sc_c(max(t,8.)) if p>=.5 else 0*vig+0.,float(p>=.5),0)*(1-.85*math.sin(math.pi*p))+np.array([255,205,232],'f4')*.85*math.sin(math.pi*p),0,255).astype('u1')
    f=[('c',sc_c),('d',sc_d),('e',sc_e),('f',sc_f)]; k=max(j for j,(n,_) in enumerate(f) if t>=T[n]-(1e-6)); img=f[k][1](t)
    if k<3:
        n,g=f[k+1]; w,fl,col={'d':(.16,.55,(255,215,240)),'e':(.24,.9,(205,238,255)),'f':(.22,.0,(0,0,0))}[n]
        if t>T[n]-w: p=ss(T[n]-w,T[n]+w,t); img=mix(img,g(T[n]) if fl==0 else img,p if fl==0 else 0,0); kk=math.sin(math.pi*p)*fl; img=img*(1-kk)+np.array(col,'f4')*kk
    n=f[k][0]
    if n!='c':
        w,fl,col={'d':(.16,.55,(255,215,240)),'e':(.24,.9,(205,238,255)),'f':(.22,.0,(0,0,0))}[n]
        if t<T[n]+w:
            p=ss(T[n]-w,T[n]+w,t); kk=math.sin(math.pi*p)*fl
            if fl==0: img=f[k-1][1](t)*(1-p)+img*p
            else: img=img*(1-kk)+np.array(col,'f4')*kk
    return np.clip(img,0,255).astype('u1')
if __name__=='__main__':
    if sys.argv[1]=='s':
        for i in map(int,sys.argv[2:]): cv2.imwrite(f'r{i:03d}.jpg',reel(i))
    else:
        n,m=int(sys.argv[1]),int(sys.argv[2]); a,b=(int(sys.argv[3]),int(sys.argv[4])) if len(sys.argv)>4 else (0,N); o=sys.argv[5] if len(sys.argv)>5 else 'g'; os.makedirs(o,exist_ok=True)
        for i in range(a+n,b,m): cv2.imwrite(f'{o}/{i:04d}.jpg',reel(i),[1,95])
