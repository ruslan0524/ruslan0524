"""FFmpeg mikser: bgm.mp3 + voiceover.mp3 (ixtiyoriy) + SFX -> assets/audio/mix.m4a (40 s).
Musiqa ovozdan ~12 dB past, bir xil ssatda; oxirida loudnorm ~-14 LUFS, true peak <= -1.5 dBTP."""
import json, os, subprocess
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); a = os.path.join(root, 'assets/audio')
if not (os.path.exists(os.path.join(a, 'bgm.mp3')) and os.path.exists(os.path.join(a, 'sfx/ding.wav'))):
    subprocess.run(['python3', os.path.join(root, 'tools/make_audio.py')], check=True)
c = json.load(open(os.path.join(root, 'src/lib/cues.json')))
# (sfx, vaqt, ovoz balandligi)
ev = [('beep', c['countdown']['three'], 0.5), ('beep', c['countdown']['two'], 0.5), ('beep_go', c['countdown']['one'], 0.55),
      ('rocket', c['launch']['ignite'], 0.9)]
ev += [('whoosh', b - 0.45, 0.8) for b in c['transitions']]
ev += [('whoosh', d - 0.35, 0.55) for d in c['dodges']]
ev += [('boing', l - 0.05, 0.8) for l in c['moonLandings']]
ev += [('pop', c['alien']['pop'], 0.9)] + [('chirp', x, 0.7) for x in c['alien']['chirps']]
ev += [('highfive', c['alien']['highfive'], 0.8), ('sparkle', c['alien']['donut'], 0.7)]
ev += [('thud', c['flag']['thud'], 0.9), ('whoosh', c['flag']['flyby'] - 0.2, 0.9), ('ding', c['flag']['ding'], 0.7)]
ins = ['-i', os.path.join(a, 'bgm.mp3')]; fl = []; labels = []
has_vo = os.path.exists(os.path.join(a, 'voiceover.mp3'))
fl.append('[0:a]atrim=0:40,volume=0.2[bg]'); labels.append('[bg]')
idx = 1
if has_vo:
    ins += ['-i', os.path.join(a, 'voiceover.mp3')]; fl.append('[1:a]volume=1.0[vo]'); labels.append('[vo]'); idx = 2
for i, (name, t, g) in enumerate(ev):
    ins += ['-i', os.path.join(a, 'sfx', name + '.wav')]; ms = max(0, int(t * 1000))
    fl.append(f'[{idx + i}:a]volume={g * 0.5:.2f},adelay={ms}|{ms}[e{i}]'); labels.append(f'[e{i}]')
fl.append(''.join(labels) + f'amix=inputs={len(labels)}:duration=longest:normalize=0,atrim=0:40,loudnorm=I=-13:TP=-2.5:LRA=11[o]')
tmp = os.path.join(a, '_p1.wav')
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *ins, '-filter_complex', ';'.join(fl), '-map', '[o]', '-t', '40', '-c:a', 'pcm_s16le', tmp], check=True)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-af', 'loudnorm=I=-13:TP=-2.2:LRA=11', '-ar', '48000', '-c:a', 'aac', '-b:a', '192k', os.path.join(a, 'mix.m4a')], check=True)
os.remove(tmp); print('tayyor: assets/audio/mix.m4a (ovoz bilan)' if has_vo else 'tayyor: assets/audio/mix.m4a (ovozsiz)')
