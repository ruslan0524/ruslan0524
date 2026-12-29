#!/usr/bin/env node
// Makes the missing German word and example recordings for Lernify with the open model the app already uses
// (Supertonic 3, through Lernify's own scripts/audio_voices.py). Runs on a CPU, no API key, no fees.
//
//   node vocab-audio.mjs --lernify <repo>                                  dry run (the default): counts only
//   node vocab-audio.mjs --lernify <repo> --level A1 --limit 20 --run --model <folder>
//   options: --kind word|example   --parts 4 (processes side by side)   --python <exe>
//            --manifest  list the files made so far in public/audio/de/manifest.json (the app then plays them)
//
// Never overwrites: a file that exists is skipped, and only the new folder public/audio/de/v3/words is written.
import { spawn, spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { existsSync, readFileSync, writeFileSync, statSync, rmSync, mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';

const argv = process.argv.slice(2);
const flag = (n) => argv.includes(`--${n}`);
const opt = (n, d) => { const i = argv.indexOf(`--${n}`); if (i < 0) return d; const v = argv[i + 1]; if (!v || v.startsWith('--')) die(`--${n} needs a value`); return v; };
function die(m) { console.error(m); process.exit(2); }
const known = ['lernify', 'level', 'limit', 'kind', 'run', 'dry-run', 'model', 'parts', 'python', 'manifest'];
for (const a of argv) if (a.startsWith('--') && !known.includes(a.slice(2))) die(`unknown option ${a}`);

const root = resolve(opt('lernify', '.'));
if (!existsSync(join(root, 'content/vocabulary'))) die(`no content/vocabulary under ${root} (use --lernify)`);
const LEVELS = ['A1', 'A2', 'B1', 'B2', 'C1'];
const level = opt('level'); if (level && !LEVELS.includes(level)) die(`--level must be one of ${LEVELS}`);
const kind = opt('kind'); if (kind && !['word', 'example'].includes(kind)) die('--kind is word or example');
const limit = Number(opt('limit', Infinity)); if (!(limit > 0)) die('--limit must be a positive number');
const parts = Number(opt('parts', 1)); if (!(parts >= 1 && parts <= 16)) die('--parts is 1..16');
const run = flag('run') && !flag('dry-run');

const FOLDER = 'audio/de/v3/words'; // new address: the service worker keeps an mp3 forever
const VOICES = ['F1', 'M1', 'F2', 'M2', 'F3', 'M3', 'F4', 'M4', 'F5', 'M5'];
const voice = (uid, shift) => VOICES[(createHash('sha1').update(uid).digest()[0] + shift) % VOICES.length];

const jobs = [];
for (const l of LEVELS) {
  for (const r of JSON.parse(readFileSync(join(root, `content/vocabulary/${l}.json`), 'utf8'))) {
    if (!/^[A-Za-z0-9_-]+$/.test(r.uid ?? '')) die(`bad or missing uid: ${r.id}`);
    const add = (k, text, v) => jobs.push({ kind: k, uid: r.uid, level: l, voice: v, text, file: `public/${FOLDER}/${l}/${r.uid}.${k === 'word' ? 'w' : 'e'}.mp3` });
    add('word', `${r.article ? r.article + ' ' : ''}${r.lemma}`, voice(r.uid, 0));
    if (r.exampleDe?.trim()) add('example', r.exampleDe.trim(), voice(r.uid, 3)); // another speaker than the word
  }
}
const size = (j) => (existsSync(join(root, j.file)) ? statSync(join(root, j.file)).size : 0);
const good = (j) => size(j) > 800;
const wanted = jobs.filter((j) => (!level || j.level === level) && (!kind || j.kind === kind));
const bad = wanted.filter((j) => existsSync(join(root, j.file)) && !good(j));
const todo = wanted.filter((j) => !existsSync(join(root, j.file))).slice(0, limit);
const chars = todo.reduce((s, j) => s + j.text.length, 0);
// From the app's own recordings: about 14 spoken characters a second, 40 kbit/s mono.
const estMB = todo.reduce((s, j) => s + Math.max(1.2, j.text.length / 14) * 5000, 0) / 1048576;
console.log(`${wanted.length} files wanted, ${wanted.filter(good).length} exist, ${bad.length} exist but look broken (left alone), ${todo.length} to make`);
console.log(`to make: ${chars} characters, about ${estMB.toFixed(1)} MB`);
for (const j of todo.slice(0, 3)) console.log(`  e.g. ${j.file}  ${j.voice}  "${j.text}"`);
for (const j of bad.slice(0, 10)) console.log(`  broken: ${j.file}`);
if (!run) { console.log('dry run: nothing written (add --run --model <folder> to record)'); process.exit(0); }

const model = opt('model'); if (!model || !existsSync(join(model, 'tts.json'))) die('--run needs --model <Supertonic 3 folder>');
const python = opt('python', process.platform === 'win32' ? 'python' : 'python3');
const script = join(root, 'scripts/audio_voices.py'); if (!existsSync(script)) die(`missing ${script}`);
if (todo.length) {
  const dir = mkdtempSync(join(tmpdir(), 'lernify-tts-')), list = join(dir, 'jobs.json');
  writeFileSync(list, JSON.stringify(todo));
  const codes = await Promise.all(Array.from({ length: parts }, (_, k) => new Promise((done) => {
    spawn(python, [script, list, '--model', resolve(model), '--part', `${k}/${parts}`], { stdio: ['ignore', 'ignore', 'inherit'] }).on('error', () => done(1)).on('close', done);
  })));
  rmSync(dir, { recursive: true, force: true });
  if (codes.some((c) => c !== 0)) console.error(`a recording process failed (exit ${codes})`);
}

// validate what this run made: present, not tiny, and ffprobe can read a real duration
const made = [], failed = [];
for (const j of todo) {
  const p = good(j) && spawnSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', join(root, j.file)], { encoding: 'utf8' });
  (p && p.status === 0 && Number(p.stdout) > 0.25 ? made : failed).push(j);
}
const mb = (l) => (l.reduce((s, j) => s + size(j), 0) / 1048576).toFixed(2);
console.log(`made ${made.length} (${mb(made)} MB), failed ${failed.length}; all recordings now ${jobs.filter(good).length} files, ${mb(jobs.filter(good))} MB`);
for (const j of failed.slice(0, 20)) console.log(`  failed: ${j.file} "${j.text}"`);

if (flag('manifest')) {
  const ids = (k) => Object.fromEntries(LEVELS.map((l) => [l, jobs.filter((j) => j.level === l && j.kind === k && good(j)).map((j) => j.uid)]).filter(([, a]) => a.length));
  writeFileSync(join(root, 'public/audio/de/manifest.json'), JSON.stringify({ version: 1, base: `/${FOLDER}`, ext: 'mp3', word: ids('word'), example: ids('example') }, null, 1) + '\n');
  console.log('manifest.json written');
}
process.exit(failed.length ? 1 : 0);
