# Mixes VO (vo_plan.json), music bed with ducking and SFX onto a silent video.
import json, subprocess, sys
vid,out=sys.argv[1],sys.argv[2]
T=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',vid]))
S='../assets/audio/sfx/'
vo=json.load(open('vo_plan.json'))
sfx=[('riser',2.4,0.45),('impact',5.6,1.0)]+[('whoosh_up',t-0.25,0.55) for t in (7.2,15.2,21.2,28.4,35.8,43.0,60.6,67.6)] \
   +[('impact',38.8,0.8),('chime',61.4,0.7),('sparkle',67.9,0.7),('chime_hi',68.5,0.6)]
ins=['-i',vid,'-stream_loop','-1','-i','../assets/audio/music/lernify_theme.wav']
f=[]; n=2
vl=[]
for name,t in vo:
    ins+=['-i',f'assets/vo/{name}.mp3']; ms=int(t*1000)
    f.append(f'[{n}:a]aresample=44100,aformat=channel_layouts=stereo,volume=1.6,adelay={ms}|{ms},apad=whole_dur={T}[v{n}]'); vl.append(f'[v{n}]'); n+=1
f.append(f'{"".join(vl)}amix=inputs={len(vl)}:normalize=0:duration=longest,asplit=2[vo1][vo2]')
sl=[]
for name,t,v in sfx:
    ins+=['-i',S+name+'.wav']; ms=int(max(0,t)*1000)
    f.append(f'[{n}:a]aresample=44100,aformat=channel_layouts=stereo,volume={v},adelay={ms}|{ms},apad=whole_dur={T}[s{n}]'); sl.append(f'[s{n}]'); n+=1
f.append(f'{"".join(sl)}amix=inputs={len(sl)}:normalize=0:duration=longest[sfx]')
# music: dark (low-passed) for the hook/problem, opens up from the reasons section
f.append(f'[1:a]aresample=44100,aformat=channel_layouts=stereo,atrim=0:{T},asplit=2[ma][mb]')
f.append(f'[ma]lowpass=f=800,volume=0.32,afade=t=in:d=1.5,afade=t=out:st=14.6:d=1.0[mdark]')
f.append(f'[mb]volume=0.30,afade=t=in:st=14.8:d=1.2,afade=t=out:st={T-2.5}:d=2.5[mopen]')
f.append('[mdark][mopen]amix=inputs=2:normalize=0[mus]')
f.append('[mus][vo1]sidechaincompress=threshold=0.03:ratio=7:attack=20:release=350[md]')
f.append(f'[md][vo2][sfx]amix=inputs=3:normalize=0:duration=longest,loudnorm=I=-14:TP=-1.5,apad,atrim=0:{T}[a]')
cmd=['ffmpeg','-y','-loglevel','error',*ins,'-filter_complex',';'.join(f),'-map','0:v','-map','[a]','-c:v','copy','-c:a','aac','-b:a','192k','-movflags','+faststart','-t',str(T),out]
subprocess.run(cmd,check=True)
