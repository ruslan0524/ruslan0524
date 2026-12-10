"""assets/audio/vo/s1..s5.mp3 -> assets/audio/voiceover.mp3 (40 s), joylashuv cues.json dan."""
import json, os, subprocess
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
cues = json.load(open(os.path.join(root, 'src/lib/cues.json')))['voice']
a = os.path.join(root, 'assets/audio'); vo = os.path.join(a, 'vo')
ins, fl, labels = [], [], []
for i, k in enumerate(['s1', 's2', 's3', 's4', 's5']):
    ins += ['-i', os.path.join(vo, k + '.mp3')]; ms = int(cues[k] * 1000)
    fl.append(f'[{i}:a]adelay={ms}|{ms}[v{i}]'); labels.append(f'[v{i}]')
fl.append(''.join(labels) + 'amix=inputs=5:normalize=0,apad=whole_dur=40[o]')
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *ins, '-filter_complex', ';'.join(fl), '-map', '[o]', '-t', '40', '-ar', '48000', '-b:a', '192k', os.path.join(a, 'voiceover.mp3')], check=True)
print('tayyor: assets/audio/voiceover.mp3')
