import cv2,numpy as np
S=1.6; W,H=756,1344
def up(im): return cv2.resize(im,None,fx=S,fy=S,interpolation=cv2.INTER_LANCZOS4)
yy,xx=np.mgrid[0:H,0:W].astype('f4')
out={}
for k in 'ab':
    im=cv2.imread(k+'.jpg'); fg=cv2.imread(k+'_fg.png',0)
    if k=='a': fg[:, 520:]=0; fg[(yy<830)&(xx>500)]=0
    if k=='a': # forearm, hand and pen; the desk around them lies at the same depth
        q=np.zeros((H,W),'u1'); cv2.fillPoly(q,[np.array([[215,912],[400,900],[545,905],[545,1035],[380,1050],[215,1020]])],255); fg=np.maximum(fg,cv2.GaussianBlur(q,(0,0),4))
    # the figure plus lost bits of the sleeve edge
    fgb=(fg>128).astype('u1')
    if k=='b':
        g=im.astype('f4'); zone=np.zeros((H,W),'u1'); cv2.fillPoly(zone,[np.array([[25,280],[560,265],[640,470],[640,560],[560,640],[230,700],[25,690]])],1)
        zone[(yy>530)&(xx>545)]=0
        # strokes, letters and their glow: brighter or more coloured than the wall
        L=g.mean(2); pil=(xx>478)&(xx<528)
        core=((L>105)|(g[...,2]-g[...,0]>5)|(g[...,0]-g[...,1]>42))&(zone>0)
        core&=~(pil&(L<150)&(g[...,0]-g[...,1]<42)&(g[...,2]-g[...,0]<5))
        soft=((L-cv2.GaussianBlur(L,(0,0),14)>16)&(zone>0)&~pil)
        n_,l_,s_,_=cv2.connectedComponentsWithStats((core|soft).astype('u1')); m=np.isin(l_,[q for q in range(1,n_) if s_[q,4]>12]).astype('u1')
        m=cv2.dilate(m,cv2.getStructuringElement(2,(15,15))); m[fgb>0]=0
        ok=((m==0)&(cv2.dilate(fgb,np.ones((5,5)))==0)).astype('f4')
        num=0;den=0
        for sg,wt in ((8,1.),(20,.02),(50,.0004)):
            num=num+wt*cv2.GaussianBlur(g*ok[...,None],(0,0),sigmaX=sg*.6,sigmaY=sg); den=den+wt*cv2.GaussianBlur(ok,(0,0),sigmaX=sg*.6,sigmaY=sg)
        num2=cv2.GaussianBlur(g*ok[...,None],(0,0),sigmaX=2.5,sigmaY=45)+.02*num; den2=cv2.GaussianBlur(ok,(0,0),sigmaX=2.5,sigmaY=45)+.02*den
        low=num/(den[...,None]+1e-6)
        v=np.clip((xx-440)/20,0,1)*np.clip((582-xx)/6,0,1); low=low*(1-v[...,None])+num2/(den2[...,None]+1e-6)*v[...,None]
        band=g[60:262]; n=len(band); hi=band-cv2.GaussianBlur(band,(0,0),sigmaX=5,sigmaY=12); hi=np.where((xx[:n]<560)[...,None],hi,hi*0)
        idx=np.arange(H)%(2*n); hi=hi[np.where(idx<n,idx,2*n-1-idx)]
        al=np.clip(cv2.GaussianBlur(m.astype('f4'),(0,0),3)*1.6-.3,0,1)[...,None]
        clean=np.clip(g*(1-al)+(low+hi)*al,0,255).astype('u1')
        clean[fgb>0]=im[fgb>0]
        im2=clean
    else:
        st=np.zeros((H,W),'u1'); cv2.fillPoly(st,[np.array([[548,740],[618,740],[618,856],[556,856]])],255)
        bright=(im.min(2)>70)&(st>0)&(yy<853); mm=cv2.dilate(bright.astype('u1'),np.ones((5,5)))
        im2=im.copy()
        steam=np.clip(im.astype('f4')-im2,0,255)*(cv2.GaussianBlur(st,(0,0),4)[...,None]/255.); out['steam']=up(steam)
    hole=cv2.dilate(fgb,np.ones((9,9))); desk=hole.copy()
    bg=cv2.inpaint(im2,hole,4,cv2.INPAINT_TELEA) if 0 else im2.copy()
    # only a rim of the figure is ever uncovered
    rim=hole-cv2.erode(fgb,np.ones((41,41))); small=cv2.inpaint(im2,rim|hole,3,cv2.INPAINT_TELEA); bg[hole>0]=small[hole>0]; lo=np.clip((yy-895)/12,0,1)[...,None]; bg=(bg*(1-lo)+im2*lo).astype('u1')
    panes={'a':[[[314,0],[756,0],[756,352],[312,366]],[[304,404],[756,396],[756,742],[302,748]]],'b':[[[586,0],[756,0],[756,340],[584,365]],[[578,402],[756,392],[756,770],[574,762]]]}[k]
    gl=np.zeros((H,W),'u1')
    for p in panes: cv2.fillPoly(gl,[np.array(p)],255)
    g=im.astype('f4'); warm=((g[...,2]-g[...,0]>18)).astype('u1'); warm=cv2.morphologyEx(warm,cv2.MORPH_OPEN,np.ones((7,7))); 
    n,l,s,_=cv2.connectedComponentsWithStats(warm); keep=np.isin(l,[i for i in range(1,n) if s[i,4]>1500]).astype('u1'); keep=cv2.morphologyEx(keep,cv2.MORPH_CLOSE,np.ones((25,25)))
    gl[cv2.dilate(keep,np.ones((9,9)))>0]=0; gl=cv2.GaussianBlur(gl,(0,0),1.5)
    out[k+'_gf']=up(cv2.GaussianBlur(gl.astype('f4'),(0,0),16))
    out[k+'_bg']=up(bg); out[k+'_im']=up(im2); out[k+'_fg']=up(cv2.GaussianBlur(np.clip((fg.astype('f4')-60)*1.6,0,255),(0,0),.8)).clip(0,255); out[k+'_gl']=up(gl.astype('f4')).clip(0,255)
    w=np.clip(cv2.GaussianBlur(np.clip(g[...,2]-g[...,0],0,255),(0,0),25)/90,0,1); out[k+'_warm']=up(w)
    cv2.imwrite(k+'_chk.jpg',np.hstack([im2,bg,cv2.merge([gl]*3)]))
np.savez('L.npz',**{k:v.astype('f4') if v.dtype!=np.uint8 else v for k,v in out.items()})
a=cv2.imread('a_chk.jpg');b=cv2.imread('b_chk.jpg');cv2.imwrite('chk.jpg',cv2.resize(np.hstack([a,b]),None,fx=.5,fy=.5,interpolation=3))
