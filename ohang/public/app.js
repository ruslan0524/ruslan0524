const $ = (s, r = document) => r.querySelector(s);
const el = (tag, props = {}, ...kids) => { const n = Object.assign(document.createElement(tag), props); n.append(...kids); return n; };
const store = { get: (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } }, set: (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* full or blocked */ } } };
const NAMES = { de: 'Nemischa', en: 'Inglizcha', ru: 'Ruscha', tr: 'Turkcha', ar: 'Arabcha', es: 'Ispancha', fr: 'Fransuzcha', it: 'Italyancha', ja: 'Yaponcha', ko: 'Koreyscha', hi: 'Hindcha', pl: 'Polyakcha', uk: 'Ukraincha', pt: 'Portugalcha', nl: 'Niderlandcha', cs: 'Chexcha', bg: 'Bolgarcha', da: 'Datcha', el: 'Yunoncha', et: 'Estoncha', fi: 'Fincha', hr: 'Xorvatcha', hu: 'Vengercha', id: 'Indonezcha', lt: 'Litvacha', lv: 'Latishcha', ro: 'Rumincha', sk: 'Slovakcha', sl: 'Slovencha', sv: 'Shvedcha', vi: 'Vyetnamcha', uz: 'Oʻzbekcha' };
const SAMPLES = {
  uz: 'Assalomu alaykum, xush kelibsiz! Bugun ob-havo haqida gaplashamiz. Ertalab quyosh charaqlaydi, kechqurun esa yomgʻir yogʻishi mumkin. Shuning uchun soyabonni unutmang.',
  de: 'Guten Morgen und willkommen! Heute sprechen wir über das Wetter. Am Vormittag scheint die Sonne, aber am Abend kann es regnen. Nehmen Sie also lieber einen Schirm mit.',
  en: 'Good morning and welcome! Today we are talking about the weather. The sun is out for now, but take an umbrella with you this evening.',
  ru: 'Доброе утро и добро пожаловать! Сегодня мы говорим о погоде. Утром будет солнечно, а вечером возьмите с собой зонт.',
  tr: 'Günaydın ve hoş geldiniz! Bugün havadan konuşuyoruz. Sabah güneşli, ama akşam yanınıza bir şemsiye alın.',
};
const DIALOG = 'Anna: Entschuldigung, wo ist hier der Bahnhof?\nHerr Weber: Gehen Sie geradeaus und dann links. Es sind nur fünf Minuten.\nAnna: Vielen Dank! Fährt heute noch ein Zug nach Köln?\nHerr Weber: Ja, um 18:30 Uhr. Beeilen Sie sich!';
const DIALOG_UZ = 'Dilnoza: Kechirasiz, vokzal qayerda ekan?\nAkmal: Toʻgʻriga yuring, keyin chapga buriling. Besh daqiqalik yoʻl.\nDilnoza: Katta rahmat! Bugun Samarqandga yana poyezd bormi?\nAkmal: Bor, soat olti yarimda. Shoshiling!';
const clock = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;

// On the phone the same requests are answered inside the app (see phone/main.mjs), on the computer by server.mjs.
const phone = window.ohang, fetch = phone?.fetch ?? window.fetch.bind(window);
if (phone) { document.documentElement.classList.add('phone'); for (const h of ['#matn', '#api']) $(`nav a[href="${h}"]`).remove(); }
const state = await (await fetch('/api/state')).json();
let items = await (await fetch('/api/history')).json();
const prefs = { lang: 'de', mode: state.key ? 'cloud' : 'local', local: 'F1', cloud: 'Sulafat', style: 'suhbat', speed: 1, steps: 12, format: 'mp3', cast: {}, ...store.get('ohang-2') };
if (phone) prefs.mode = 'cloud';
const keep = () => store.set('ohang-2', prefs);
const voiceName = (id) => state.voices.find((v) => v.id === id)?.name ?? id;
if (!state.ready.tts || !state.ready.asr) { $('#notice').hidden = false; $('#notice').textContent = 'Modellar hali toʻliq yuklanmagan. Terminalda «npm run setup» ni ishga tushiring, soʻng sahifani yangilang.'; }

