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
const prefs = { lang: 'de', mood: 'oddiy', direction: '', pause: 0, cut: true, even: true, mode: state.key ? 'cloud' : 'local', local: 'F1', cloud: 'Sulafat', style: 'suhbat', speed: 1, steps: 12, cast: {}, ...store.get('ohang-2') };
if (phone) prefs.mode = 'cloud'; prefs.speed = Math.min(1.3, Math.max(0.8, prefs.speed));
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

// ---------- settings, shared by speech and dialogue
const { parseDialogue: parse } = await import('/text.mjs');
const { createStudio } = await import('./studio.js');
const STYLE_NAMES = { suhbat: 'Suhbatdosh', hikoya: 'Xotirjam hikoya', reels: 'Energiyali (Reels/Shorts)', yangilik: 'Jiddiy yangiliklar', reklama: 'Reklama', ustoz: 'Ustoz' };
const MOOD_NAMES = { oddiy: 'Uslubga mos', quvnoq: 'Quvnoq', hayajonli: 'Hayajonli', samimiy: 'Samimiy', jiddiy: 'Jiddiy', sirli: 'Sirli', gamgin: 'Gʻamgin' };
const PAUSES = [[0, 'Tabiiy'], ...[0.2, 0.4, 0.6, 0.8, 1, 1.5, 2].map((v) => [v, `${String(v).replace('.', ',')} soniya`])];
const findVoice = (id) => state.voices.find((v) => v.id === id);
const studio = createStudio({ fetch, voice: findVoice, saved: (it, p) => { const i = items.findIndex((x) => x.id === it.id); if (i < 0) items.unshift(p); else items[i] = p; } });
const open = { ovoz: null, dialog: null }; // the project shown under each script
const panels = [], AREA = { ovoz: '#text', dialog: '#script' };
const settings = () => ({ style: prefs.style, mood: prefs.mood, direction: prefs.direction.trim(), speed: prefs.speed, pause: prefs.pause, steps: prefs.steps, cut: prefs.cut, even: prefs.even });
const options = (sel, pairs) => { sel.append(...pairs.map(([v, t]) => new Option(t, v))); return sel; };
const field = (label, input) => el('label', { className: 'field' }, label, input);

for (const form of document.querySelectorAll('.side[data-for]')) {
  const tab = form.dataset.for, dialog = tab === 'dialog', p = { tab, dialog, inputs: {} };
  const bind = (key, input, read = (i) => i.value, after) => { p.inputs[key] = input; input.addEventListener('input', () => { prefs[key] = read(input); keep(); sync(); after?.(); }); return input; };
  const slide = (label, key, min, max, step, after) => { const out = el('output'), i = bind(key, el('input', { type: 'range', min, max, step }), (x) => Number(x.value), after); p.inputs[`${key}Out`] = out; return el('label', { className: 'field' }, el('span', {}, label, out), i); };
  const tick = (label, key) => el('label', { className: 'check' }, bind(key, el('input', { type: 'checkbox' }), (i) => i.checked, remix), el('span', { textContent: label }));
  p.lang = langSelect(el('select'), ordered, prefs.lang); p.lang.onchange = () => setLang(p.lang.value);
  p.who = el('fieldset'); p.engine = el('fieldset', { className: 'switch' }); p.keyBox = el('div', { className: 'keybox' }); p.presets = el('fieldset', { className: 'presets' });
  p.styleBox = field('Uslub', bind('style', options(el('select'), Object.entries(STYLE_NAMES))));
  p.moodBox = field('Ohang', bind('mood', options(el('select'), Object.entries(MOOD_NAMES))));
  p.directionBox = field('Uslub koʻrsatmasi', bind('direction', el('input', { type: 'text', maxLength: 300, placeholder: 'Masalan: oxirgi gapni sekinroq ayt' })));
  p.quality = slide('Sifat', 'steps', 4, 20, 1);
  p.name = el('input', { type: 'text', maxLength: 80, autocomplete: 'off', placeholder: 'Ixtiyoriy' });
  p.estimate = el('p', { className: 'estimate' }); p.error = el('p', { className: 'error', role: 'alert' });
  p.go = el('button', { className: 'go', textContent: 'Ovoz yaratish' }); p.trial = el('button', { type: 'button', className: 'second', textContent: 'Faqat 1-gapni sinash' }); p.trial.onclick = () => make(p, true);
  p.bar = el('progress', { max: 1, value: 0, ariaLabel: 'Jarayon' }); p.stop = el('button', { type: 'button', className: 'quiet', textContent: 'Toʻxtatish' }); p.stop.onclick = () => p.ctl?.abort();
  p.run = el('div', { className: 'run', hidden: true }, p.bar, p.stop); p.buttons = el('div', { className: 'buttons' }, p.trial, p.go);
  form.append(p.engine, p.keyBox, p.presets, p.who, el('div', { className: 'pair' }, field('Matn tili', p.lang), p.styleBox), el('div', { className: 'pair' }, p.moodBox, field('Gaplar orasidagi pauza', bind('pause', options(el('select'), PAUSES), (i) => Number(i.value), remix))), p.directionBox,
    el('div', { className: 'pair' }, slide('Tezlik', 'speed', 0.8, 1.3, 0.05, remix), p.quality), el('div', {}, tick('Bosh va oxirdagi jimlikni kesish', 'cut'), tick('Ovoz balandligini tenglashtirish', 'even')), field('Loyiha yoki video nomi', p.name),
    el('div', { className: 'act' }, p.estimate, p.error, p.run, p.buttons));
  form.onsubmit = (e) => { e.preventDefault(); make(p, false); };
  p.out = $(`#out-${tab}`); panels.push(p);
}
/** Puts the stored settings into both panels. */
function sync() {
  for (const { inputs: i } of panels) {
    for (const k of ['style', 'mood', 'pause', 'speed', 'steps', 'direction']) if (i[k].value !== String(prefs[k]) && i[k] !== document.activeElement) i[k].value = prefs[k];
    i.cut.checked = prefs.cut; i.even.checked = prefs.even; i.speedOut.textContent = `${prefs.speed.toFixed(2)}×`; i.stepsOut.textContent = prefs.steps < 8 ? 'tez' : prefs.steps < 14 ? 'yaxshi' : 'puxta';
  }
  reckon();
}
document.addEventListener('keydown', (e) => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) document.querySelector('section:not([hidden]) form[data-for]')?.requestSubmit(); });

