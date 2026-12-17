# v3: cold-open hook, talking-head clips, split-screen scene 4 (both ambassadors in one frame).
import sys, math, subprocess, numpy as np, json
from PIL import Image, ImageDraw, ImageFilter
import render as R
W,H,FPS=R.W,R.H,R.FPS
C='assets/clips/'
ease,clamp=R.ease,R.clamp
def dur(f): return float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f]))
D={n:dur(C+n+'.mp4') for n in ['m1','f1','m2','f2']}
R.PHD=8.0; HOOK=1.6; PH=8.0; END=5.0; TAIL=0.3
T=[]; t=0
T.append(('hook',t,t+HOOK)); t+=HOOK
for n in ['m1','f1']: T.append((n,t,t+D[n]+TAIL)); t+=D[n]+TAIL
T.append(('phone',t,t+PH)); t+=PH
S0=t; T.append(('split',t,t+D['m2']+D['f2']+TAIL*2)); t+=D['m2']+D['f2']+TAIL*2
T.append(('end',t,t+END)); t+=END
TOTAL=t
json.dump({'timeline':T,'total':TOTAL,'split':{'m2':[S0,S0+D['m2']],'f2':[S0+D['m2']+TAIL,S0+D['m2']+TAIL+D['f2']]}},open('out/timeline3.json','w'))
def load(n):
    raw=subprocess.check_output(['ffmpeg','-loglevel','error','-i',C+n+'.mp4','-vf',f'scale={W}:{H}:flags=lanczos','-f','rawvideo','-pix_fmt','rgb24','-'])
    return np.frombuffer(raw,np.uint8).reshape(-1,H,W,3)
V={n:load(n) for n in ['m1','f1','m2','f2']}
def vf(n,lt): a=V[n]; return Image.fromarray(a[min(len(a)-1,max(0,int(lt*FPS)))])
# ---------- hook ----------
SCRS=['bosh','grammatika','yutuqlar']
def card(k,rot,sc):
    s=R.scr[k]; sw,sh=600,1180
    im=s.resize((sw,int(sw*s.height/s.width)),Image.LANCZOS).crop((0,0,sw,sh))
    m=Image.new('L',(sw,sh),0); ImageDraw.Draw(m).rounded_rectangle((0,0,sw,sh),radius=60,fill=255)
    lay=Image.new('RGBA',(sw+44,sh+44),(0,0,0,0)); d=ImageDraw.Draw(lay)
    d.rounded_rectangle((0,0,sw+43,sh+43),radius=80,fill=(12,8,30,255),outline=(170,140,255,255),width=3)
    lay.paste(im,(22,22),m)
    lay=lay.rotate(rot,expand=True,resample=Image.BICUBIC)
    return lay.resize((int(lay.width*sc),int(lay.height*sc)),Image.LANCZOS)
CARDS=[card(k,r,1.0) for k,r in zip(SCRS,[-7,6,-5])]
WORDS=[('Nemis tilini',0.0),('hali ham',0.45),('boshlamadingizmi?',0.9)]
def hook(lt):
    im=R.BG.copy().convert('RGBA')
    for g in R.GL: im.alpha_composite(g)
    i=min(2,int(lt/0.55)); q=(lt-i*0.55)/0.55
    c=CARDS[i]; sc=1.0+0.10*q
    c=c.resize((int(c.width*sc),int(c.height*sc)),Image.LANCZOS)
    p=ease(q/0.35); x=(W-c.width)//2+int((1-p)*(160 if i%2==0 else -160)); y=250+int((1-ease(q/0.5))*60)
    sh=Image.new('RGBA',(W,H),(0,0,0,0)); ImageDraw.Draw(sh).rectangle((x,y+40,x+c.width,y+c.height+40),fill=(0,0,0,120)); im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(40)))
    im.alpha_composite(c,(max(0,x),y)) if x>=0 else im.paste(c,(x,y),c)
    lay=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(lay)
    for txt,t0 in WORDS:
        if lt<t0: continue
        pass
    # stacked kinetic text, each word pops in and stays
    ys=[1230,1370,1520]; sizes=[96,96,86]
    for (txt,t0),yy,sz in zip(WORDS,ys,sizes):
        if lt<t0: continue
        pq=ease((lt-t0)/0.22); f=R.font(R.FX,int(sz*(0.8+0.2*pq)))
        tw=d.textlength(txt,font=f)
        d.rounded_rectangle((W/2-tw/2-36,yy-64,W/2+tw/2+36,yy+64),radius=36,fill=(30,12,80,int(225*pq)))
        col=(255,214,102,int(255*pq)) if t0==0.9 else (255,255,255,int(255*pq))
        d.text((W/2,yy+(1-pq)*30),txt,font=f,fill=col,anchor='mm')
    im.alpha_composite(lay); return im.convert('RGB')