/** A small wave that belongs to one voice. */
function glyph(id) {
  const v = state.voices.find((x) => x.id === id), n = v.own ? 3 : v.cloud ? 1 + ((id.charCodeAt(1) + id.length * 3) % 5) : Number(id[1]), f = v.gender === 'ayol', pts = [];
  for (let i = 0; i <= 34; i++) { const t = i / 34; pts.push(`${i},${(13 + Math.sin(t * Math.PI) * (f ? 8 : 11) * Math.sin(t * Math.PI * ((f ? 6 : 2.5) + n * 0.9) + n)).toFixed(1)}`); }
  const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  s.setAttribute('viewBox', '0 0 34 26'); s.setAttribute('class', 'glyph'); s.setAttribute('aria-hidden', 'true');
  s.innerHTML = `<polyline points="${pts.join(' ')}" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>`;
  return s;
}
const langSelect = (sel, list, value) => { sel.append(...list.map((l) => new Option(NAMES[l] ?? l, l, false, l === value))); return sel; };
const FIRST = ['uz', 'de', 'en', 'ru', 'tr'];
const ordered = [...FIRST, ...state.langs.filter((l) => !FIRST.includes(l)).sort((a, b) => (NAMES[a] ?? a).localeCompare(NAMES[b] ?? b))];

const copy = (btn, text) => navigator.clipboard.writeText(text).then(() => { const t = btn.textContent; btn.textContent = 'Nusxalandi'; setTimeout(() => { btn.textContent = t; }, 1500); });
const button = (text, cls, onclick) => { const b = el('button', { type: 'button', className: cls, textContent: text }); b.onclick = () => onclick(b); return b; };
// ---------- one request with progress lines
async function job(url, opts, onProgress) {
  const res = await fetch(url, opts);
  if (!res.ok) throw new Error((await res.json().catch(() => ({}))).error ?? 'Server javob bermadi.');
  const rd = res.body.pipeThrough(new TextDecoderStream()).getReader(); let buf = '', item;
  for (;;) {
    const { value, done } = await rd.read(); if (done) break;
    buf += value; const lines = buf.split('\n'); buf = lines.pop();
    for (const l of lines) { const m = JSON.parse(l); if (m.error) throw new Error(m.error); if (m.progress !== undefined) onProgress(m.progress); if (m.item) item = m.item; }
  }
  if (!item) throw new Error('Ish oxiriga yetmadi. Ohang oynasi ochiqligini tekshiring.');
  items.unshift(item); return item;
}
function runner(box, error, busy) {
  let ctl; const bar = $('progress', box);
  $('button', box).onclick = () => ctl?.abort();
  return async (start) => {
    if (ctl) return; ctl = new AbortController(); error.textContent = ''; bar.value = 0; box.hidden = false; busy(true);
    try { return await start(ctl.signal, (p) => { bar.value = p; }); }
    catch (e) { if (e.name !== 'AbortError') error.textContent = e instanceof TypeError ? 'Ohang bilan aloqa uzildi. Dastur oynasi ochiqmi?' : e.message; }
    finally { ctl = null; box.hidden = true; busy(false); }
  };
}