const usable = () => state.voices.filter((v) => v.cloud === (prefs.mode === 'cloud'));
function setLang(l) { prefs.lang = l; keep(); for (const p of panels) p.lang.value = l; if (l === 'uz' && prefs.mode === 'local') setMode('cloud'); reckon(); }
function setMode(m) { prefs.mode = m; if (m === 'local' && prefs.lang === 'uz') { prefs.lang = 'de'; for (const p of panels) p.lang.value = 'de'; } keep(); drawMode(); }
function drawMode() {
  const cloud = prefs.mode === 'cloud';
  for (const p of panels) {
    p.engine.hidden = !!phone; p.styleBox.hidden = p.moodBox.hidden = p.directionBox.hidden = !cloud; p.quality.hidden = cloud;
    p.engine.replaceChildren(el('legend', { className: 'sr', textContent: 'Ovoz turi' }), ...[['cloud', 'Tabiiy'], ['local', 'Kalitsiz']].map(([v, t]) => { const r = el('input', { type: 'radio', name: `mode-${p.dialog}`, checked: v === prefs.mode }); r.onchange = () => { setMode(v); $(`input:checked`, p.engine).focus(); }; return el('label', {}, r, t); }));
    drawKey(p, cloud);
  }
  drawVoices(); delete panels.find((p) => p.dialog).who.dataset.names; drawCast(); drawPresets(); sync();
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
    try { const r = await fetch('/api/key', { method: 'PUT', body: JSON.stringify({ key: input.value }) }), j = await r.json(); if (!r.ok) throw new Error(j.error); state.key = j.key; state.engines.openrouter = j.key === 'openrouter'; drawMode(); drawEngines(); drawOwn(); }
    catch (e) { err.textContent = e instanceof TypeError ? 'Ohang bilan aloqa uzildi.' : e.message; b.disabled = false; b.textContent = 'Ulash'; }
  });
  input.onkeydown = (e) => { if (e.key === 'Enter') { e.preventDefault(); save.click(); } };
  p.keyBox.replaceChildren(el('label', { className: 'field' }, 'OpenRouter yoki Google AI Studio kaliti', input), save, err, el('p', { className: 'hint', textContent: 'Kalit faqat shu qurilmada saqlanadi. Matn oʻqish uchun Google ovoz xizmatiga yuboriladi. Oʻz ovozingizning kaliti «Ovozim» boʻlimida ulanadi.' }));
}
function drawVoices() { // voices for plain speech
  const { who } = panels.find((p) => !p.dialog), grid = el('div', { className: 'voices' });
  for (const v of usable()) { const r = el('input', { type: 'radio', name: 'voice', value: v.id, checked: v.id === prefs[prefs.mode] }); r.onchange = () => { prefs[prefs.mode] = v.id; keep(); ownNote(); }; grid.append(el('label', { className: 'voice', title: v.own ? `${v.name}, oʻz ovozingiz` : `${v.name}, ${v.gender} ovozi` }, r, glyph(v.id), v.name)); }
  if (!usable().some((v) => v.id === prefs[prefs.mode])) { prefs[prefs.mode] = usable()[0].id; keep(); return drawVoices(); }
  who.replaceChildren(el('legend', { textContent: 'Ovoz' }), grid, ...(prefs.mode === 'cloud' && !state.voices.some((v) => v.own) ? [el('a', { className: 'quiet', href: '#ovozim', textContent: 'Oʻz ovozimni qoʻshish' })] : [])); ownNote();
}
function ownNote() { const p = panels.find((x) => !x.dialog); p.styleBox.hidden = prefs.mode !== 'cloud' || !!findVoice(prefs.cloud)?.own; reckon(); } // a copied voice keeps the manner of its sample
const speakers = () => [...new Set(parse($('#script').value).map((t) => t.speaker))];
const cast = (name) => { const list = usable(), own = list.find((v) => v.id === prefs.cast[`${prefs.mode}:${name}`]); if (own) return own.id; const i = Math.max(0, speakers().indexOf(name)), pool = list.filter((v) => !v.own && v.gender === (i % 2 ? 'erkak' : 'ayol')); return pool[(i >> 1) % pool.length].id; };
function drawCast() {
  const { who } = panels.find((p) => p.dialog), names = speakers();
  if (who.dataset.names === names.join('\n') && who.childElementCount) return; who.dataset.names = names.join('\n');
  who.replaceChildren(el('legend', { textContent: 'Kim qaysi ovozda' }), ...(names.length ? names.map((n) => {
    const s = el('select', { ariaLabel: `${n} ovozi` }, ...usable().map((v) => new Option(`${v.name} (${v.gender})`, v.id, false, v.id === cast(n)))); s.onchange = () => { prefs.cast[`${prefs.mode}:${n}`] = s.value; keep(); reckon(); };
    return el('div', { className: 'cast' }, el('span', { textContent: n, title: n }), s);
  }) : [el('p', { className: 'hint', textContent: 'Dialog yozsangiz, ismlar shu yerda chiqadi.' })]));
}
for (const [id, key] of [['#text', 'ohang-text'], ['#script', 'ohang-script']]) { const a = $(id); a.value = store.get(key, ''); a.addEventListener('input', () => { store.set(key, a.value); count(); drawCast(); reckon(); }); }
function count() { const n = $('#text').value.length; $('#count').textContent = `${n.toLocaleString('de')} / ${state.maxText.toLocaleString('de')} belgi`; $('#count').style.color = n > state.maxText ? 'var(--red)' : ''; }
const fill = (a, v) => { if (a.value.trim() && !confirm('Yozilgan matn oʻrniga namuna qoʻyilsinmi?')) return; a.value = v; a.dispatchEvent(new Event('input')); };
$('#sample').onclick = () => { if (!SAMPLES[prefs.lang]) setLang('de'); fill($('#text'), SAMPLES[prefs.lang]); };
$('#sample2').onclick = () => { if (prefs.lang === 'uz') return fill($('#script'), DIALOG_UZ); setLang('de'); fill($('#script'), DIALOG); };

// ---------- favourite settings
function drawPresets() {
  const list = store.get('ohang-presets', []);
  for (const p of panels) {
    const name = el('input', { type: 'text', maxLength: 30, placeholder: 'Sozlama nomi', ariaLabel: 'Sozlama nomi' }), box = el('div', { className: 'tools', hidden: true }, name);
    const save = () => { const n = name.value.trim(); if (!n) return name.focus(); store.set('ohang-presets', [...list.filter((x) => x.name !== n), { name: n, mode: prefs.mode, voice: prefs[prefs.mode], lang: prefs.lang, ...settings() }]); drawPresets(); };
    name.onkeydown = (e) => { if (e.key === 'Enter') { e.preventDefault(); save(); } }; box.append(button('Saqlash', 'second', save));
    p.presets.replaceChildren(el('legend', { textContent: 'Sevimli sozlamalar' }), el('div', { className: 'chips' }, ...list.map((x) => el('span', { className: 'chip' },
      button(x.name, 'chip-go', () => usePreset(x)), Object.assign(button('×', 'chip-x', () => { if (!confirm(`«${x.name}» sozlamasi oʻchirilsinmi?`)) return; store.set('ohang-presets', list.filter((y) => y !== x)); drawPresets(); }), { ariaLabel: `${x.name} sozlamasini oʻchirish` }))),
    button('Hozirgisini saqlash', 'quiet', () => { box.hidden = !box.hidden; if (!box.hidden) name.focus(); })), box);
  }
}
function usePreset({ name, mode, voice, lang, ...set }) {
  Object.assign(prefs, set, { lang: lang ?? prefs.lang, mode: phone ? 'cloud' : mode }); if (findVoice(voice)) prefs[mode] = voice; else panels[0].error.textContent = `«${name}» sozlamasidagi ovoz endi yoʻq, boshqasini tanlang.`;
  for (const p of panels) p.lang.value = prefs.lang; keep(); drawMode(); remix();
}

