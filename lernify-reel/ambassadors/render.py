import sys, math, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W,H,FPS,DUR=1080,1920,30,25
A='assets/'; R='../assets/'
FB='/usr/share/fonts/opentype/inter/Inter-Bold.otf'; FX='/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'; FM='/usr/share/fonts/opentype/inter/Inter-Medium.otf'
font=lambda p,s: ImageFont.truetype(p,s)
male=Image.open(A+'male.png').convert('RGB'); female=Image.open(A+'female.png').convert('RGB')
logo=Image.open(R+'brand/logo_mark.png').convert('RGBA'); logo=logo.crop(logo.getbbox())
SCR=[('bosh','Bosh sahifa'),('grammatika','Grammatika'),('lugat','Lugʻat va kartochkalar'),('test','Lektionstest'),('yutuqlar','Yutuqlar')]
scr={k:Image.open(R+f'screens4k/{k}.png').convert('RGB') for k,_ in SCR}
PHD=6.0
ease=lambda x: 1-(1-min(1,max(0,x)))**3
clamp=lambda x:min(1,max(0,x))
def grad(c1,c2,c3=None):
    y=np.linspace(0,1,H)[:,None,None]; a=np.array(c1)[None,None,:]; b=np.array(c2)[None,None,:]
    g=a+(b-a)*y; return np.repeat(g,W,1)
BG=Image.fromarray(grad((52,22,120),(20,8,52)).astype('uint8'))
def glow(cx,cy,r,col,al):
    s=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(s); d.ellipse((cx-r,cy-r,cx+r,cy+r),fill=col+(al,)); return s.filter(ImageFilter.GaussianBlur(r/2))
GL=[glow(240,500,420,(140,90,255),110),glow(860,1400,460,(110,60,230),100)]
def push(img,box0,box1,p):
    b=[box0[i]+(box1[i]-box0[i])*p for i in range(4)]
    return img.resize((W,H),Image.LANCZOS,box=tuple(b))
def pushR(img,box0,box1,p,size):
    b=[box0[i]+(box1[i]-box0[i])*p for i in range(4)]
    return img.resize(size,Image.LANCZOS,box=tuple(b))
def shade(im,top=0.0,bot=0.55):
    # darken bottom for subtitle legibility + tiny top vignette
    a=np.zeros((H,1),dtype=np.float32); y=np.linspace(0,1,H)[:,None]
    a=np.clip((y-0.55)/0.45,0,1)*bot+np.clip((0.18-y)/0.18,0,1)*0.35
    arr=np.asarray(im,dtype=np.float32)*(1-a[:,:,None])+np.array([14,6,40],dtype=np.float32)*a[:,:,None]
    return Image.fromarray(arr.astype('uint8'))
def sub(frame,text,t,t0,t1,y=1370,size=54):
    if t<t0 or t>t1: return
    a=clamp((t-t0)/0.18)*clamp((t1-t)/0.18)
    lay=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(lay); f=font(FB,size)
    lines=text.split('\n'); lh=int(size*1.3); bw=max(d.textlength(l,font=f) for l in lines)+80; bh=lh*len(lines)+40
    x0=(W-bw)/2; yy=y+(1-ease((t-t0)/0.25))*18
    d.rounded_rectangle((x0,yy,x0+bw,yy+bh),radius=34,fill=(30,12,80,int(215*a)))
    for i,l in enumerate(lines):
        d.text((W/2,yy+20+i*lh+lh/2),l,font=f,fill=(255,255,255,int(255*a)),anchor='mm')
    frame.alpha_composite(lay) if frame.mode=='RGBA' else frame.paste(lay,(0,0),lay)
def headline(frame,text,t,t0,t1,y=270):
    if t<t0 or t>t1: return
    lay=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(lay); f=font(FX,86)
    out=clamp((t1-t)/0.2)
    tw=d.textlength(text,font=f); x=(W-tw)/2
    pa=clamp((t-t0)/0.3)*out; d.rounded_rectangle((x-44,y-78,x+tw+44,y+78),radius=40,fill=(30,12,80,int(210*pa)))
    for i,ch in enumerate(text):
        p=ease((t-t0-i*0.045)/0.35)
        cw=d.textlength(ch,font=f)
        if ch!=' ':
            d.text((x+cw/2,y+(1-p)*40),ch,font=f,fill=(255,255,255,int(255*p*out)),anchor='mm')
        x+=cw
    g=lay.filter(ImageFilter.GaussianBlur(18)); g=Image.merge('RGBA',(g.split()[0].point(lambda v:150),g.split()[1].point(lambda v:100),g.split()[2].point(lambda v:255),g.split()[3].point(lambda v:v*0.9)))
    frame.paste(g,(0,0),g); frame.paste(lay,(0,0),lay)
def s_male(t):
    f=push(male,(270,0,1008,1312),(335,80,985,1160),t/4.0)
    return shade(f)
def s_female(t):
    f=push(female,(130,0,944,1448),(190,70,890,1260),t/5.0)
    return shade(f)