// ---------- speech and dialogue share one panel of settings
const panels = [];
for (const form of document.querySelectorAll('.side[data-for]')) {
  const dialog = form.dataset.for === 'dialog';
  const lang = langSelect(el('select'), ordered, prefs.lang), who = el('fieldset'), engine = el('fieldset', { className: 'switch' }), keyBox = el('div', { className: 'keybox' });
  const slide = (label, key, min, max, step, show) => { const out = el('output', { textContent: show(prefs[key]) }), i = el('input', { type: 'range', min, max, step, value: prefs[key] }); i.oninput = () => { prefs[key] = Number(i.value); out.textContent = show(prefs[key]); keep(); }; return el('label', { className: 'field' }, el('span', {}, label, out), i); };
  const format = el('select', {}, new Option('MP3', 'mp3', false, prefs.format === 'mp3'), new Option('WAV', 'wav', false, prefs.format === 'wav'));
  const go = el('button', { className: 'go', textContent: 'Ovoz yaratish' }), run = el('div', { className: 'run', hidden: true }, el('progress', { max: 1, value: 0, ariaLabel: 'Jarayon' }), el('button', { type: 'button', className: 'quiet', textContent: 'Toʻxtatish' }));
  const error = el('p', { className: 'error', role: 'alert' });
  const styleSel = el('select', {}, ...[['suhbat', 'Suhbatdosh'], ['ustoz', 'Ustoz'], ['hikoya', 'Hikoyachi'], ['yangilik', 'Boshlovchi']].map(([v, t]) => new Option(t, v, false, v === prefs.style))), styleBox = el('label', { className: 'field' }, 'Uslub', styleSel);
  styleSel.onchange = () => { prefs.style = styleSel.value; keep(); for (const p of panels) p.styleSel.value = prefs.style; };
  const quality = slide('Sifat', 'steps', 4, 20, 1, (v) => (v < 8 ? 'tez' : v < 14 ? 'yaxshi' : 'puxta'));
  form.append(engine, keyBox, who, el('div', { className: 'pair' }, el('label', { className: 'field' }, 'Matn tili', lang), el('label', { className: 'field' }, 'Format', format)), el('div', { className: 'pair' }, slide('Tezlik', 'speed', 0.6, 1.6, 0.05, (v) => `${v.toFixed(2)}×`), styleBox, quality), go, run, error);
  lang.onchange = () => { setLang(lang.value); }; format.onchange = () => { prefs.format = format.value; keep(); for (const p of panels) p.format.value = prefs.format; };
  const start = runner(run, error, (b) => { go.disabled = b; go.textContent = b ? 'Tayyorlanmoqda' : 'Ovoz yaratish'; });
  form.onsubmit = (e) => {
    e.preventDefault();
    if (prefs.mode === 'cloud' && !state.key) { error.textContent = 'Avval API kalitni kiriting.'; $('input', keyBox)?.focus(); return; }
    const base = { style: prefs.style, lang: prefs.lang, speed: prefs.speed, steps: prefs.steps, format: prefs.format };
    const area = $(dialog ? '#script' : '#text');
    if (!area.value.trim()) { error.textContent = 'Avval matn yozing.'; area.focus(); return; }
    const payload = dialog ? { ...base, turns: parse(area.value).map((t) => ({ ...t, voice: cast(t.speaker) })) } : { ...base, text: area.value, voice: prefs[prefs.mode] };
    start(async (signal, onProgress) => { const it = await job('/api/speech', { method: 'POST', body: JSON.stringify(payload), signal }, onProgress); load(it, true); });
  };
  panels.push({ lang, format, who, dialog, engine, keyBox, styleSel, styleBox, quality });
}
document.addEventListener('keydown', (e) => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) document.querySelector('section:not([hidden]) form[data-for]')?.requestSubmit(); });

