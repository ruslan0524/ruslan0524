// node preview.mjs  -> preview.jpg (view like the photo) and preview-top.jpg
import { createServer } from 'node:http'; import { readFile, writeFile } from 'node:fs/promises'; import { extname, join, resolve } from 'node:path'; import { createRequire } from 'node:module';
const { chromium } = createRequire('/')('playwright'); const root = import.meta.dirname;
const three = process.env.THREE_DIR || resolve(root, '../egypt-video/node_modules/three');
const page = `<!doctype html><style>body{margin:0}</style><script type="importmap">{"imports":{"three":"/three/build/three.module.js","three/addons/":"/three/examples/jsm/"}}</script><script type="module">
import * as T from 'three'; import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'; import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
const r=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true}); r.setSize(1600,900); r.toneMapping=T.ACESFilmicToneMapping; r.toneMappingExposure=.82; r.shadowMap.enabled=true; r.shadowMap.type=T.PCFShadowMap; document.body.appendChild(r.domElement);
const s=new T.Scene(); s.background=new T.Color(0xd9d5cc); s.environment=new T.PMREMGenerator(r).fromScene(new RoomEnvironment(),0.04).texture; s.environmentIntensity=.45;
const g=await new GLTFLoader().loadAsync('/xona.glb'); s.add(g.scene);
g.scene.traverse(o=>{ if(!o.isMesh)return; const n=o.material.name; o.castShadow=!['glass','sheer','sky'].includes(n) && !o.name.startsWith('wall') && !o.name.startsWith('outside'); o.receiveShadow=true; });
const sun=new T.DirectionalLight(0xffe4c0,2.2); sun.position.set(-7,4.5,.5); sun.target.position.set(0,0,-3.5); sun.castShadow=true; sun.shadow.mapSize.set(2048,2048); const c=sun.shadow.camera; c.left=c.bottom=-6; c.right=c.top=6; sun.shadow.bias=-.0005; sun.shadow.normalBias=.03; s.add(sun,sun.target);
s.add(new T.HemisphereLight(0xfff6ea,0x9a7a55,.75)); const p=new T.PointLight(0xffd9a0,2.5,4); p.position.set(-1.25,1.6,-6.05); s.add(p);
const ceil=new T.Mesh(new T.PlaneGeometry(6,7.5),new T.MeshStandardMaterial({color:0xeeebe4,roughness:1,emissive:0x333028})); ceil.rotation.x=Math.PI/2; ceil.position.set(0,3.1,-2.75); s.add(ceil);
window.shot=(mode)=>{ let cam; if(mode==='top'){ ceil.visible=false; cam=new T.PerspectiveCamera(42,16/9,.1,100); cam.position.set(3.2,9.5,2.6); cam.lookAt(0,0,-3.3);} else { cam=new T.PerspectiveCamera(70,16/9,.1,100); cam.position.set(.1,1.5,.75); cam.lookAt(.0,1.15,-4.2);} r.render(s,cam); return r.domElement.toDataURL('image/jpeg',.92); };
window.READY=true;</script>`;
const srv = createServer(async (q, res) => { try { const u = new URL(q.url, 'http://x').pathname; if (u === '/') { res.setHeader('content-type','text/html'); return res.end(page); } const p = u.startsWith('/three/') ? join(three, u.slice(7)) : join(root, u); if (extname(p) === '.js') res.setHeader('content-type','text/javascript'); res.end(await readFile(p)); } catch { res.statusCode = 404; res.end(); } }).listen(0, '127.0.0.1');
await new Promise((ok) => srv.on('listening', ok));
const br = await chromium.launch({ args: ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'] }), pg = await br.newPage();
pg.on('pageerror', (e) => console.log('ERR', e.message)); await pg.goto(`http://127.0.0.1:${srv.address().port}/`); await pg.waitForFunction('window.READY', null, { timeout: 90000 });
for (const [m, n] of [['eye','preview.jpg'],['top','preview-top.jpg']]) { const d = await pg.evaluate((m) => shot(m), m); await writeFile(join(root, n), Buffer.from(d.split(',')[1], 'base64')); }
await br.close(); srv.close();
