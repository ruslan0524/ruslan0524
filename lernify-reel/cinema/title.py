# Black title card with a punch-in word, e.g. "NEMIS TILI."
import subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np
W,H,FPS=1080,1920,30
text,out,dur=sys.argv[1],sys.argv[2],float(sys.argv[3])
FX='/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
GOLD=(244,196,84)
p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-crf','15','-pix_fmt','yuv420p',out],stdin=subprocess.PIPE)
f=ImageFont.truetype(FX,150)
base=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(base)
tw=d.textlength(text,font=f); d.text(((W-tw)/2,H/2-95),text,font=f,fill=(255,255,255))
# gold underline
d.rounded_rectangle(((W-tw)/2,H/2+90,(W+tw)/2,H/2+104),7,fill=GOLD)
glow=base.filter(ImageFilter.GaussianBlur(30))
rng=np.random.default_rng(2)
n=int(dur*FPS)
for i in range(n):
    t=i/FPS
    s=1.25-0.25*min(1,t/0.12)+0.03*t      # punch-in then slow creep
    a=min(1,t/0.06)
    fr=Image.new('RGB',(W,H),(6,4,12))
    for layer,al in ((glow,0.6*a),(base,a)):
        L=layer.resize((int(W*s),int(H*s)),Image.BILINEAR).crop((int((W*s-W)/2),int((H*s-H)/2),int((W*s-W)/2)+W,int((H*s-H)/2)+H))
        if al<1: L.putalpha(L.getchannel('A').point(lambda v:int(v*al)))
        fr.paste(L,(0,0),L)
    arr=np.asarray(fr).astype(np.int16)+rng.normal(0,4,(H,W,1)).astype(np.int16)
    p.stdin.write(np.clip(arr,0,255).astype(np.uint8).tobytes())
p.stdin.close(); p.wait()
