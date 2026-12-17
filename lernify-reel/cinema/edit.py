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
def sub_layer(text,a):
    lay=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(lay)
    lines=text.split('\n'); lh=76; y0=1460-len(lines)*lh/2
    for i,l in enumerate(lines):
        d.text((W/2,y0+i*lh),l,font=f,fill=(0,0,0,int(200*a)),anchor='mm',stroke_width=6,stroke_fill=(0,0,0,int(160*a)))
    sh=lay.filter(ImageFilter.GaussianBlur(8)); d2=ImageDraw.Draw(sh)
    for i,l in enumerate(lines):
        d2.text((W/2,y0+i*lh),l,font=f,fill=(255,255,255,int(255*a)),anchor='mm')
    return sh
cache={}
p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-crf','15','-pix_fmt','yuv420p',sys.argv[2]],stdin=subprocess.PIPE)
T=0.0; fi=0
for seg in E['cuts']:
    for fr in frames(seg['src'],seg['in'],seg['out']):
        t=fi/FPS; img=Image.fromarray(fr)
        for s in E.get('subs',[]):
            if s['t0']<=t<=s['t1']:
                a=min(1,(t-s['t0'])/0.15,(s['t1']-t)/0.15)
                key=(s['text'],round(a,2))
                if key not in cache: cache[key]=sub_layer(s['text'],a)
                img.paste(cache[key],(0,0),cache[key])
        p.stdin.write(np.asarray(img.convert('RGB')).tobytes()); fi+=1
p.stdin.close(); p.wait(); print('frames',fi,'dur',fi/FPS)