// ---------- pronunciation list, kept in this browser
let words = store.get('ohang-words', []);
function drawWords() {
  for (const box of document.querySelectorAll('.dict')) {
    const row = ([from, to], i) => {
      const a = el('input', { type: 'text', value: from, placeholder: 'Yozilishi: iPhone', ariaLabel: 'Yozilishi' }), b = el('input', { type: 'text', value: to, placeholder: 'Oʻqilishi: ayfon', ariaLabel: 'Oʻqilishi' });
      a.oninput = b.oninput = () => { words[i] = [a.value, b.value]; store.set('ohang-words', words); reckon(); };
      return el('div', { className: 'word' }, a, b, Object.assign(button('×', 'chip-x', () => { words.splice(i, 1); store.set('ohang-words', words); drawWords(); reckon(); }), { ariaLabel: 'Qatorni oʻchirish' }));
    };
    box.querySelector('.words').replaceChildren(...words.map(row), button('Soʻz qoʻshish', 'quiet', () => { words.push(['', '']); drawWords(); box.querySelector('.word:last-of-type input')?.focus(); }));
    box.querySelector('summary').textContent = `Talaffuz lugʻati${words.length ? ` (${words.length})` : ''}`;
  }
}

// ---------- what it will take
const cost = (d) => (d < 0.01 ? `${Math.max(0.1, d * 100).toFixed(1).replace('.', ',')} sent` : d < 1 ? `${Math.round(d * 100)} sent` : `${d.toFixed(2).replace('.', ',')} dollar`);
const turnsOf = (p) => (p.dialog ? parse($('#script').value).map((t) => ({ ...t, voice: cast(t.speaker) })) : [{ text: $('#text').value, voice: prefs[prefs.mode] }]);
const draft = (p) => studio.draft({ tab: p.tab, name: p.name.value.trim(), text: $(AREA[p.tab]).value, turns: turnsOf(p), lang: prefs.lang, set: settings(), dict: words });
let reckoning;
function reckon() { clearTimeout(reckoning); reckoning = setTimeout(() => {
  const p = panels.find((x) => !$(`#${x.tab}`).hidden); if (!p) return;
  const text = $(AREA[p.tab]).value, d = text.trim() && text.length <= state.maxText ? draft(p) : null, e = d?.chunks.length ? studio.estimate(d, open[p.tab]) : null;
  p.estimate.textContent = e ? `Taxminan ${clock(e.seconds)}, ${e.chunks} boʻlak${e.fresh < e.chunks ? ` (${e.fresh} tasi yangi)` : ''}, ${prefs.mode === 'local' ? 'bepul' : [e.credits && `~${e.credits.toLocaleString('de')} ElevenLabs krediti`, e.dollars && (state.key === 'gemini' && !d.chunks.some((c) => findVoice(c.voice)?.own) ? 'narxi Google tarifi boʻyicha' : `~${cost(e.dollars)}`)].filter(Boolean).join(' va ') || 'yangi boʻlak yoʻq'}` : '';
  const say = $('.say', $(`#${p.tab}`)); say.textContent = d ? d.chunks.slice(0, 4).map((c) => c.say).join(' ').slice(0, 900) : 'Matn yozsangiz, bu yerda raqam va qisqartmalar qanday oʻqilishi koʻrinadi.';
}, 250); }