# ---------- split ----------
PORT={'m':Image.open('assets/male_portrait.png').convert('RGB').resize((W,H),Image.LANCZOS),'f':Image.open('assets/female_portrait.png').convert('RGB').resize((W,H),Image.LANCZOS)}
Y0=100; PH2=H//2
def panel(src,zoom):
    z=1+0.05*zoom; w=W/z; h=PH2/z; cx=W/2; cy=Y0+PH2/2
    return src.resize((W,PH2),Image.LANCZOS,box=(cx-w/2,cy-h/2,cx+w/2,cy+h/2))
def split(lt,gt):
    tl=json.load(open('out/timeline3.json'))['split']
    ma,mb=tl['m2']; fa,fb=tl['f2']
    mact=ma<=gt<mb; fact=fa<=gt<fb
    zm=clamp(lt/(TOTAL))  # slow push
    zz=clamp(lt/4.5)
    top=vf('m2',gt-ma) if mact else (vf('m2',D['m2']) if gt>=mb else PORT['m'])
    bot=vf('f2',gt-fa) if fact else PORT['f']
    # when listening/after speaking use the neutral portrait (no frozen mid-word frames)
    if not mact: top=PORT['m']
    a=panel(top,zz); b=panel(bot,zz)
    if not mact: a=Image.eval(a,lambda v:int(v*0.62))
    if not fact: b=Image.eval(b,lambda v:int(v*0.62))
    im=R.BG.copy(); im.paste(a,(0,0)); im.paste(b,(0,PH2))
    d=ImageDraw.Draw(im); d.rectangle((0,PH2-5,W,PH2+5),fill=(170,140,255))
    return im
def scene(i,gt):
    n,a,b=T[i]; lt=gt-a
    if n=='hook': return hook(lt)
    if n in ('m1','f1'): return R.shade(vf(n,lt))
    if n=='phone': return R.phone(lt)
    if n=='split': return split(lt,gt)
    return R.endcard(lt)
def frame(gt):
    for i,(n,a,b) in enumerate(T):
        if a<=gt<b:
            fr=scene(i,gt)
            if i+1<len(T) and b-gt<0.18 and T[i+1][0]!='hook': fr=Image.blend(fr,scene(i+1,T[i+1][1]),1-(b-gt)/0.18)
            return fr
    return scene(len(T)-1,TOTAL-0.01)
def at(n): return [x for x in T if x[0]==n][0]
def overlay(fr,gt):
    fr=fr.convert('RGBA'); tl=json.load(open('out/timeline3.json'))['split']
    m1,f1=at('m1'),at('f1')
    R.headline(fr,'DEUTSCH LERNEN?',gt,m1[1]+0.9,m1[2])
    R.sub(fr,'Nemis tilini oʻrganishni\nxohlaysizmi?',gt,m1[1]+0.05,m1[2]-0.1)
    R.sub(fr,'Unda Lernify bilan tanishing!',gt,f1[1]+0.05,f1[2]-0.1)
    ma,mb=tl['m2'];fa,fb=tl['f2']
    R.sub(fr,'Boshlash uchun eng yaxshi\nvaqt — hozir!',gt,ma+0.05,mb+0.2,y=770,size=50)
    R.sub(fr,'Lernify bilan nemis tilini\noʻrganing!',gt,fa+0.05,fb+0.25,y=770,size=50)
    return fr.convert('RGB')
if __name__=='__main__':
    if sys.argv[1]=='stills':
        for g in map(float,sys.argv[2:]): overlay(frame(g),g).save(f'out/still3_{g}.png')
    else:
        p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-preset','slow','-crf','15','-pix_fmt','yuv420p','out/video3_silent.mp4'],stdin=subprocess.PIPE)
        for k in range(int(TOTAL*FPS)): p.stdin.write(overlay(frame(k/FPS),k/FPS).tobytes())
        p.stdin.close(); p.wait()
