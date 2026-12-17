# Edit-list assembler: cuts clips to 1080x1920@30, burns cinematic subtitles, writes silent video.
# usage: python3 edit.py edl.json out.mp4
import json, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W,H,FPS=1080,1920,30
FB='/usr/share/fonts/opentype/inter/Inter-Bold.otf'
E=json.load(open(sys.argv[1]))
def frames(path,t0,t1):
    cmd=['ffmpeg','-loglevel','error','-ss',str(t0),'-i',path,'-t',str(t1-t0),
         '-vf',f'fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}',
         '-f','rawvideo','-pix_fmt','rgb24','-']
    p=subprocess.Popen(cmd,stdout=subprocess.PIPE); n=W*H*3
    while True:
        b=p.stdout.read(n)
        if len(b)<n: break
        yield np.frombuffer(b,np.uint8).reshape(H,W,3)
f=ImageFont.truetype(FB,58)
def sub_layer(text,a,yc=1460):
    lay=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(lay)
    lines=text.split('\n'); lh=76; y0=yc-len(lines)*lh/2+lh/2
    for i,l in enumerate(lines):
        d.text((W/2,y0+i*lh),l,font=f,fill=(0,0,0,int(200*a)),anchor='mm',stroke_width=6,stroke_fill=(0,0,0,int(160*a)))
    sh=lay.filter(ImageFilter.GaussianBlur(8)); d2=ImageDraw.Draw(sh)
    for i,l in enumerate(lines):
        d2.text((W/2,y0+i*lh),l,font=f,fill=(255,255,255,int(255*a)),anchor='mm')
    return sh
FX='/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
DJ='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
# soft bottom gradient so subtitles stay legible on bright shots
grad=np.zeros((H,W,1),np.float32); yy=np.linspace(0,1,H)[:,None,None]
grad=np.clip((yy-0.62)/0.38,0,1)*0.55
def title_layer(ti,a,t):
    lay=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(lay)
    fnt=ImageFont.truetype(DJ if ti.get('font')=='dejavu' else FX,ti.get('size',96))
    col=tuple(ti.get('color',[255,255,255]))
    p=min(1,(t-ti['t0'])/0.35); p=1-(1-p)**3
    x=ti.get('x',W/2); y=ti.get('y',330)+(1-p)*30
    d.text((x,y),ti['text'],font=fnt,fill=col+(int(255*a),),anchor='mm')
    g=lay.filter(ImageFilter.GaussianBlur(22)); out=Image.new('RGBA',(W,H),(0,0,0,0))
    sh=Image.new('RGBA',(W,H),(0,0,0,0)); ImageDraw.Draw(sh).text((x,y+4),ti['text'],font=fnt,fill=(0,0,0,int(170*a)),anchor='mm')
    out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10))); out.alpha_composite(lay)
    return out
cache={}
p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-crf','17','-pix_fmt','yuv420p',sys.argv[2]],stdin=subprocess.PIPE)
T=0.0; fi=0
for seg in E['cuts']:
    for fr in frames(seg['src'],seg['in'],seg['out']):
        t=fi/FPS
        if seg.get('grad',True): fr=(fr.astype(np.float32)*(1-grad)).astype(np.uint8)
        img=Image.fromarray(fr)
        for ti in E.get('titles',[]):
            if ti['t0']<=t<=ti['t1']:
                a=min(1,(t-ti['t0'])/0.25,(ti['t1']-t)/0.25)
                L=title_layer(ti,a,t); img.paste(L,(0,0),L)
        for s in E.get('subs',[]):
            if s['t0']<=t<=s['t1']:
                a=min(1,(t-s['t0'])/0.15,(s['t1']-t)/0.15)
                key=(s['text'],round(a,2),s.get('y',1460))
                if key not in cache: cache[key]=sub_layer(s['text'],a,s.get('y',1460))
                img.paste(cache[key],(0,0),cache[key])
        p.stdin.write(np.asarray(img.convert('RGB')).tobytes()); fi+=1
p.stdin.close(); p.wait(); print('frames',fi,'dur',fi/FPS)