def phone(t):
    im=BG.copy().convert('RGBA')
    for g in GL: im.alpha_composite(g)
    n=len(SCR); seg=PHD/n; i=min(n-1,int(t/seg)); lt=(t-i*seg)/seg
    sw,sh=600,1308; px,py=(W-sw)//2,262+int(math.sin(t*1.6)*8)
    ph=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(ph)
    sc=1.0+0.02*t/6
    d.rounded_rectangle((px-22,py-22,px+sw+22,py+sh+22),radius=84,fill=(12,8,30,255),outline=(150,120,255,255),width=3)
    sh_=Image.new('RGBA',(W,H),(0,0,0,0)); ImageDraw.Draw(sh_).rounded_rectangle((px-22,py+30,px+sw+22,py+sh+70),radius=84,fill=(0,0,0,150)); sh_=sh_.filter(ImageFilter.GaussianBlur(40))
    im.alpha_composite(sh_); im.alpha_composite(ph)
    def fit(k):
        s=scr[k]; r=s.height/s.width; return s.resize((sw,int(sw*r)),Image.LANCZOS).crop((0,0,sw,sh))
    k=SCR[i][0]
    tin=ease(lt/0.25) if i>0 else 1
    canvas=fit(SCR[i-1][0]) if i>0 else fit(k)
    cur=fit(k)
    if i>0 and tin<1:
        canvas=canvas.copy(); canvas.paste(cur,(int((1-tin)*sw),0))
    else: canvas=cur
    m=Image.new('L',(sw,sh),0); ImageDraw.Draw(m).rounded_rectangle((0,0,sw,sh),radius=64,fill=255)
    im.paste(canvas,(px,py),m)
    # label
    lay=Image.new('RGBA',(W,H),(0,0,0,0)); dd=ImageDraw.Draw(lay); lab=SCR[i][1]; f=font(FB,62)
    la=ease(lt/0.2)*clamp((1-lt)/0.12+0.0)
    dd.text((W/2,160+(1-ease(lt/0.3))*20),lab,font=f,fill=(255,255,255,int(255*max(la,0.0)) if i<n else 255),anchor='mm')
    im.alpha_composite(lay)
    return im.convert('RGB')
def split(t):
    im=BG.copy()
    hh=H//2
    a=pushR(male,(0,150,1199,1216),(60,190,1139,1180),t/6,(W,hh)) if True else None
    b=pushR(female,(0,90,1086,1055),(60,130,1026,1000),t/6,(W,hh))
    im.paste(a,(0,0)); im.paste(b,(0,hh))
    d=ImageDraw.Draw(im); d.rectangle((0,hh-4,W,hh+4),fill=(160,130,255))
    return shade(im,bot=0.0)
def endcard(t):
    im=BG.copy().convert('RGBA')
    for g in GL: im.alpha_composite(g)
    lay=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(lay)
    p=ease(t/0.9); lw=400; lg=logo.resize((lw,int(lw*logo.height/logo.width)),Image.LANCZOS)
    lg=lg.copy(); lg.putalpha(lg.split()[3].point(lambda v:int(v*p)))
    sc=0.92+0.08*p; lg=lg.resize((int(lg.width*sc),int(lg.height*sc)),Image.LANCZOS)
    lay.alpha_composite(lg,((W-lg.width)//2,540))
    def line(txt,y,size,font_p,t0,col=(255,255,255)):
        q=ease((t-t0)/0.5)
        if q<=0: return
        f=font(font_p,size); d.text((W/2,y+(1-q)*24),txt,font=f,fill=col+(int(255*q),),anchor='mm')
    line('LERNIFY',1010,96,FX,0.6)
    line('Nemis tilini oʻrganish —',1150,50,FB,1.2,(225,215,255))
    line('yangi bosqichda.',1215,50,FB,1.2,(225,215,255))
    q=ease((t-2.0)/0.5)
    if q>0:
        f=font(FB,48); tw=d.textlength('Bizni kuzatib boring!',font=f)+90
        d.rounded_rectangle((W/2-tw/2,1330+(1-q)*20,W/2+tw/2,1330+(1-q)*20+96),radius=48,fill=(255,255,255,int(255*q)))
        d.text((W/2,1330+48+(1-q)*20),'Bizni kuzatib boring!',font=f,fill=(70,30,170,int(255*q)),anchor='mm')
    im.alpha_composite(lay); return im.convert('RGB')
SC=[(0,4,s_male),(4,9,s_female),(9,15,phone),(15,21,split),(21,25,endcard)]
def frame_at(T):
    for i,(a,b,fn) in enumerate(SC):
        if a<=T<b:
            fr=fn(T-a)
            if i+1<len(SC) and b-T<0.25:
                nxt=SC[i+1][2](0); fr=Image.blend(fr,nxt,1-(b-T)/0.25)
            return fr
    return SC[-1][2](SC[-1][1]-SC[-1][0]-0.01)
def overlay(fr,T):
    fr=fr.convert('RGBA')
    headline(fr,'DEUTSCH LERNEN?',T,1.9,4.0)
    sub(fr,'Nemis tilini oʻrganishni\nxohlaysizmi?',T,0.45,2.75)
    sub(fr,'Unda Lernify bilan tanishing!',T,4.25,6.5)
    sub(fr,'Boshlash uchun eng yaxshi\nvaqt — hozir!',T,15.4,18.15,y=1340)
    sub(fr,'Lernify bilan nemis tilini\noʻrganing!',T,18.55,21.0,y=1340)
    return fr.convert('RGB')
if __name__=='__main__':
    only=[float(x) for x in sys.argv[2:]] if len(sys.argv)>2 else None
    if sys.argv[1]=='stills':
        for T in only: overlay(frame_at(T),T).save(f'out/still_{T}.png')
    else:
        p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-preset','slow','-crf','15','-pix_fmt','yuv420p','out/video_silent.mp4'],stdin=subprocess.PIPE)
        for n in range(DUR*FPS):
            p.stdin.write(overlay(frame_at(n/FPS),n/FPS).tobytes())
        p.stdin.close(); p.wait()
