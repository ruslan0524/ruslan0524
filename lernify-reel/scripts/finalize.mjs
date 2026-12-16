// Final Instagram export. Mix: ElevenLabs music (ducked under the voice) + ElevenLabs Uzbek voice-over + synth SFX,
// loudness -14 LUFS, H.264 High 1080x1920 30 fps, AAC 48 kHz, faststart, fine grain against banding.
// Usage: node scripts/finalize.mjs [music file]
import {spawnSync} from 'node:child_process';
const music = process.argv[2] ?? 'assets/audio/music/elevenlabs_music.mp3';
const sfx = 'assets/audio/sfx_track.wav';
const VOICE = [['v1', 1.0], ['v2', 3.6], ['v3', 7.15], ['v5', 10.75], ['v4', 14.4], ['v7', 19.75]]; // fayl, boshlanish (s)
const IN = process.env.IN || 'output/lernify_cinema_4k_video.mp4';
const OUT4K = 'output/lernify_cinema_4k_2160x3840.mp4', OUT1080 = 'output/lernify_cinema_instagram_1080x1920.mp4';
const args = ['-y', '-i', IN, '-i', music, '-i', sfx];
VOICE.forEach(([f]) => args.push('-i', `assets/audio/voice/${f}.mp3`));
let g = `[1:a]atrim=0:23,asetpts=PTS-STARTPTS,afade=t=in:d=0.6,afade=t=out:st=21.2:d=1.8,volume=0.85[m]`;
VOICE.forEach(([, at], i) => { const ms = Math.round(at * 1000); g += `;[${i + 3}:a]aresample=48000,aformat=channel_layouts=stereo,highpass=f=90,acompressor=threshold=-20dB:ratio=3:attack=5:release=80,adelay=${ms}|${ms}[v${i}]`; });
g += `;${VOICE.map((_, i) => `[v${i}]`).join('')}amix=inputs=${VOICE.length}:normalize=0,apad=whole_dur=23,volume=1.6[vo]`;
g += `;[vo]asplit=2[vo1][vo2];[m][vo2]sidechaincompress=threshold=0.03:ratio=6:attack=10:release=300[md]`;
g += `;[2:a]volume=0.55[s]`;
g += `;[md][vo1][s]amix=inputs=3:normalize=0,alimiter=limit=0.95,loudnorm=I=-14:TP=-1.5:LRA=7,aresample=48000,atrim=0:23[a]`;
const tags = ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-r', '30', '-g', '60', '-bf', '2', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-t', '23', '-movflags', '+faststart'];
// 1) 4K master (2160x3840)
let r = spawnSync('ffmpeg', [...args, '-filter_complex', g, '-map', '0:v', '-map', '[a]', '-vf', 'noise=alls=1:allf=t,format=yuv420p',
  '-c:v', 'libx264', '-preset', 'medium', '-crf', '15', '-profile:v', 'high', '-level', '5.1', '-maxrate', '45M', '-bufsize', '90M', ...tags, OUT4K], { stdio: 'inherit' });
if (r.status) process.exit(r.status);
// 2) 1080x1920 Instagram versiyasi (4K masterdan Lanczos bilan kichraytirilgan: aniqroq)
r = spawnSync('ffmpeg', ['-y', '-i', OUT4K, '-vf', 'scale=1080:1920:flags=lanczos,format=yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-crf', '14', '-profile:v', 'high', '-level', '4.2', '-maxrate', '20M', '-bufsize', '40M', ...tags, '-c:a', 'copy', OUT1080], { stdio: 'inherit' });
process.exit(r.status ?? 1);
