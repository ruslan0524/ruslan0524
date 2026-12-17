# Job-ad shot: slow push-in toward the highlighted "Deutschkenntnisse: B1" line with a rack focus.
import subprocess, sys
from PIL import Image, ImageFilter, ImageEnhance
import numpy as np
W,H,FPS=1080,1920,30
src=Image.open(sys.argv[1]).convert('RGB')
dur=float(sys.argv[3]) if len(sys.argv)>3 else 3.0
# focus target (fraction of source) – the highlighted line
fx,fy=float(sys.argv[4]) if len(sys.argv)>4 else 0.66, float(sys.argv[5]) if len(sys.argv)>5 else 0.60
sw,sh=src.size
big=src.resize((W*2,int(W*2*sh/sw)),Image.LANCZOS)
bw,bh=big.size
blur=big.filter(ImageFilter.GaussianBlur(14))
p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-crf','15','-pix_fmt','yuv420p',sys.argv[2]],stdin=subprocess.PIPE)
n=int(dur*FPS)
rng=np.random.default_rng(1)
for i in range(n):
    t=i/(n-1); e=t*t*(3-2*t)
    z=1.0+0.45*e                       # zoom factor
    cw,ch=bw/z/ (bw/W), bh/z/(bw/W)
    cw=W*2/z; ch=cw*H/W
    cx=(0.5+(fx-0.5)*e)*bw; cy=(0.5+(fy-0.5)*e)*bh
    box=(cx-cw/2,cy-ch/2,cx+cw/2,cy+ch/2)
    a=big.crop(tuple(int(v) for v in box)).resize((W,H),Image.BILINEAR)
    b=blur.crop(tuple(int(v) for v in box)).resize((W,H),Image.BILINEAR)
    focus=min(1,max(0,(t-0.15)/0.5))   # rack focus in
    f=Image.blend(b,a,focus)
    f=ImageEnhance.Brightness(f).enhance(0.55+0.45*min(1,t*3))
    arr=np.asarray(f).astype(np.int16)+rng.normal(0,5,(H,W,1)).astype(np.int16)
    p.stdin.write(np.clip(arr,0,255).astype(np.uint8).tobytes())
p.stdin.close(); p.wait()
