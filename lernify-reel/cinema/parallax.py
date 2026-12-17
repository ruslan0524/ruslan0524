# 2.5D parallax shot from a still: subject cut out with rembg moves on its own layer in front of the
# background (differential zoom + drift), with drifting light dust and a soft light flicker.
# usage: python3 parallax.py still.png out.mp4 dur [pan] [model]
import subprocess, sys, numpy as np
from PIL import Image, ImageFilter, ImageDraw
from rembg import remove, new_session
W,H,FPS=1080,1920,30
src=Image.open(sys.argv[1]).convert('RGB'); out=sys.argv[2]; dur=float(sys.argv[3])
pan=float(sys.argv[4]) if len(sys.argv)>4 else 0.0
model=sys.argv[5] if len(sys.argv)>5 else 'u2net_human_seg'
S=2
src=src.resize((W*S,int(W*S*src.height/src.width)),Image.LANCZOS)
mask=remove(src,session=new_session(model),only_mask=True).filter(ImageFilter.GaussianBlur(2))
fg=src.copy(); fg.putalpha(mask)
# background: blur subject area slightly so small reveals look natural
bg=Image.composite(src.filter(ImageFilter.GaussianBlur(18)),src,mask.filter(ImageFilter.MaxFilter(31)).filter(ImageFilter.GaussianBlur(20)))
bw,bh=src.size
m=np.asarray(mask,np.float32); ys,xs=np.nonzero(m>128)
cx0,cy0=(xs.mean(),ys.mean()) if len(xs) else (bw/2,bh/2)
rng=np.random.default_rng(3)
P=rng.random((70,4))  # x,y,size,speed
p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-crf','18','-pix_fmt','yuv420p',out],stdin=subprocess.PIPE)
n=int(dur*FPS)
def view(img,z,cx,cy,mode):
    cw=bw/z; ch=cw*H/W
    return img.resize((W,H),mode,box=(cx-cw/2,cy-ch/2,cx+cw/2,cy+ch/2))
for i in range(n):
    t=i/max(1,n-1); e=t*t*(3-2*t)
    zb=1.04+0.05*e; zf=1.04+0.10*e
    cxb=bw/2+pan*bw*e; cyb=bh/2
    # foreground zooms toward its own centre a bit faster -> depth separation
    cxf=cxb+(cx0-cxb)*0.10*e; cyf=cyb+(cy0-cyb)*0.10*e
    frame=view(bg,zb,cxb,cyb,Image.BICUBIC).convert('RGBA')
    f=view(fg,zf,cxf,cyf,Image.BICUBIC)
    frame.alpha_composite(f)
    # light dust
    d=Image.new('RGBA',(W,H),(0,0,0,0)); dd=ImageDraw.Draw(d)
    for x,y,s,v in P:
        px=(x*W+40*np.sin(i/40+v*6))%W; py=(y*H-i*(0.6+v*1.6))%H; r=1+s*3
        dd.ellipse((px-r,py-r,px+r,py+r),fill=(255,240,210,int(60+80*s)))
    frame.alpha_composite(d.filter(ImageFilter.GaussianBlur(1.2)))
    a=np.asarray(frame.convert('RGB'),np.float32)*(1+0.025*np.sin(i/9)+0.015*np.sin(i/3.7))
    p.stdin.write(np.clip(a,0,255).astype(np.uint8).tobytes())
p.stdin.close(); p.wait()
