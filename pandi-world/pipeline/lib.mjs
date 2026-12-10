// Umumiy yordamchilar: yo'llar, JSON, manifest, ffmpeg.
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
export const p = (...a) => path.join(ROOT, ...a);
export const readJson = (f) => JSON.parse(fs.readFileSync(f, 'utf8'));
export const writeJson = (f, o) => { fs.mkdirSync(path.dirname(f), { recursive: true }); fs.writeFileSync(f, JSON.stringify(o, null, 2) + '\n'); };
export const ensure = (d) => { fs.mkdirSync(d, { recursive: true }); return d; };

/** .env faylini (agar bor bo'lsa) process.env ga yuklaydi. Kalitlar HECH QACHON kodga yozilmaydi. */
export const loadEnv = () => {
  const f = p('.env');
  if (!fs.existsSync(f)) return;
  for (const line of fs.readFileSync(f, 'utf8').split('\n')) {
    const m = line.match(/^\s*([A-Z0-9_]+)\s*=\s*(.*)\s*$/);
    if (m && !(m[1] in process.env)) process.env[m[1]] = m[2].replace(/^["']|["']$/g, '');
  }
};

export const loadEpisode = (id) => {
  const f = p('episodes', `${id}.json`);
  if (!fs.existsSync(f)) throw new Error(`Epizod topilmadi: ${f}`);
  const ep = readJson(f);
  const tf = p('episodes', `${id}.timing.json`);
  ep.timing = fs.existsSync(tf) ? readJson(tf) : {};
  return ep;
};
export const loadCharacters = (ep) => Object.fromEntries(ep.characters.map((c) => [c, readJson(p('characters', `${c}.json`))]));

export const buildDir = (id) => ensure(p('build', id));
export const manifestPath = (id) => p('build', id, 'manifest.json');
export const readManifest = (id) => (fs.existsSync(manifestPath(id)) ? readJson(manifestPath(id)) : { episode: id, stages: {} });
/** Har bir bosqich natijasi yoziladi: provayder va `mock` bayrog'i bilan (haqiqiy emasini haqiqiy deb ko'rsatmaslik uchun). */
export const recordStage = (id, name, info) => {
  const m = readManifest(id);
  m.stages[name] = { ...info, at: new Date().toISOString() };
  writeJson(manifestPath(id), m);
  return m;
};

export const run = (cmd, args, opts = {}) => {
  const r = spawnSync(cmd, args, { encoding: 'utf8', ...opts });
  if (r.status !== 0) throw new Error(`${cmd} ${args.slice(0, 4).join(' ')}... xato:\n${(r.stderr || r.stdout || '').slice(-1500)}`);
  return r.stdout;
};
export const duration = (file) => parseFloat(run('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', file]).trim());
export const log = (...a) => console.log(...a);
