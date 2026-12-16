// Final Instagram export: mixes music + SFX, normalises loudness (-14 LUFS), re-encodes once with
// Instagram-friendly settings (H.264 High, yuv420p, bt709, 30 fps, faststart, AAC 48 kHz), fine grain against banding.
// Usage: node scripts/finalize.mjs [music.wav] [sfx_track.wav]
import {spawnSync} from 'node:child_process';
const music = process.argv[2] ?? 'assets/audio/music/lernify_theme.wav';
const sfx = process.argv[3] ?? 'assets/audio/sfx_track.wav';
const IN = 'output/lernify_reel_1080x1920.mp4', OUT = 'output/lernify_reel_instagram.mp4';
const fc = `[1:a]volume=0.75[m];[2:a]volume=1.0[s];[m][s]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=7,aresample=48000[a]`;
const args = ['-y', '-i', IN, '-i', music, '-i', sfx, '-filter_complex', fc,
  '-map', '0:v', '-map', '[a]', '-vf', 'noise=alls=2:allf=t,format=yuv420p',
  '-c:v', 'libx264', '-preset', 'slow', '-crf', '13', '-profile:v', 'high', '-level', '4.2', '-maxrate', '18M', '-bufsize', '36M',
  '-r', '30', '-g', '60', '-bf', '2', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
  '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-t', '23', '-movflags', '+faststart', OUT];
process.exit(spawnSync('ffmpeg', args, {stdio: 'inherit'}).status ?? 1);