// ---------- making speech
const freeze = (p, on) => { p.run.hidden = !on; p.buttons.hidden = on; p.estimate.hidden = on; if (on) { p.error.textContent = ''; p.bar.value = 0; } };
/** One job at a time in a panel; shows what went wrong in words. */
async function busy(p, work) {
  if (p.ctl) return; p.ctl = new AbortController(); freeze(p, true);
  try { return await work(p.ctl.signal); }
  catch (e) { if (e.name !== 'AbortError') p.error.textContent = e instanceof TypeError ? 'Ohang bilan aloqa uzildi. Dastur oynasi ochiqmi?' : e.message; }
  finally { p.ctl = null; freeze(p, false); drawProject(p); reckon(); }
}
async function make(p, trial) {
  const area = $(AREA[p.tab]); p.error.textContent = ''; if (p.ctl) return;
  if (prefs.mode === 'cloud') for (const t of turnsOf(p)) {
    const v = findVoice(t.voice);
    if (v?.own && !state.engines[v.engine]) { p.error.textContent = `«${v.name}» ovozi uchun ${ENGINE[v.engine].name} kaliti kerak. Uni «Ovozim» boʻlimida ulang.`; return; }
    if (!v?.own && !state.key) { p.error.textContent = 'Avval API kalitni kiriting.'; $('input', p.keyBox)?.focus(); return; }
  }
  if (!area.value.trim()) { p.error.textContent = 'Avval matn yozing.'; area.focus(); return; }
  if (area.value.length > state.maxText) { p.error.textContent = `Matn juda uzun: chegara ${state.maxText.toLocaleString('de')} belgi.`; return; }
  const d = draft(p); if (!d.chunks.length) { p.error.textContent = 'Oʻqiladigan matn yoʻq.'; return; }
  if (trial) {
    const [c] = d.chunks, [bit] = c.bits; d.temp = true; d.name = 'Sinov'; d.chunks = [{ ...c, text: bit.text, say: bit.say, bits: [bit] }];
    return busy(p, async (signal) => { await studio.record(d, [0], watch(p, d, signal)); await present(d, { play: true }); });
  }
  return busy(p, async (signal) => {
    const old = open[p.tab], hit = studio.reusable(d, old); d.name ||= d.text.trim().split(/\s+/).slice(0, 6).join(' ').slice(0, 60);
    await studio.store(d); open[p.tab] = d; drawProject(p); await studio.reuse(d, old, hit); await studio.store(d);
    await complete(p, d, d.chunks.flatMap((c, i) => (c.ready ? [] : [i])), signal, true);
  });
}
const watch = (p, d, signal) => ({ signal, note: (t) => { p.error.textContent = t; }, change: () => { p.bar.value = d.chunks.filter((c) => c.ready && !c.busy).length / d.chunks.length; if (!d.temp) drawProject(p); } });
/** Records chunks, then joins what there is, also after a failure: what has been paid for can be heard. */
async function complete(p, d, list, signal, play) {
  try { await studio.record(d, list, watch(p, d, signal)); } finally { if (d.chunks.some((c) => c.ready)) await present(d, { play: play && !signal.aborted }); }
}
const PROGRESS = (d) => `${d.chunks.filter((c) => c.ready && !c.busy).length} / ${d.chunks.length} boʻlak tayyor`;
function drawProject(p) {
  const d = open[p.tab], missing = d ? d.chunks.flatMap((c, i) => (c.ready && !c.error ? [] : [i])) : []; if (!d) return p.out.replaceChildren();
  const editing = p.out.querySelector('textarea'); if (editing && !p.ctl && editing.dataset.id === d.id) return; // never redraw under the user's hands
  const go = (list) => busy(p, (signal) => { Object.assign(d.set, settings()); return complete(p, d, list, signal, false); }); // with the style chosen now
  p.out.replaceChildren(el('div', { className: 'out-head' }, el('h2', { textContent: d.name }), el('p', { role: 'status', textContent: PROGRESS(d) })), el('progress', { max: d.chunks.length, value: d.chunks.filter((c) => c.ready && !c.busy).length, ariaLabel: 'Tayyor boʻlaklar' }),
    ...(missing.length && !p.ctl ? [button(missing.length === d.chunks.length ? 'Boʻlaklarni yaratish' : `Qolgan ${missing.length} ta boʻlakni yaratish`, 'second', () => go(missing))] : []),
    el('ol', { className: 'chunks' }, ...d.chunks.map((c, i) => {
      const li = el('li', {}), edit = () => {
        const a = el('textarea', { value: c.say, rows: 4, ariaLabel: `${i + 1}-boʻlak qanday oʻqilsin` }); a.dataset.id = d.id; const shut = () => { box.remove(); drawProject(p); };
        const box = el('div', { className: 'edit' }, el('p', { className: 'hint', textContent: 'Qanday eshitilsa, shunday yozing. Subtitrdagi matn oʻzgarmaydi.' }), a, el('div', { className: 'tools' }, button('Shu boʻlakni qayta yaratish', 'second', () => { if (!a.value.trim()) return a.focus(); c.say = a.value.trim().slice(0, 1500); box.remove(); go([i]); }), button('Bekor qilish', 'quiet', shut)));
        for (const x of p.out.querySelectorAll('.edit')) x.remove(); li.append(box); a.focus();
      };
      li.append(el('div', { className: 'chunk' }, el('p', { textContent: `${c.speaker ? `${c.speaker}: ` : ''}${c.text}` }), c.busy ? el('small', { textContent: c.busy === 'now' ? 'Yaratilmoqda' : 'Navbatda' }) : c.error ? el('small', { className: 'bad', textContent: c.error }) : c.ready ? '' : el('small', { textContent: 'Hali yaratilmagan' })),
        el('div', { className: 'tools' }, ...(c.busy || p.ctl ? [] : [...(c.ready ? [button('Tinglash', 'quiet', () => listen(p, d, i))] : []), button(c.ready ? 'Qayta yaratish' : 'Yaratish', 'quiet', () => go([i])), button('Tuzatish', 'quiet', edit)])));
      return li;
    })));
}
const chunkAudio = new Audio();
async function listen(p, d, i) { try { const r = await studio.build(d, { only: [i] }); audio.pause(); URL.revokeObjectURL(chunkAudio.src); chunkAudio.src = URL.createObjectURL(r.blob); await chunkAudio.play(); } catch (e) { p.error.textContent = e.message; } }
// Speed, pauses, trimming and loudness are applied to the ready chunks at once: no request, no cost.
let remixing;
function remix() { clearTimeout(remixing); remixing = setTimeout(async () => {
  const p = panels.find((x) => !$(`#${x.tab}`).hidden), d = p && open[p.tab]; if (!d || p.ctl || !d.chunks.some((c) => c.ready)) return;
  const { speed, pause, cut, even } = settings(); Object.assign(d.set, { speed, pause, cut, even });
  try { await present(d, { stay: true }); } catch (e) { p.error.textContent = e.message; }
}, 500); }

