// node render.mjs <outDir> [width] [from] [to] [fps]   draws the frames as JPEG files; several can run side by side
import { createServer } from 'node:http'; import { readFile, mkdir, writeFile } from 'node:fs/promises'; import { extname, join } from 'node:path'; import { createRequire } from 'node:module';
const { chromium } = createRequire('/')('playwright');
const [out, w = 1080, a = 0, b = 300, fps = 30] = process.argv.slice(2); const root = import.meta.dirname;
const list = String(a).includes(',') ? a.split(',').map(Number) : Array.from({ length: b - a }, (_, i) => +a + i);
const srv = createServer(async (q, r) => { try { const p = join(root, new URL(q.url, 'http://x').pathname); r.setHeader('content-type', { '.js': 'text/javascript', '.html': 'text/html' }[extname(p)] || 'application/octet-stream'); r.end(await readFile(p)); } catch { r.statusCode = 404; r.end(); } }).listen(0, '127.0.0.1');
await new Promise((r) => srv.on('listening', r)); await mkdir(out, { recursive: true });
const br = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), pg = await br.newPage({ viewport: { width: 200, height: 200 } });
let bad = 0; pg.on('pageerror', (e) => { bad++; console.log('ERR', e.message); }); pg.on('console', (m) => { if (m.type() === 'error') { console.log('CONSOLE', m.text().slice(0, 1200)); } });
await pg.goto(`http://127.0.0.1:${srv.address().port}/src/index.html?w=${w}`); await pg.waitForFunction('window.READY', null, { timeout: 60000 });
for (const f of list) { const t0 = Date.now(); const d = await pg.evaluate((t) => { renderAt(t); return document.querySelector('canvas').toDataURL('image/jpeg', 0.97); }, f / fps); await writeFile(join(out, `f${String(f).padStart(4, '0')}.jpg`), Buffer.from(d.split(',')[1], 'base64')); if (list.length < 12 || f % 20 === 0) console.log(f, Date.now() - t0, 'ms'); if (bad) break; }
await br.close(); srv.close(); process.exit(bad ? 1 : 0);
