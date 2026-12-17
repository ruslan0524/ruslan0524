# Placeholder shot: slow cinematic push-in on a still (used where an AI video clip is not generated yet).
import subprocess, sys
from PIL import Image
W,H,FPS=1080,1920,30
src=Image.open(sys.argv[1]).convert('RGB'); out=sys.argv[2]; dur=float(sys.argv[3])
dx=float(sys.argv[4]) if len(sys.argv)>4 else 0.0
s=src.resize((W*2,int(W*2*src.height/src.width)),Image.LANCZOS); bw,bh=s.size
p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-crf','18','-pix_fmt','yuv420p',out],stdin=subprocess.PIPE)
n=int(dur*FPS)
for i in range(n):
    t=i/max(1,n-1); z=1.0+0.10*t
    cw=bw/z; ch=cw*H/W; cx=bw/2+dx*bw*t; cy=bh/2
    p.stdin.write(s.resize((W,H),Image.BICUBIC,box=(cx-cw/2,cy-ch/2,cx+cw/2,cy+ch/2)).tobytes())
p.stdin.close(); p.wait()