const usable = () => state.voices.filter((v) => v.cloud === (prefs.mode === 'cloud'));
function setLang(l) { prefs.lang = l; keep(); for (const p of panels) p.lang.value = l; if (l === 'uz' && prefs.mode === 'local') setMode('cloud'); }
function setMode(m) { prefs.mode = m; if (m === 'local' && prefs.lang === 'uz') { prefs.lang = 'de'; for (const p of panels) p.lang.value = 'de'; } keep(); drawMode(); }
function drawMode() {
  const cloud = prefs.mode === 'cloud';
  for (const p of panels) {
    p.engine.hidden = !!phone; p.styleBox.hidden = !cloud; p.quality.hidden = cloud;
    p.engine.replaceChildren(el('legend', { className: 'sr', textContent: 'Ovoz turi' }), ...[['cloud', 'Tabiiy'], ['local', 'Kalitsiz']].map(([v, t]) => { const r = el('input', { type: 'radio', name: `mode-${p.dialog}`, checked: v === prefs.mode }); r.onchange = () => { setMode(v); $(`input:checked`, p.engine).focus(); }; return el('label', {}, r, t); }));
    drawKey(p, cloud);
  }
  drawVoices(); delete panels.find((p) => p.dialog).who.dataset.names; drawCast();
}
function drawKey(p, cloud) {
  p.keyBox.hidden = !cloud; if (!cloud) return;
  if (state.key) {
    p.keyBox.replaceChildren(el('p', { className: 'hint' }, `${state.key === 'openrouter' ? 'OpenRouter' : 'Google'} kaliti ulangan. Har yozuv oʻsha hisobdan yechiladi. `, button('Kalitni oʻchirish', 'quiet', async () => { if (!confirm('Kalit shu qurilmadan oʻchirilsinmi?')) return; await fetch('/api/key', { method: 'DELETE' }); state.key = null; drawMode(); })));
    return;
  }
  const input = el('input', { type: 'password', autocomplete: 'off', spellcheck: false }), err = el('p', { className: 'error', role: 'alert' });
  const save = button('Ulash', 'second', async (b) => {
    if (!input.value.trim()) return input.focus();
    b.disabled = true; b.textContent = 'Tekshirilmoqda'; err.textContent = '';
    try { const r = await fetch('/api/key', { method: 'PUT', body: JSON.stringify({ key: input.value }) }), j = await r.json(); if (!r.ok) throw new Error(j.error); state.key = j.key; drawMode(); }
    catch (e) { err.textContent = e instanceof TypeError ? 'Ohang bilan aloqa uzildi.' : e.message; b.disabled = false; b.textContent = 'Ulash'; }
  });
  input.onkeydown = (e) => { if (e.key === 'Enter') { e.preventDefault(); save.click(); } };
  p.keyBox.replaceChildren(el('label', { className: 'field' }, 'OpenRouter yoki Google AI Studio kaliti', input), save, err, el('p', { className: 'hint', textContent: 'Kalit faqat shu qurilmada saqlanadi. Matn oʻqish uchun Google ovoz xizmatiga yuboriladi. Oʻz ovozingiz uchun OpenRouter kaliti kerak.' }));
}
function drawVoices() { // voices for plain speech
  const { who } = panels.find((p) => !p.dialog), grid = el('div', { className: 'voices' });
  for (const v of usable()) { const r = el('input', { type: 'radio', name: 'voice', value: v.id, checked: v.id === prefs[prefs.mode] }); r.onchange = () => { prefs[prefs.mode] = v.id; keep(); ownNote(); }; grid.append(el('label', { className: 'voice', title: v.own ? `${v.name}, oʻz ovozingiz` : `${v.name}, ${v.gender} ovozi` }, r, glyph(v.id), v.name)); }
  if (!usable().some((v) => v.id === prefs[prefs.mode])) { prefs[prefs.mode] = usable()[0].id; keep(); return drawVoices(); }
  who.replaceChildren(el('legend', { textContent: 'Ovoz' }), grid, ...(prefs.mode === 'cloud' && !state.voices.some((v) => v.own) ? [el('a', { className: 'quiet', href: '#ovozim', textContent: 'Oʻz ovozimni qoʻshish' })] : [])); ownNote();
}
function ownNote() { const p = panels.find((x) => !x.dialog); p.styleBox.hidden = prefs.mode !== 'cloud' || !!state.voices.find((v) => v.id === prefs.cloud)?.own; } // a copied voice keeps the manner of its sample
const { parseDialogue: parse } = await import('/text.mjs');
const speakers = () => [...new Set(parse($('#script').value).map((t) => t.speaker))];
const cast = (name) => { const list = usable(), own = list.find((v) => v.id === prefs.cast[`${prefs.mode}:${name}`]); if (own) return own.id; const i = Math.max(0, speakers().indexOf(name)), pool = list.filter((v) => !v.own && v.gender === (i % 2 ? 'erkak' : 'ayol')); return pool[(i >> 1) % pool.length].id; };
function drawCast() {
  const { who } = panels.find((p) => p.dialog), names = speakers();
  if (who.dataset.names === names.join('\n') && who.childElementCount) return; who.dataset.names = names.join('\n');
  who.replaceChildren(el('legend', { textContent: 'Kim qaysi ovozda' }), ...(names.length ? names.map((n) => {
    const s = el('select', { ariaLabel: `${n} ovozi` }, ...usable().map((v) => new Option(`${v.name} (${v.gender})`, v.id, false, v.id === cast(n)))); s.onchange = () => { prefs.cast[`${prefs.mode}:${n}`] = s.value; keep(); };
    return el('div', { className: 'cast' }, el('span', { textContent: n, title: n }), s);
  }) : [el('p', { className: 'hint', textContent: 'Dialog yozsangiz, ismlar shu yerda chiqadi.' })]));
}
for (const [id, key] of [['#text', 'ohang-text'], ['#script', 'ohang-script']]) { const a = $(id); a.value = store.get(key, ''); a.addEventListener('input', () => { store.set(key, a.value); count(); drawCast(); }); }
function count() { const n = $('#text').value.length; $('#count').textContent = `${n.toLocaleString('de')} / ${state.maxText.toLocaleString('de')} belgi`; $('#count').style.color = n > state.maxText ? 'var(--red)' : ''; }
const fill = (a, v) => { if (a.value.trim() && !confirm('Yozilgan matn oʻrniga namuna qoʻyilsinmi?')) return; a.value = v; a.dispatchEvent(new Event('input')); };
$('#sample').onclick = () => { if (!SAMPLES[prefs.lang]) setLang('de'); fill($('#text'), SAMPLES[prefs.lang]); };
$('#sample2').onclick = () => { if (prefs.lang === 'uz') return fill($('#script'), DIALOG_UZ); setLang('de'); fill($('#script'), DIALOG); };
count(); drawMode();

