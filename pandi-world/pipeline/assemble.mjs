// Ovoz miksi (ovoz + musiqa + SFX) va yakuniy MP4 montaji. Qoidalar: ovoz bir xil balandlikda, musiqa ~12 dB pastda, loudnorm ~-14 LUFS, TP -1.5.
import fs from 'node:fs';
import path from 'node:path';
import { p, run, ensure, loadEpisode, duration, log } from './lib.mjs';

export const mixAudio = (id, voices) => {
  const ep = loadEpisode(id); const dir = ensure(p('build', id, 'audio'));
  run('python3', [p('pipeline/synth.py'), String(ep.duration)]);
  const bgm = p('assets/audio/bgm.wav');
  const ins = ['-i', bgm]; const fl = ['[0:a]atrim=0:' + ep.duration + ',volume=0.19[bg]']; const labels = ['[bg]']; let idx = 1;
  for (const d of ep.dialogue) {
    const v = voices[d.id]; if (!v) throw new Error(`Ovoz yo'q: ${d.id}`);
    const ms = Math.round(d.start * 1000);
    ins.push('-i', v.file); fl.push(`[${idx}:a]aresample=44100,pan=mono|c0=c0,volume=1.0,adelay=${ms}|${ms}[v${idx}]`); labels.push(`[v${idx}]`); idx++;
  }
  for (const e of ep.audio.sfx_events) {
    const f = p('assets/sfx', `${e.sfx}.wav`); if (!fs.existsSync(f)) throw new Error(`SFX yo'q: ${f}`);
    const ms = Math.round(e.t * 1000);
    ins.push('-i', f); fl.push(`[${idx}:a]volume=${(e.gain * 0.45).toFixed(2)},adelay=${ms}|${ms}[s${idx}]`); labels.push(`[s${idx}]`); idx++;
  }
  fl.push(`${labels.join('')}amix=inputs=${labels.length}:duration=longest:normalize=0,atrim=0:${ep.duration},apad=whole_dur=${ep.duration}[m]`);
  const raw = path.join(dir, 'mix_raw.wav');
  run('ffmpeg', ['-y', '-loglevel', 'error', ...ins, '-filter_complex', fl.join(';'), '-map', '[m]', '-t', String(ep.duration), '-ar', '44100', '-c:a', 'pcm_s16le', raw]);
  const out = path.join(dir, 'mix.m4a');
  // ikki o'tishli loudnorm
  const probe = runErr(["-hide_banner", "-i", raw, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"]);
  const r = require_json(probe);
  run('ffmpeg', ['-y', '-loglevel', 'error', '-i', raw, '-af', `loudnorm=I=-14:TP=-1.5:LRA=11:measured_I=${r.input_i}:measured_TP=${r.input_tp}:measured_LRA=${r.input_lra}:measured_thresh=${r.input_thresh}:offset=${r.target_offset}`, '-ar', '48000', '-c:a', 'aac', '-b:a', '192k', out]);
  return out;
};
const require_json = (txt) => { const m = txt.match(/\{[\s\S]*"target_offset"[\s\S]*?\}/); if (!m) throw new Error('loudnorm o‘lchovi o‘qilmadi'); return JSON.parse(m[0]); };
import { spawnSync } from 'node:child_process';
function runErr(args) { const r = spawnSync('ffmpeg', args, { encoding: 'utf8' }); return (r.stderr || '') + (r.stdout || ''); }

export const concatVideo = (id, files) => {
  const dir = ensure(p('build', id, 'video'));
  const list = path.join(dir, 'concat.txt'); fs.writeFileSync(list, files.map((f) => `file '${f}'`).join('\n'));
  const out = path.join(dir, 'full_silent.mp4');
  run('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', list, '-c', 'copy', out]);
  return out;
};
export const mux = (id, video, audio) => {
  const ep = loadEpisode(id); ensure(p('output'));
  const out = p('output', `${id}_9x16.mp4`);
  run('ffmpeg', ['-y', '-loglevel', 'error', '-i', video, '-i', audio, '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-c:a', 'copy', '-t', String(ep.duration), '-movflags', '+faststart', out]);
  log(`  MP4: ${out} (${duration(out).toFixed(2)} s)`);
  return out;
};
