# Renders the app-screen phone segment and the end card for the cinematic reel, reusing ambassadors/render.py.
# Run from lernify-reel/ambassadors:  python3 ../cinema/gen_local.py
import subprocess, numpy as np, render as R
from PIL import Image
R.SCR=[('grammatika','Grammatika'),('bosh','A1 → B2'),('lugat','Lugʻat va kartochkalar'),('yutuqlar','Yutuqlar')]
R.scr={k:Image.open(R.R+f'screens4k/{k}.png').convert('RGB') for k,_ in R.SCR}
R.PHD=17.6
def write(fn,dur,out):
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-c:v','libx264','-crf','15','-pix_fmt','yuv420p',out],stdin=subprocess.PIPE)
    for i in range(int(dur*30)): p.stdin.write(np.asarray(fn(i/30)).tobytes())
    p.stdin.close(); p.wait()
write(R.phone,R.PHD,'../cinema/out/phone.mp4')
write(R.endcard,5.0,'../cinema/out/endcard.mp4')