if (phone) { const s = $('#save'); s.textContent = 'Ulashish'; s.setAttribute('role', 'button'); s.tabIndex = 0; }
// ---------- player
const audio = $('#audio'), wave = $('#wave'), PLAY = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3l15 9-15 9z"/></svg>', PAUSE = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 3h5v18H5zM14 3h5v18h-5z"/></svg>';
let peaks = [], current;
async function load(it, play) {
  current = it.id; $('#player').hidden = false; $('#now').textContent = it.text.replace(/\s+/g, ' '); peaks = []; if (phone) { $('#save').removeAttribute('href'); $('#save').onclick = () => phone.share(it); audio.src = await phone.url(`/audio/${it.id}`); if (current !== it.id) return; } else { $('#save').href = `/audio/${it.id}?download`; audio.src = `/audio/${it.id}`; } draw();
  if (play) audio.play().catch(() => {});
  try {
    const ctx = new OfflineAudioContext(1, 1, 44100), d = (await ctx.decodeAudioData(await (await fetch(`/audio/${it.id}`)).arrayBuffer())).getChannelData(0), n = 240, w = Math.max(1, Math.floor(d.length / n));
    if (current !== it.id) return;
    peaks = Array.from({ length: n }, (_, i) => { let m = 0; for (let j = i * w; j < (i + 1) * w; j += 8) m = Math.max(m, Math.abs(d[j] ?? 0)); return m; }); draw();
  } catch { /* the bar still works without the picture */ }
}
function draw() {
  const r = devicePixelRatio, w = wave.clientWidth, h = 36, c = wave.getContext('2d'), css = getComputedStyle(document.documentElement); if (!w) return;
  if (wave.width !== Math.round(w * r)) { wave.width = Math.round(w * r); wave.height = h * r; }
  c.setTransform(r, 0, 0, r, 0, 0); c.clearRect(0, 0, w, h);
  const n = Math.min(peaks.length || 120, Math.floor(w / 4)), at = audio.duration ? audio.currentTime / audio.duration : 0;
  for (let i = 0; i < n; i++) { const p = peaks.length ? Math.max(...peaks.slice(Math.floor((i * peaks.length) / n), Math.floor(((i + 1) * peaks.length) / n) || undefined)) : 0.05, y = Math.max(2, p * h); c.fillStyle = css.getPropertyValue(i / n < at ? '--amber' : '--soft'); c.fillRect((i * w) / n, (h - y) / 2, Math.max(1.5, w / n - 2), y); }
  const total = audio.duration || 0; $('#time').textContent = `${clock(audio.currentTime)} / ${clock(total)}`; wave.setAttribute('aria-valuemax', Math.round(total)); wave.setAttribute('aria-valuenow', Math.round(audio.currentTime)); wave.setAttribute('aria-valuetext', clock(audio.currentTime));
}
const icon = () => { $('#play').innerHTML = audio.paused ? PLAY : PAUSE; $('#play').ariaLabel = audio.paused ? 'Ijro' : 'Pauza'; };
$('#play').onclick = () => (audio.paused ? audio.play().catch(() => {}) : audio.pause());
for (const e of ['timeupdate', 'loadedmetadata', 'seeked']) audio.addEventListener(e, draw); for (const e of ['play', 'pause', 'ended']) audio.addEventListener(e, icon); addEventListener('resize', draw); icon();
wave.onpointerdown = (e) => { if (audio.duration) audio.currentTime = ((e.clientX - wave.getBoundingClientRect().left) / wave.clientWidth) * audio.duration; };
wave.onkeydown = (e) => { const d = { ArrowRight: 3, ArrowLeft: -3 }[e.key]; if (d && audio.duration) { audio.currentTime = Math.max(0, Math.min(audio.duration, audio.currentTime + d)); e.preventDefault(); } };