// ---------- player
const audio = $('#audio'), wave = $('#wave'), PLAY = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3l15 9-15 9z"/></svg>', PAUSE = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 3h5v18H5zM14 3h5v18h-5z"/></svg>';
let peaks = [], starts = [], current, loaded = 0; // current: { item, marks } of what is in the player
const slug = (t) => t.replace(/[^\p{L}\p{N}ʻʼ]+/gu, ' ').trim().slice(0, 50).trim() || 'ohang';
const download = (blob, name) => { if (phone) return phone.save(blob, name); const a = el('a', { href: URL.createObjectURL(blob), download: name }); a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 60000); };
function show(item, src, marks = []) { const was = audio.src; current = { item, marks }; $('#player').hidden = false; $('#now').textContent = (item.name || item.text).replace(/\s+/g, ' '); audio.src = src; if (was.startsWith('blob:') && was !== src && !phone) URL.revokeObjectURL(was); $('#saveMenu').hidden = true; $('#saveNote').textContent = ''; draw(); }
/** Joins a project and puts it into the player. */
async function present(d, { play, stay } = {}) {
  const turn = ++loaded, line = () => $(`#out-${d.tab} .out-head p`), long = d.chunks.length > 8 && open[d.tab] === d; let r;
  try { r = await studio.build(d, { progress: (v) => { if (turn !== loaded) throw new DOMException('', 'AbortError'); if (long && line()) line().textContent = `Birlashtirilmoqda: ${Math.round(v * 100)}%`; } }); }
  catch (e) { if (turn !== loaded) return; throw e; } finally { if (long && turn === loaded && line()) line().textContent = PROGRESS(d); }
  if (turn !== loaded) return;
  const at = stay && current?.item.id === d.id && audio.duration ? audio.currentTime / audio.duration : 0, going = stay && !audio.paused; d.seconds = r.seconds;
  ({ peaks, starts } = r); show(d, URL.createObjectURL(r.blob), r.marks); if (at) audio.addEventListener('loadedmetadata', () => { audio.currentTime = at * audio.duration; }, { once: true });
  if (play || going) audio.play().catch(() => {}); studio.store(d)?.catch(() => {});
}
/** A recording from before projects: one finished file. */
async function loadOld(it, play) {
  const turn = ++loaded; peaks = []; starts = []; show(it, phone ? await phone.url(`/audio/${it.id}`) : `/audio/${it.id}`); if (play) audio.play().catch(() => {});
  try {
    const d = (await new OfflineAudioContext(1, 1, 44100).decodeAudioData(await (await fetch(`/audio/${it.id}`)).arrayBuffer())).getChannelData(0), n = 240, w = Math.max(1, Math.floor(d.length / n)); if (turn !== loaded) return;
    peaks = Array.from({ length: n }, (_, i) => { let m = 0; for (let j = i * w; j < (i + 1) * w; j += 8) m = Math.max(m, Math.abs(d[j] ?? 0)); return m; }); draw();
  } catch { /* the bar still works without the picture */ }
}
const load = (it, play) => (it.v === 2 ? present(it, { play }) : loadOld(it, play));
const KINDS = { wav: ['WAV', 'montaj uchun, 48 kHz'], mp3: ['MP3', 'kichik hajm'], srt: ['SRT', 'subtitr'] };
$('#save').onclick = () => {
  const { item } = current, menu = $('#saveMenu'); if (!menu.hidden) { menu.hidden = true; return; }
  menu.replaceChildren(...(item.v === 2 ? ['wav', 'mp3', 'srt'] : [item.format]).map((k) => { const b = button('', 'save-kind', () => saveAs(k)); b.append(el('strong', { textContent: KINDS[k][0] }), el('span', { textContent: KINDS[k][1] })); return b; })); menu.hidden = false; $('button', menu).focus();
};
document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !$('#saveMenu').hidden) { $('#saveMenu').hidden = true; $('#save').focus(); } });
document.addEventListener('pointerdown', (e) => { if (!e.target.closest('.save')) $('#saveMenu').hidden = true; });
async function saveAs(kind) {
  const { item, marks } = current, note = $('#saveNote'), name = `${slug(item.name || item.text)}.${kind}`; $('#saveMenu').hidden = true; $('#save').disabled = true; note.textContent = 'Fayl tayyorlanmoqda';
  try {
    const blob = item.v !== 2 ? await (await fetch(`/audio/${item.id}`)).blob() : kind === 'srt' ? new Blob([studio.subtitles(marks)], { type: 'application/x-subrip' }) : (await studio.build(item, { format: kind, ...(kind === 'wav' && { rate: 48000 }), progress: (v) => { note.textContent = `Fayl tayyorlanmoqda: ${Math.round(v * 100)}%`; } })).blob;
    await download(blob, name); note.textContent = '';
  } catch (e) { note.textContent = `Saqlab boʻlmadi: ${e.message}`; }
  $('#save').disabled = false;
}
function draw() {
  const r = devicePixelRatio, w = wave.clientWidth, h = 40, c = wave.getContext('2d'), css = getComputedStyle(document.documentElement); if (!w) return;
  if (wave.width !== Math.round(w * r)) { wave.width = Math.round(w * r); wave.height = h * r; }
  c.setTransform(r, 0, 0, r, 0, 0); c.clearRect(0, 0, w, h);
  const n = Math.min(peaks.length || 120, Math.floor(w / 4)), at = audio.duration ? audio.currentTime / audio.duration : 0;
  for (let i = 0; i < n; i++) { const p = peaks.length ? Math.max(...peaks.slice(Math.floor((i * peaks.length) / n), Math.floor(((i + 1) * peaks.length) / n) || undefined)) : 0.05, y = Math.max(2, p * h); c.fillStyle = css.getPropertyValue(i / n < at ? '--amber' : '--soft'); c.fillRect((i * w) / n, (h - y) / 2, Math.max(1.5, w / n - 2), y); }
  if (audio.duration) for (const s of starts.slice(1)) { c.fillStyle = css.getPropertyValue('--paper'); c.fillRect((s.at / audio.duration) * w - 2, 0, 1, 5); } // where a chunk begins
  const total = audio.duration || 0; $('#time').textContent = `${clock(audio.currentTime)} / ${clock(total)}`; wave.setAttribute('aria-valuemax', Math.round(total)); wave.setAttribute('aria-valuenow', Math.round(audio.currentTime)); wave.setAttribute('aria-valuetext', clock(audio.currentTime));
}
const icon = () => { $('#play').innerHTML = audio.paused ? PLAY : PAUSE; $('#play').ariaLabel = audio.paused ? 'Ijro' : 'Pauza'; };
$('#play').onclick = () => (audio.paused ? audio.play().catch(() => {}) : audio.pause());
for (const e of ['timeupdate', 'loadedmetadata', 'seeked']) audio.addEventListener(e, draw); for (const e of ['play', 'pause', 'ended']) audio.addEventListener(e, icon); addEventListener('resize', draw); icon(); audio.addEventListener('play', () => chunkAudio.pause());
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
const { SAMPLE, examine, wav } = await import('/wave.mjs');
const { level, trim } = await import('/mix.mjs');
const MORE = {
  uz: 'Kecha bozorga bordim: oʻrik, gʻoʻza yogʻi, non va choy oldim. Sotuvchi kulib, «Yana keling!» dedi. Yoʻlda eski doʻstimni uchratdim, anchagacha gaplashib qoldik. Ishlaring qalay, deb soʻradim. U esa yangi uy qurayotganini, bolalari maktabga chiqqanini aytdi. Rostini aytsam, juda xursand boʻldim! Kechqurun uyga qaytib, qaynoq choy ichdim va kitob oʻqidim. Ertaga yana yangi kun boshlanadi, rejalarim esa koʻp.',
};
// The services that can copy a voice. What they do with it is in clone.mjs, here is only what the user has to know to choose.
const ENGINE = {
  elevenlabs: { name: 'ElevenLabs', max: 120, about: 'Oʻzbek tili rasman qoʻllanadi. Oʻzbekcha uchun eng maʼquli. Nusxa olish pullik tarifda ishlaydi.', where: 'elevenlabs.io, Developers, API Keys. «Text to Speech» va «Voices» ga ruxsat bering', hold: 'sk_…' },
  fish: { name: 'Fish Audio', max: 120, about: 'Ovoz bir marta tayyorlanadi, yozuv siqilmagan holda keladi. Oʻzbek tili rasmiy roʻyxatda topilmadi.', where: 'fish.audio, API Keys', hold: 'Fish Audio kaliti' },
  openrouter: { name: 'OpenRouter', max: 30, about: 'Alohida kalit kerak emas. Ichida Fish Audio S3 Pro ishlaydi, oʻzbekcha talaffuz kafolatlanmagan.', where: '', hold: 'sk-or-v1-…' },
};
prefs.engine ??= ['elevenlabs', 'fish', 'openrouter'].find((e) => state.engines[e]) ?? 'elevenlabs';
let taken, source, ownRec, ticking; // source: { x, rate, text } as recorded; taken: { bytes, noisy } ready to send
const ownError = $('#ownForm .error'), readLang = langSelect($('#readLang'), Object.keys(READ), 'uz');
const passage = () => READ[readLang.value] + (ENGINE[prefs.engine].max > 30 && MORE[readLang.value] ? `\n\n${MORE[readLang.value]}` : '');
const showPassage = () => { const long = passage().length > 600; $('#passage').textContent = passage(); if (!ownRec) $('#clock').textContent = long ? '15 soniya – 1 daqiqa' : 'taxminan 25 soniya'; }; readLang.onchange = showPassage;

