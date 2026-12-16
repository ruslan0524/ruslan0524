// Usage: npm run mux -- [music.mp3] [sfx.wav@seconds ...]
// Adds optional music (fade in/out) and SFX onto the rendered video. Video is copied, not re-encoded.
import {spawnSync} from 'node:child_process';
const [music, ...sfx] = process.argv.slice(2);
if (!music) { console.log('Usage: npm run mux -- assets/audio/music/track.mp3 [assets/audio/sfx/whoosh.wav@3 ...]'); process.exit(1); }
const IN = 'output/lernify_reel_1080x1920.mp4', OUT = 'output/lernify_reel_1080x1920_audio.mp4', D = 23;
const args = ['-y', '-i', IN, '-stream_loop', '-1', '-i', music];
const fx = sfx.map((s) => { const [f, t = '0'] = s.split('@'); args.push('-i', f); return Number(t); });
let g = `[1:a]atrim=0:${D},afade=t=in:d=1,afade=t=out:st=${D - 1.5}:d=1.5,volume=0.8[m]`;
fx.forEach((t, i) => { g += `;[${i + 2}:a]adelay=${Math.round(t * 1000)}|${Math.round(t * 1000)}[s${i}]`; });
g += `;[m]${fx.map((_, i) => `[s${i}]`).join('')}amix=inputs=${fx.length + 1}:normalize=0[a]`;
args.push('-filter_complex', g, '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-t', String(D), OUT);
const r = spawnSync('ffmpeg', args, {stdio: 'inherit'}); process.exit(r.status ?? 1);