// ---------- transcription
const hearLang = langSelect($('#hearLang'), ordered, 'de'); $('option[value=uz]', hearLang).textContent = 'Oʻzbekcha (taxminiy)'; hearLang.prepend(new Option('Oʻzi aniqlasin', '')); hearLang.value = store.get('ohang-hear', 'de'); hearLang.onchange = () => store.set('ohang-hear', hearLang.value);
const hearError = $('#hearForm .error'), hearRun = runner($('#hearRun'), hearError, (b) => { $('#file').disabled = b; $('#mic').disabled = b; });
function showHeard(it) {
  const txt = el('a', { className: 'quiet', textContent: 'TXT', download: `${it.name}.txt`, href: URL.createObjectURL(new Blob([it.text], { type: 'text/plain' })) }), srt = el('a', { className: 'quiet', textContent: 'SRT subtitr', href: `/srt/${it.id}` });
  $('#heard').replaceChildren(...(it.segments.length ? [el('div', { className: 'tools' }, button('Matnni nusxalash', 'second', (b) => copy(b, it.text)), txt, srt), el('ol', { className: 'segs' }, ...it.segments.map((s) => el('li', {}, el('time', { textContent: clock(s.start) }), el('span', { textContent: s.text }))))] : [el('p', { className: 'empty', textContent: 'Bu audioda nutq topilmadi.' })]));
}
const transcribe = (blob, name) => hearRun(async (signal, onProgress) => {
  let buf; try { buf = await new OfflineAudioContext(1, 1, 16000).decodeAudioData(await blob.arrayBuffer()); } catch { throw new Error('Bu faylni ochib boʻlmadi. Boshqa formatda urinib koʻring.'); }
  if (buf.duration > 3600) throw new Error('Audio bir soatdan uzun. Uni boʻlaklarga boʻling.');
  const mono = new Float32Array(buf.length); for (let c = 0; c < buf.numberOfChannels; c++) { const d = buf.getChannelData(c); for (let i = 0; i < d.length; i++) mono[i] += d[i] / buf.numberOfChannels; }
  showHeard(await job(`/api/transcribe?${new URLSearchParams({ lang: hearLang.value, name })}`, { method: 'POST', body: mono, signal }, onProgress));
});
$('#file').onchange = (e) => { const f = e.target.files[0]; e.target.value = ''; if (f) transcribe(f, f.name); };
const drop = $('#drop'); for (const t of ['dragover', 'dragleave', 'drop']) drop.addEventListener(t, (e) => { e.preventDefault(); drop.classList.toggle('over', t === 'dragover'); if (t === 'drop' && e.dataTransfer.files[0]) transcribe(e.dataTransfer.files[0], e.dataTransfer.files[0].name); });
let recorder;
$('#mic').onclick = async () => {
  if (recorder) return recorder.stop(); hearError.textContent = '';
  let stream; try { stream = await navigator.mediaDevices.getUserMedia({ audio: true }); } catch { hearError.textContent = 'Mikrofonga ruxsat berilmadi yoki mikrofon topilmadi.'; return; }
  const chunks = []; recorder = new MediaRecorder(stream); recorder.ondataavailable = (e) => chunks.push(e.data);
  recorder.onstop = () => { for (const t of stream.getTracks()) t.stop(); recorder = null; $('#mic').textContent = 'Mikrofondan yozish'; transcribe(new Blob(chunks, { type: chunks[0]?.type }), `Yozuv ${new Date().toLocaleString('de')}`); };
  recorder.start(); $('#mic').textContent = 'Yozishni tugatish';
};