// ---------- which service copies the voice, and its key
const sayNote = (m) => { $('#engineNote').textContent = m ?? ''; };
function drawEngines() {
  const e = ENGINE[prefs.engine], on = state.engines[prefs.engine];
  $('#engines').replaceChildren(el('legend', { textContent: 'Nusxa xizmati' }), ...Object.entries(ENGINE).map(([id, x]) => { const r = el('input', { type: 'radio', name: 'engine', checked: id === prefs.engine }); r.onchange = () => { prefs.engine = id; keep(); sayNote(); drawEngines(); showPassage(); if (source) prepare(); }; return el('label', { className: 'engine' }, r, el('span', {}, el('strong', { textContent: x.name }), el('small', { className: state.engines[id] ? 'ok' : '', textContent: state.engines[id] ? 'Ulangan' : 'Kalit yoʻq' }), el('span', { textContent: x.about }))); }));
  const box = $('#engineKey'); if (prefs.engine === 'openrouter') return box.replaceChildren(el('p', { className: 'hint', textContent: on ? 'Tayyor ovozlar bilan bir xil OpenRouter kaliti ishlatiladi.' : 'OpenRouter kalitini «Ovoz» boʻlimida ulang. Google kaliti nusxa olishga yetmaydi.' }));
  if (on) return box.replaceChildren(button(`${e.name} kalitini oʻchirish`, 'quiet', async () => { if (!confirm(`${e.name} kaliti oʻchirilsinmi? Shu xizmatdagi ovozlaringiz kalit qayta ulanguncha gapirmaydi.`)) return; const r = await fetch(`/api/key/${prefs.engine}`, { method: 'DELETE' }).catch(() => null); if (r?.ok) { state.engines = (await r.json()).engines; sayNote(); drawEngines(); drawOwn(); } }));
  const input = el('input', { type: 'password', autocomplete: 'off', spellcheck: false, placeholder: e.hold, ariaLabel: `${e.name} API kaliti` });
  const save = async (b) => {
    if (!input.value.trim()) return input.focus(); b.disabled = true; sayNote('Kalit tekshirilmoqda');
    try { const r = await fetch(`/api/key/${prefs.engine}`, { method: 'PUT', body: JSON.stringify({ key: input.value }) }), j = await r.json(); if (!r.ok) throw new Error(j.error); state.engines = j.engines; drawEngines(); drawOwn(); sayNote(j.note ?? 'Kalit ulandi.'); }
    catch (x) { sayNote(x instanceof TypeError ? 'Ohang bilan aloqa uzildi.' : x.message); b.disabled = false; }
  };
  const go = button('Ulash', 'second', save); input.onkeydown = (x) => { if (x.key === 'Enter') { x.preventDefault(); save(go); } };
  box.replaceChildren(el('div', { className: 'tools' }, input, go), el('p', { className: 'hint', textContent: `Kalit qayerda: ${e.where}. U shu qurilmada saqlanadi.` }));
}

