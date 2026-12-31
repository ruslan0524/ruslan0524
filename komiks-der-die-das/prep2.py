import cv2,numpy as np
S=1.6;W,H=756,1344; yy,xx=np.mgrid[0:H,0:W].astype('f4'); up=lambda im:cv2.resize(im,None,fx=S,fy=S,interpolation=cv2.INTER_LANCZOS4); out={}
def panes(ps):
    m=np.zeros((H,W),'u1')
    for p in ps: cv2.fillPoly(m,[np.array(p)],255)
    return m
def blobs(m,a,cl): 
    m=cv2.morphologyEx(m.astype('u1'),cv2.MORPH_OPEN,np.ones((5,5))); n,l,s,_=cv2.connectedComponentsWithStats(m); k=np.isin(l,[i for i in range(1,n) if s[i,4]>a]).astype('u1'); return cv2.morphologyEx(k,cv2.MORPH_CLOSE,np.ones((cl,cl)))
for k in 'ce':
    im=cv2.imread(k+'.jpg'); fg=cv2.imread(k+'_fg.png',0)
    if k=='c': fg[:,534:]=0; fg[(yy<830)&(xx>500)]=0
    b=(fg>128).astype('u1'); hole=cv2.dilate(b,np.ones((9,9))); small=cv2.inpaint(im,hole-cv2.erode(b,np.ones((41,41)))|hole,3,cv2.INPAINT_TELEA); bg=im.copy(); bg[hole>0]=small[hole>0]
    if k=='c': lo=np.clip((yy-895)/12,0,1)[...,None]; bg=(bg*(1-lo)+im*lo).astype('u1')
    out[k+'_bg']=up(bg); out[k+'_im']=up(im); out[k+'_fg']=up(cv2.GaussianBlur(np.clip((fg.astype('f4')-60)*1.6,0,255),(0,0),.8)).clip(0,255)
for k,ps in (('c',[[[314,0],[756,0],[756,352],[312,366]],[[304,404],[756,396],[756,742],[302,748]]]),('d',[[[518,0],[756,0],[756,350],[516,358]],[[506,402],[756,394],[756,748],[560,752],[506,700]]])):
    g=cv2.imread(k+'.jpg').astype('f4'); m=panes(ps); keep=blobs(g[...,2]-g[...,0]>18,1500,25); m[cv2.dilate(keep,np.ones((9,9)))>0]=0
    if k=='d':
        v=((g[...,2]-g[...,1]>14)&(g[...,0]-g[...,1]>22)); m[cv2.dilate(v.astype('u1'),np.ones((5,5)))>0]=0; m[(yy>650)&(xx<575)]=0
        a=cv2.GaussianBlur((v&((xx<330)|(xx>505))&(yy>440)&(yy<730)&(xx>235)&(xx<625)).astype('f4'),(0,0),1.6); out['d_arc']=up(a); out['d_im']=up(g.clip(0,255).astype('u1'))
        L=g.min(2)>178; n,l=cv2.connectedComponents(L.astype('u1')); s=(l==l[700,413]).astype('u1'); c=max(cv2.findContours(s,0,1)[0],key=cv2.contourArea); sm=cv2.drawContours(np.zeros_like(s),[c],-1,255,-1)
        big=cv2.resize(cv2.dilate(sm,np.ones((3,3))),None,fx=4,fy=4,interpolation=cv2.INTER_CUBIC); big=cv2.GaussianBlur(big,(0,0),5); out['d_scr']=np.clip((big.astype('f4')-128)*4+128,0,255).astype('u1')
    out[k+'_gl']=up(cv2.GaussianBlur(m,(0,0),1.5).astype('f4')).clip(0,255); out[k+'_warm']=up(np.clip(cv2.GaussianBlur(np.clip(g[...,2]-g[...,0],0,255),(0,0),25)/90,0,1))
out['f_im']=up(cv2.imread('f.jpg'))
e=np.zeros((H,W),'u1'); cv2.fillPoly(e,[np.array([[246,130],[640,5],[756,0],[756,640],[246,640]])],1); fgm=cv2.imread('e_fg.png',0)>60
out['e_sky']=up(np.clip(cv2.distanceTransform(e,cv2.DIST_L2,5)/70,0,1).astype('f4'))
np.savez('L2.npz',**{k:v.astype('f4') if v.dtype!=np.uint8 else v for k,v in out.items()})
