# Lip-sync version: real generated talking-head clips (assets/clips/*.mp4) + app screens + end card.
import sys, subprocess, numpy as np, json
from PIL import Image
import render as R
W,H,FPS=R.W,R.H,R.FPS
C='assets/clips/'
def dur(f): return float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f]))
names=['m1','f1','m2','f2']; D={n:dur(C+n+'.mp4') for n in names}
R.PHD=8.0; PH=8.0; END=5.0; TAIL=0.35
# timeline: m1, f1, phone, m2, f2, end
T=[]; t=0
for n in ['m1','f1']: T.append((n,t,t+D[n]+TAIL)); t+=D[n]+TAIL
T.append(('phone',t,t+PH)); t+=PH
for n in ['m2','f2']: T.append((n,t,t+D[n]+TAIL)); t+=D[n]+TAIL
T.append(('end',t,t+END)); t+=END
TOTAL=t; json.dump({'timeline':T,'total':TOTAL},open('out/timeline.json','w'))
def load(n):
    cmd=['ffmpeg','-loglevel','error','-i',C+n+'.mp4','-vf',f'scale={W}:{H}:flags=lanczos','-f','rawvideo','-pix_fmt','rgb24','-']
    raw=subprocess.check_output(cmd); a=np.frombuffer(raw,np.uint8).reshape(-1,H,W,3); return a
V={n:load(n) for n in names}
def clipframe(n,lt):
    a=V[n]; i=min(len(a)-1,int(lt*FPS)); return Image.fromarray(a[i])
def scene(i,gt):
    n,a,b=T[i]; lt=gt-a
    if n in V: return R.shade(clipframe(n,lt))
    if n=='phone': return R.phone(lt)
    return R.endcard(lt)
def frame(gt):
    for i,(n,a,b) in enumerate(T):
        if a<=gt<b:
            fr=scene(i,gt)
            if i+1<len(T) and b-gt<0.2: fr=Image.blend(fr,scene(i+1,T[i+1][1]),1-(b-gt)/0.2)
            return fr
    return scene(len(T)-1,TOTAL-0.01)
def at(n): return [x for x in T if x[0]==n][0]
def overlay(fr,gt):
    fr=fr.convert('RGBA')
    m1,f1,m2,f2=at('m1'),at('f1'),at('m2'),at('f2')
    R.headline(fr,'DEUTSCH LERNEN?',gt,m1[1]+0.9,m1[2])
    R.sub(fr,'Nemis tilini oʻrganishni\nxohlaysizmi?',gt,m1[1]+0.05,m1[2]-0.1)
    R.sub(fr,'Unda Lernify bilan tanishing!',gt,f1[1]+0.05,f1[2]-0.1)
    R.sub(fr,'Boshlash uchun eng yaxshi\nvaqt — hozir!',gt,m2[1]+0.05,m2[2]-0.1,y=1340)
    R.sub(fr,'Lernify bilan nemis tilini\noʻrganing!',gt,f2[1]+0.05,f2[2]-0.1,y=1340)
    return fr.convert('RGB')
if __name__=='__main__':
    if sys.argv[1]=='stills':
        for g in map(float,sys.argv[2:]): overlay(frame(g),g).save(f'out/still2_{g}.png')
    else:
        p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-preset','slow','-crf','15','-pix_fmt','yuv420p','out/video2_silent.mp4'],stdin=subprocess.PIPE)
        for k in range(int(TOTAL*FPS)): p.stdin.write(overlay(frame(k/FPS),k/FPS).tobytes())
        p.stdin.close(); p.wait()