// ---------- the user's own voice
const READ = {
  uz: 'Salom! Men hozir oʻz ovozimni yozib olyapman va undan shu ilovada nusxa olinishiga roziman. Bugun havo juda yaxshi, koʻchada bolalar oʻynayapti, qushlar sayrayapti. Choy damlab, yaqinlarim bilan suhbatlashishni yaxshi koʻraman. Siz-chi, boʻsh vaqtingizda nima qilasiz? Menimcha, har kuni ozgina yangi narsa oʻrganish kerak. Shoshilmasdan, xotirjam, lekin har kuni!',
  de: 'Hallo! Ich nehme gerade meine eigene Stimme auf und bin einverstanden, dass diese App sie nachbildet. Heute ist das Wetter richtig schön, draußen spielen Kinder und die Vögel singen. Ich trinke gern Tee und unterhalte mich dabei mit meiner Familie. Und Sie, was machen Sie in Ihrer Freizeit? Ich finde, man sollte jeden Tag ein bisschen Neues lernen. Ganz in Ruhe, aber jeden Tag!',
  en: 'Hello! I am recording my own voice right now, and I agree that this app may copy it. The weather is lovely today, children are playing outside and the birds are singing. I like making tea and talking with the people close to me. What about you, what do you do in your free time? I think we should learn something new every day. Slowly and calmly, but every single day!',
  ru: 'Привет! Сейчас я записываю свой голос и согласен, чтобы это приложение сделало его копию. Сегодня прекрасная погода, на улице играют дети и поют птицы. Я люблю заварить чай и поговорить с близкими. А вы, что вы делаете в свободное время? Мне кажется, каждый день нужно узнавать что-то новое. Не торопясь, спокойно, но каждый день!',
};
const { SAMPLE, checkSample, wav } = await import('/wave.mjs');
let taken, ownRec, ticking; // taken: { bytes, text }
const ownError = $('#ownForm .error'), readLang = langSelect($('#readLang'), Object.keys(READ), 'uz');
const showPassage = () => { $('#passage').textContent = READ[readLang.value]; }; readLang.onchange = showPassage; showPassage();
/** Any recording → at most 30 s of mono WAV with quiet ends cut off. */
async function toSample(blob) {
  let buf; try { buf = await new OfflineAudioContext(1, 1, 24000).decodeAudioData(await blob.arrayBuffer()); } catch { throw new Error('Bu audioni ochib boʻlmadi. Boshqa fayl tanlang.'); }
  const x = new Float32Array(buf.length); for (let c = 0; c < buf.numberOfChannels; c++) { const d = buf.getChannelData(c); for (let i = 0; i < d.length; i++) x[i] += d[i] / buf.numberOfChannels; }
  let a = 0, b = x.length - 1; while (a < b && Math.abs(x[a]) < 0.015) a++; while (b > a && Math.abs(x[b]) < 0.015) b--;
  a = Math.max(0, a - 2400); b = Math.min(x.length, b + 4800); const cut = b - a > SAMPLE.max * 24000;
  const bytes = wav(x.subarray(a, cut ? a + SAMPLE.max * 24000 : b), 24000); checkSample(bytes); return { bytes, cut };
}
async function take(blob, text, fromFile) {
  ownError.textContent = ''; taken = null; $('#heardSample').hidden = true;
  try {
    const s = await toSample(blob); taken = { bytes: s.bytes, text: s.cut ? '' : text };
    $('#saidBox').hidden = !fromFile || s.cut; $('#said').value = '';
    URL.revokeObjectURL($('#sampleAudio').src); $('#sampleAudio').src = URL.createObjectURL(new Blob([s.bytes], { type: 'audio/wav' })); $('#heardSample').hidden = false;
  } catch (e) { ownError.textContent = e.message; }
}
$('#rec').onclick = async () => {
  if (ownRec) return ownRec.stop(); ownError.textContent = ''; audio.pause();
  let stream; try { stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: false, noiseSuppression: true, autoGainControl: true } }); } catch { ownError.textContent = 'Mikrofonga ruxsat berilmadi yoki mikrofon topilmadi.'; return; }
  const chunks = [], text = READ[readLang.value], from = Date.now(); ownRec = new MediaRecorder(stream); ownRec.ondataavailable = (e) => chunks.push(e.data);
  const tick = () => { const s = (Date.now() - from) / 1000; $('#clock').textContent = `${clock(s)} / ${clock(SAMPLE.max)}`; if (s >= SAMPLE.max) ownRec?.stop(); };
  ownRec.onstop = () => { clearInterval(ticking); for (const t of stream.getTracks()) t.stop(); const whole = (Date.now() - from) / 1000 < SAMPLE.max; ownRec = null; readLang.disabled = false; $('#rec').textContent = 'Qaytadan yozish'; $('#rec').classList.remove('on'); $('#clock').textContent = 'yozildi'; take(new Blob(chunks, { type: chunks[0]?.type }), whole ? text : '', false); };
  ownRec.start(); tick(); ticking = setInterval(tick, 200); readLang.disabled = true; $('#rec').textContent = 'Yozishni tugatish'; $('#rec').classList.add('on');
};
$('#sampleFile').onchange = (e) => { const f = e.target.files[0]; e.target.value = ''; if (f) take(f, '', true); };
const base64 = async (bytes) => new Promise((ok) => { const r = new FileReader(); r.onload = () => ok(r.result.split(',')[1]); r.readAsDataURL(new Blob([bytes])); });
$('#ownForm').onsubmit = async (e) => {
  e.preventDefault(); const stop = (m, at) => { ownError.textContent = m; at?.focus(); };
  if (!taken) return stop('Avval matnni oʻqib yozing yoki audio tanlang.', $('#rec'));
  if (!$('#ownName').value.trim()) return stop('Ovozga nom bering.', $('#ownName'));
  if (!$('#consent').checked) return stop('Rozilikni belgilang: birovning ovozidan ruxsatsiz nusxa olib boʻlmaydi.', $('#consent'));
  ownError.textContent = ''; $('#ownSave').disabled = true;
  try {
    const r = await fetch('/api/voices', { method: 'POST', body: JSON.stringify({ name: $('#ownName').value, text: $('#said').value.trim() || taken.text, consent: true, audio: await base64(taken.bytes) }) }), v = await r.json(); if (!r.ok) throw new Error(v.error);
    state.voices.unshift(v); prefs.cloud = v.id; setMode('cloud'); drawOwn();
    taken = null; $('#ownForm').reset(); $('#heardSample').hidden = true; $('#saidBox').hidden = true; $('#rec').textContent = 'Yozishni boshlash'; $('#clock').textContent = 'taxminan 25 soniya';
  } catch (x) { stop(x instanceof TypeError ? 'Ohang bilan aloqa uzildi.' : x.message); }
  $('#ownSave').disabled = false;
};
$('#ownForm').oninput = () => { ownError.textContent = ''; };
const ownAudio = new Audio();
function drawOwn() {
  const list = state.voices.filter((v) => v.own); $('#ownTitle').hidden = !list.length;
  $('#ownList').replaceChildren(...list.map((v) => el('li', {}, el('p', { textContent: v.name }), el('small', { textContent: `Namuna ${clock(v.seconds)}` }), el('div', { className: 'tools' },
    button('Shu ovozda gapirtirish', 'second', () => { prefs.cloud = v.id; setMode('cloud'); location.hash = 'ovoz'; }),
    button('Namuna', 'quiet', async () => { ownAudio.src = phone ? await phone.url(`/sample/${v.id}`) : `/sample/${v.id}`; ownAudio.play().catch(() => {}); }),
    button('Oʻchirish', 'quiet', async () => { if (!confirm(`«${v.name}» ovozi va namunasi oʻchirilsinmi?`)) return; const r = await fetch(`/api/voices/${v.id}`, { method: 'DELETE' }).catch(() => null); if (r?.ok) { state.voices = state.voices.filter((x) => x !== v); drawMode(); drawOwn(); } })))));
}
drawOwn();