// ---------- the sample: recorded or chosen, made mono, cleaned of rumble, cut, levelled, measured
const RATE = 44100;
async function open44(blob) {
  let buf; try { buf = await new OfflineAudioContext(1, 1, RATE).decodeAudioData(await blob.arrayBuffer()); } catch { throw new Error('Bu audioni ochib boʻlmadi. Boshqa fayl tanlang.'); }
  const room = new OfflineAudioContext(1, buf.length, RATE), from = room.createBufferSource(), low = new BiquadFilterNode(room, { type: 'highpass', frequency: 70 }); // one channel: several are mixed down
  from.buffer = buf; from.connect(low).connect(room.destination); from.start(); return (await room.startRendering()).getChannelData(0);
}
/** Too long: ends at a pause before the limit, never inside a word. */
function shorten(x, max) {
  if (x.length <= max * RATE) return x;
  const w = RATE / 20; let best = max * RATE, low = Infinity;
  for (let i = Math.round(max * RATE * 0.75); i + w < max * RATE; i += w) { let e = 0; for (let j = i; j < i + w; j++) e += x[j] * x[j]; if (e <= low) { low = e; best = i + w / 2; } }
  return x.slice(0, Math.round(best));
}
function prepare() {
  ownError.textContent = ''; taken = null; $('#heardSample').hidden = true; $('#saidBox').hidden = true;
  const whole = trim(source.x, RATE), x = shorten(whole, ENGINE[prefs.engine].max), m = examine({ rate: RATE, samples: x }, ENGINE[prefs.engine].max); // measured before levelling
  if (m.problems.length) { ownError.textContent = m.problems.join(' '); return; }
  const bytes = wav(level(x, RATE, -20), RATE); taken = { bytes, noisy: m.noisy };
  const hints = [...(x.length < whole.length ? [`Namuna ${Math.round(x.length / RATE)} soniyagacha qisqartirildi. Quyidagi matndan ham eshitilmaydigan qismini oʻchiring.`] : $('#said').value.length > m.seconds * 20 ? ['Matnni oxirigacha oʻqimaganga oʻxshaysiz. Quyida faqat aytgan qismingizni qoldiring.'] : []), ...m.hints];
  $('#quality').className = hints.length ? 'quality' : 'quality good'; $('#quality').replaceChildren(el('strong', { textContent: hints.length ? 'Ishlatsa boʻladi' : 'Namuna yaxshi' }), el('span', { textContent: `${Math.round(m.seconds)} soniya, ovoz ${Math.round(m.voice)} dB, shovqin ${m.noise <= -75 ? 'deyarli yoʻq' : `${Math.round(m.noise)} dB`}` }), ...hints.map((h) => el('p', { textContent: h })));
  URL.revokeObjectURL($('#sampleAudio').src); $('#sampleAudio').src = URL.createObjectURL(new Blob([bytes], { type: 'audio/wav' })); $('#heardSample').hidden = false; $('#saidBox').hidden = false;
}
async function take(blob, text) {
  ownError.textContent = ''; source = null; taken = null; $('#said').value = text;
  try { source = { x: await open44(blob) }; prepare(); } catch (e) { ownError.textContent = e.message; }
}
$('#rec').onclick = async () => {
  if (ownRec) return ownRec.stop(); ownError.textContent = ''; audio.pause(); const quiet = $('#denoise').checked;
  let stream; try { stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, sampleRate: { ideal: 48000 }, echoCancellation: quiet, noiseSuppression: quiet, autoGainControl: false } }); } catch { ownError.textContent = 'Mikrofonga ruxsat berilmadi yoki mikrofon topilmadi.'; return; }
  const chunks = [], text = passage(), max = ENGINE[prefs.engine].max, from = Date.now(); ownRec = new MediaRecorder(stream, { audioBitsPerSecond: 256000 }); ownRec.ondataavailable = (e) => chunks.push(e.data); // the browser's own choice is meant for calls
  const tick = () => { const s = (Date.now() - from) / 1000; $('#clock').textContent = `${clock(s)} / ${clock(max)}${s < SAMPLE.good ? ', hali toʻxtatmang' : ''}`; if (s >= max) ownRec?.stop(); };
  ownRec.onstop = () => { clearInterval(ticking); for (const t of stream.getTracks()) t.stop(); ownRec = null; readLang.disabled = false; $('#rec').textContent = 'Qaytadan yozish'; $('#rec').classList.remove('on'); $('#clock').textContent = 'yozildi'; take(new Blob(chunks, { type: chunks[0]?.type }), text); };
  ownRec.start(); tick(); ticking = setInterval(tick, 200); readLang.disabled = true; $('#rec').textContent = 'Yozishni tugatish'; $('#rec').classList.add('on');
};
$('#sampleFile').onchange = (e) => { const f = e.target.files[0]; e.target.value = ''; if (f) take(f, ''); };
const base64 = async (bytes) => new Promise((ok) => { const r = new FileReader(); r.onload = () => ok(r.result.split(',')[1]); r.readAsDataURL(new Blob([bytes])); });
$('#ownForm').onsubmit = async (e) => {
  e.preventDefault(); const stop = (m, at) => { ownError.textContent = m; at?.focus(); };
  if (!state.engines[prefs.engine]) return stop(`Avval ${ENGINE[prefs.engine].name} kalitini ulang.`, $('#engineKey input'));
  if (!taken) return stop(ownError.textContent || 'Avval matnni oʻqib yozing yoki audio tanlang.', $('#rec'));
  if (!$('#ownName').value.trim()) return stop('Ovozga nom bering.', $('#ownName'));
  if (!$('#consent').checked) return stop('Rozilikni belgilang: birovning ovozidan ruxsatsiz nusxa olib boʻlmaydi.', $('#consent'));
  ownError.textContent = ''; $('#ownSave').disabled = true; $('#ownSave').textContent = 'Ovoz tayyorlanmoqda';
  try {
    const r = await fetch('/api/voices', { method: 'POST', body: JSON.stringify({ name: $('#ownName').value, text: $('#said').value.trim(), lang: readLang.value, engine: prefs.engine, noisy: taken.noisy, consent: true, audio: await base64(taken.bytes) }) }), v = await r.json(); if (!r.ok) throw new Error(v.error);
    state.voices.unshift(v); prefs.cloud = v.id; setMode('cloud'); drawOwn();
    taken = source = null; $('#ownForm').reset(); $('#heardSample').hidden = true; $('#saidBox').hidden = true; $('#rec').textContent = 'Yozishni boshlash'; showPassage(); drawEngines(); $('#ownTitle').scrollIntoView({ block: 'start' });
  } catch (x) { stop(x instanceof TypeError ? 'Ohang bilan aloqa uzildi.' : x.message); }
  $('#ownSave').disabled = false; $('#ownSave').textContent = 'Ovozni saqlash';
};
$('#ownForm').addEventListener('input', () => { ownError.textContent = ''; });

// ---------- saved voices
const ownAudio = new Audio();
async function change(v, body, note) {
  note.textContent = 'Ovoz tayyorlanmoqda';
  try { const r = await fetch(`/api/voices/${v.id}`, { method: 'PUT', body: JSON.stringify(body) }), j = await r.json(); if (!r.ok) throw new Error(j.error); state.voices[state.voices.indexOf(v)] = j; drawMode(); drawOwn(); }
  catch (e) { note.textContent = e instanceof TypeError ? 'Ohang bilan aloqa uzildi.' : e.message; }
}
function drawOwn() {
  const list = state.voices.filter((v) => v.own); $('#ownTitle').hidden = !list.length;
  $('#ownList').replaceChildren(...list.map((v) => {
    const note = el('small', { className: 'note', role: 'status' }), more = el('div', { className: 'edit', hidden: true });
    const tell = (e) => { note.textContent = e instanceof TypeError ? 'Ohang bilan aloqa uzildi.' : e.message; };
    const trial = async (b) => { // one short sentence, heard right here
      b.disabled = true; note.textContent = 'Sinov gapi yaratilmoqda';
      try { const lang = READ[v.lang] ? v.lang : 'uz', r = await fetch('/api/tts', { method: 'POST', body: JSON.stringify({ text: TRIAL[lang], voice: v.id, lang, format: 'wav', raw: true }) }); if (!r.ok) throw new Error((await r.json()).error); URL.revokeObjectURL(ownAudio.src); audio.pause(); ownAudio.src = URL.createObjectURL(await r.blob()); await ownAudio.play(); note.textContent = ''; } catch (e) { tell(e); }
      b.disabled = false;
    };
    const edit = async () => {
      if (!more.hidden) { more.hidden = true; return; } let full; try { full = await (await fetch(`/api/voices/${v.id}`)).json(); } catch (e) { return tell(e); }
      const a = el('textarea', { rows: 4, value: full.text ?? '', ariaLabel: 'Namunada aytilgan gaplar' }), s = el('select', { ariaLabel: 'Nusxa xizmati' }); s.append(...Object.entries(ENGINE).map(([id, x]) => new Option(x.name, id, false, id === v.engine)));
      more.replaceChildren(field('Nusxa xizmati', s), field('Namunada aynan nima deyilgan', a), el('div', { className: 'tools' }, button('Saqlash', 'second', () => change(v, { text: a.value, engine: s.value }, note)), button('Bekor qilish', 'quiet', () => { more.hidden = true; }))); more.hidden = false; s.focus();
    };
    return el('li', {}, el('p', { textContent: v.name }), el('small', { textContent: `${ENGINE[v.engine].name}${state.engines[v.engine] ? '' : ' (kalit ulanmagan)'}; namuna ${clock(v.seconds)}${v.said ? '' : '; matni yozilmagan'}` }), el('div', { className: 'tools' },
      button('Sinab koʻrish', 'second', trial), button('Shu ovozda gapirtirish', 'quiet', () => { prefs.cloud = v.id; setMode('cloud'); location.hash = 'ovoz'; }),
      button('Namuna', 'quiet', async () => { audio.pause(); ownAudio.src = phone ? await phone.url(`/sample/${v.id}`) : `/sample/${v.id}`; ownAudio.play().catch(() => {}); }), button('Sozlash', 'quiet', edit),
      button('Oʻchirish', 'quiet', async () => { if (!confirm(`«${v.name}» ovozi va namunasi oʻchirilsinmi?`)) return; const r = await fetch(`/api/voices/${v.id}`, { method: 'DELETE' }).catch(() => null); if (!r?.ok) return; const { left } = await r.json(); if (left) alert(`Ovoz Ohangdan oʻchdi, lekin ${left} hisobidan oʻchirib boʻlmadi. Uni ${left} saytida oʻchiring.`); state.voices = state.voices.filter((x) => x !== v); drawMode(); drawOwn(); })), note, more);
  }));
}
const TRIAL = { uz: 'Salom! Bu mening ovozim. Bugun havo juda yaxshi, kelinglar, birga choy ichamiz.', de: 'Hallo! Das ist meine Stimme. Heute ist das Wetter wirklich schön.', en: 'Hello! This is my voice. The weather is lovely today.', ru: 'Привет! Это мой голос. Сегодня прекрасная погода.' };
showPassage(); drawEngines(); drawOwn();

// ---------- history
/** Opens a saved recording in its editor: text, settings and ready chunks. Chunks that stay the same are not paid for again. */
function reopen(it) {
  const tab = it.v === 2 ? it.tab : it.voices.length > 1 || /^[^\n:]{1,30}: .+\n[^\n:]{1,30}: /.test(it.text) ? 'dialog' : 'ovoz', area = $(AREA[tab]), p = panels.find((x) => x.tab === tab); if (p.ctl) return;
  if (area.value.trim() && area.value !== it.text && !items.some((x) => x.text === area.value) && !confirm('Yozilgan matn saqlanmagan. Uning oʻrniga shu yozuv ochilsinmi?')) return;
  const first = findVoice(it.voices[0]); if (first) { prefs.mode = first.cloud ? 'cloud' : 'local'; if (tab === 'ovoz') prefs[prefs.mode] = first.id; } for (const c of it.chunks ?? []) if (c.speaker && findVoice(c.voice)) prefs.cast[`${prefs.mode}:${c.speaker}`] = c.voice;
  if (it.v === 2) Object.assign(prefs, it.set); prefs.speed = Math.min(1.3, Math.max(0.8, prefs.speed)); prefs.lang = it.lang; for (const x of panels) x.lang.value = it.lang; keep();
  area.value = it.text; store.set(tab === 'ovoz' ? 'ohang-text' : 'ohang-script', it.text); count(); p.name.value = it.name ?? ''; open[tab] = it.v === 2 ? it : null; drawMode(); p.out.replaceChildren(); drawProject(p); location.hash = tab; area.focus();
}
function rename(it) { const n = prompt('Loyiha yoki video nomi', it.name || '')?.trim(); if (!n) return; it.name = n.slice(0, 80); studio.store(it).then(drawList, (e) => alert(e.message)); for (const p of panels) if (open[p.tab] === it) { p.name.value = it.name; drawProject(p); } }
function drawList() {
  const q = $('#find').value.trim().toLowerCase(), hit = items.filter((i) => !q || `${i.name ?? ''} ${i.text}`.toLowerCase().includes(q));
  $('#list').replaceChildren(...(hit.length ? hit.slice(0, 300).map((it) => {
    const day = new Date(it.at).toLocaleString('de', { dateStyle: 'short', timeStyle: 'short' }), ready = it.chunks?.filter((c) => c.ready).length, speech = it.kind === 'audio', fail = (e) => alert(e.message);
    const del = button('Oʻchirish', 'quiet', async () => { if (!confirm('Bu yozuv butunlay oʻchirilsinmi?')) return; const r = await fetch(`/api/history/${it.id}`, { method: 'DELETE' }).catch(() => null); if (r?.ok) { items = items.filter((x) => x.id !== it.id); for (const p of panels) if (open[p.tab]?.id === it.id) { open[p.tab] = null; drawProject(p); } if (current?.item.id === it.id) { audio.pause(); $('#player').hidden = true; } drawList(); } });
    const meta = speech ? `${it.voices.map(voiceName).join(', ')}; ${NAMES[it.lang] ?? it.lang}; ${clock(it.seconds)}; ${it.chunks && ready < it.chunks.length ? `${ready} / ${it.chunks.length} boʻlak tayyor; ` : ''}${day}` : `Audiodan matn: ${it.name}; ${clock(it.seconds)}; ${day}`;
    const tools = speech ? [...(ready === 0 ? [] : [button('Tinglash', 'second', () => load(it, true)?.catch(fail))]), button('Tahrirlash', 'quiet', () => reopen(it)), ...(it.v === 2 ? [button('Nomlash', 'quiet', () => rename(it))] : [])] : [button('Ochish', 'second', () => { showHeard(it); location.hash = 'matn'; })];
    return el('li', {}, el('p', {}, ...(speech && it.name ? [el('strong', { textContent: it.name }), el('br')] : []), it.text || '(nutq topilmadi)'), el('small', { textContent: meta }), el('div', { className: 'tools' }, ...tools, del));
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
  if (id === 'tarix') drawList(); reckon(); if (ownRec && id !== 'ovozim') ownRec.stop(); scrollTo(0, 0);
}
if (phone) $('#save').textContent = 'Ulashish';
count(); drawMode(); drawWords(); addEventListener('hashchange', go); go();
// The bar with the main button floats above the player on a phone: both heights are needed in the styles.
const sizes = new ResizeObserver(() => { const s = document.documentElement.style; s.setProperty('--player-h', `${$('#player').offsetHeight}px`); s.setProperty('--act-h', `${Math.max(0, ...panels.map((p) => p.go.closest('.act').offsetHeight))}px`); });
for (const n of [$('#player'), ...document.querySelectorAll('.act')]) sizes.observe(n);
document.body.dataset.ready = '1';

// XAVFSIZLIK. OpenRouter kaliti brauzerga umuman qaytarilmaydi: kompyuterda uni server oʻzi saqlaydi (data/key.txt), telefonda ilovaning ichki xotirasida (IndexedDB) turadi.
// Kalitni qurilmada, jumladan localStorage yoki IndexedDB da saqlash faqat shaxsiy foydalanish uchun toʻgʻri keladi: sahifaga kirgan har qanday kod uni oʻqiy oladi.
// Loyiha ommaga ochilsa, kalitni sahifaga bermang: soʻrovlar foydalanuvchini tanib, sarfini cheklaydigan backend proxy orqali ketsin. Hozirgi server.mjs bunday proxy emas, u faqat 127.0.0.1 uchun.