// ---------- history
function drawList() {
  const q = $('#find').value.trim().toLowerCase(), hit = items.filter((i) => !q || `${i.text} ${i.name ?? ''}`.toLowerCase().includes(q));
  $('#list').replaceChildren(...(hit.length ? hit.slice(0, 300).map((it) => {
    const day = new Date(it.at).toLocaleString('de', { dateStyle: 'short', timeStyle: 'short' }), del = button('Oʻchirish', 'quiet', async () => { if (!confirm('Bu yozuv butunlay oʻchirilsinmi?')) return; const r = await fetch(`/api/history/${it.id}`, { method: 'DELETE' }).catch(() => null); if (r?.ok) { items = items.filter((x) => x !== it); drawList(); } });
    const meta = it.kind === 'audio' ? `${it.voices.map(voiceName).join(', ')}; ${NAMES[it.lang] ?? it.lang}; ${clock(it.seconds)}; ${it.format.toUpperCase()}; ${day}` : `Audiodan matn: ${it.name}; ${clock(it.seconds)}; ${day}`;
    const tools = it.kind === 'audio' ? [button('Tinglash', 'second', () => load(it, true)), phone ? button('Ulashish', 'quiet', () => phone.share(it)) : el('a', { className: 'quiet', textContent: 'Yuklab olish', href: `/audio/${it.id}?download` })] : [button('Ochish', 'second', () => { showHeard(it); location.hash = 'matn'; })];
    return el('li', {}, el('p', { textContent: it.text || '(nutq topilmadi)' }), el('small', { textContent: meta }), el('div', { className: 'tools' }, ...tools, del));
  }) : [el('li', { className: 'empty', textContent: q ? 'Hech narsa topilmadi.' : 'Hali yozuv yoʻq. Yaratgan ovozlaringiz shu yerda saqlanadi.' })]));
}
$('#find').oninput = drawList;

// ---------- API page
const curl = `curl -X POST ${location.origin}/api/tts -o salom.mp3 -d "{\\"text\\": \\"Guten Morgen!\\", \\"voice\\": \\"F1\\", \\"lang\\": \\"de\\"}"`;
$('#curl').textContent = curl; $('#copyCurl').onclick = (e) => copy(e.target, curl);
$('#voiceIds').textContent = `kalitsiz: ${state.voices.filter((v) => !v.cloud).map((v) => `${v.id} (${v.name})`).join(', ')}. Tabiiy, kalit bilan: ${state.voices.filter((v) => v.cloud).map((v) => v.id).join(', ')}`; $('#langIds').textContent = `uz (faqat tabiiy ovozlar), ${state.langs.join(', ')}`;

function go() {
  const id = [...document.querySelectorAll('nav a')].some((x) => x.hash === location.hash) ? location.hash.slice(1) : 'ovoz';
  for (const s of document.querySelectorAll('main > section')) s.hidden = s.id !== id;
  for (const a of document.querySelectorAll('nav a')) a.hash === `#${id}` ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current');
  if (id === 'tarix') drawList(); if (ownRec && id !== 'ovozim') ownRec.stop(); scrollTo(0, 0);
}
addEventListener('hashchange', go); go(); document.body.dataset.ready = '1';
