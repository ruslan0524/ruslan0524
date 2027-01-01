import { Chart, BarController, BarElement, LineController, LineElement, PointElement, CategoryScale, LinearScale, Filler, Tooltip } from 'chart.js';
import confetti from 'canvas-confetti';
import * as L from './logic.js';
import * as device from './device.js';
import { icon, drawIcons } from './icons.js';

Chart.register(BarController, BarElement, LineController, LineElement, PointElement, CategoryScale, LinearScale, Filler, Tooltip);
Chart.defaults.font.family = 'Inter Variable, system-ui, sans-serif';

const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const fmt = n => String(n).replace('.', ',');
const RING = 2 * Math.PI * 39;
const DAYS = ['Yak', 'Du', 'Se', 'Cho', 'Pa', 'Ju', 'Sha'];

let state;
try { state = L.normalizeState(JSON.parse(localStorage.getItem(L.STORAGE_KEY))); } catch { state = L.normalizeState(null); }

let tab = 'today', calMonth = new Date(), editing = null, openHist = null, saveWarned = false;
const rest = { end: 0, left: 0, total: 0 };                 // end: clock time, left: seconds while paused
const work = { end: 0, total: 0 };                          // countdown of a timed set in workout mode
const cindy = { end: 0, left: state.cindy.minutes * 60 };
const player = { open: false, exId: null, done: null };

function save() {
  try { localStorage.setItem(L.STORAGE_KEY, JSON.stringify(state)); } catch {
    if (!saveWarned) toast('Xotira toʻlgan: oxirgi oʻzgarish saqlanmadi');
    saveWarned = true;
  }
}
function toast(msg) {
  const el = $('toast');
  el.textContent = msg;
  el.classList.remove('hidden');
  clearTimeout(toast.t);
  toast.t = setTimeout(() => el.classList.add('hidden'), 2800);
}
function party() {
  if (!matchMedia('(prefers-reduced-motion: reduce)').matches) confetti({ particleCount: 85, spread: 65, origin: { y: 0.7 }, zIndex: 70 });
}
let onConfirm = null;
function ask(title, text, ok, fn) {
  $('confirmTitle').textContent = title;
  $('confirmText').textContent = text;
  $('confirmOkBtn').textContent = ok;
  onConfirm = fn;
  $('confirmModal').classList.remove('hidden');
  $('confirmCancelBtn').focus();
}
const hide = id => $(id).classList.add('hidden');
const isOpen = id => !$(id).classList.contains('hidden');
const plan = () => state.plans[state.activePlanId];

/* ---------- clocks: all of them compare with the real time, so a locked screen cannot slow them down ---------- */
const restLeft = () => (rest.end ? (rest.end - Date.now()) / 1000 : rest.left);
const cindyLeft = () => (cindy.end ? Math.max(0, (cindy.end - Date.now()) / 1000) : cindy.left);

function startRest(sec) {
  rest.total = sec; rest.left = 0; rest.end = Date.now() + sec * 1000;
  drawRest();
}
function stopRest() {
  rest.end = rest.left = 0;
  device.restNotification(0);
  drawRest();
}
function pauseRest() {
  if (rest.end) { rest.left = Math.max(1, restLeft()); rest.end = 0; } else if (rest.left) { rest.end = Date.now() + rest.left * 1000; rest.left = 0; }
  drawRest();
}
function drawRest() {
  const on = Boolean(rest.end || rest.left);
  $('timerBanner').classList.toggle('hidden', !on || player.open);
  $('timerDisplay').textContent = L.clock(restLeft());
  $('timerPauseBtn').textContent = rest.end ? 'Pauza' : 'Davom';
  if (player.open) drawPlayer();
}
function signal() {
  if (state.soundEnabled) { device.beep(880); setTimeout(() => device.beep(1175), 220); }
  device.buzz();
}
function tick() {
  if (rest.end) {
    if (Date.now() >= rest.end) {
      const late = Date.now() - rest.end > 2500; // it ended while the app was in the background
      stopRest();
      if (!late) { signal(); if (!player.open) toast('Dam olish tugadi, keyingi yondashuv!'); }
    } else {
      const t = L.clock(restLeft());
      if ($('timerDisplay').textContent !== t) { $('timerDisplay').textContent = t; drawCount(restLeft(), rest.total); }
    }
  }
  if (work.end) {
    if (Date.now() >= work.end) { work.end = 0; signal(); completeSet(); } else drawCount((work.end - Date.now()) / 1000, work.total);
  }
  if (cindy.end) {
    if (Date.now() >= cindy.end) {
      cindy.end = 0; cindy.left = 0;
      signal(); party(); toast('Vaqt tugadi! Natijani saqlang');
      device.awake(player.open);
      renderCindy();
    } else $('cindyTimerDisplay').textContent = L.clock(cindyLeft());
  }
  if (state.sessionDate !== L.dateKey() && !player.open && !cindy.end) newDay();
}
function newDay() {
  const n = L.rollover(state);
  save(); render();
  if (n) toast('Avvalgi kundagi mashq tarixga saqlandi');
}

/* ---------- header and tabs ---------- */
function renderHeader() {
  $('headerDate').textContent = L.formatDateUz(L.dateKey());
  $('streakBadge').textContent = `${L.streak(state)} kun`;
  const b = $('soundToggleBtn');
  b.innerHTML = icon(state.soundEnabled ? 'volume-2' : 'volume-x');
  b.setAttribute('aria-pressed', state.soundEnabled);
  b.classList.toggle('text-slate-500', !state.soundEnabled);
  b.classList.toggle('text-emerald-400', state.soundEnabled);
}
function render() {
  renderHeader();
  ({ today: renderToday, coach: renderCoach, progress: renderProgress, profile: renderProfile })[tab]();
}
function go(name) {
  tab = name;
  document.querySelectorAll('.tab-panel').forEach(p => p.classList.toggle('hidden', p.id !== `tab-${name}`));
  document.querySelectorAll('.nav-btn').forEach(b => {
    const on = b.dataset.tab === name;
    b.classList.toggle('bg-emerald-400/15', on);
    b.classList.toggle('text-emerald-300', on);
    b.classList.toggle('text-slate-400', !on);
    b.setAttribute('aria-current', on ? 'page' : 'false');
  });
  scrollTo(0, 0);
  render();
}

/* ---------- today ---------- */
const TIPS = {
  weight_loss: 'Yondashuvlar orasida 30–45 soniya dam oling, yurak urishi tushib ketmasin.',
  muscle_gain: 'Har bir takrorlashni sekin tushirib bajaring. Oxirgi 2 tasi qiyinroq boʻlsin.',
  endurance: 'Nafasni tekis tuting va tanaffuslarni choʻzib yubormang.',
  general: 'Mashqdan oldin 5 daqiqa yengil isining, bu jarohatdan asraydi.'
};
function renderToday() {
  const s = L.planStats(state, state.activePlanId), p = plan(), name = state.profile.name.trim();
  $('userGreetingHeading').textContent = name ? `Olgʻa, ${name}!` : 'Bugungi mashqni boshlaymiz';
  $('coachGreetingLabel').textContent = p.name;
  $('quickCoachTip').textContent = TIPS[state.profile.goal];
  $('statDoneSets').textContent = p.isAmrap ? `${s.done} aylana` : `${s.done}/${s.total}`;
  $('statEstKcal').textContent = `~${s.kcal}`;
  $('progressPercentLabel').textContent = `${s.pct}%`;
  $('progressBarFill').style.width = `${s.pct}%`;
  $('progressRingCircle').style.strokeDashoffset = RING * (1 - s.pct / 100);
  $('startBtn').classList.toggle('hidden', Boolean(p.isAmrap) || !p.exercises.length);
  $('startLabel').textContent = s.total && s.done === s.total ? 'Natijani saqlash' : s.done ? 'Davom ettirish' : 'Mashqni boshlash';
  renderWater();
  renderCindy();

  const hint = L.suggestPlan(state);
  $('planPills').innerHTML = Object.values(state.plans).map(x => {
    const on = x.id === state.activePlanId;
    const look = !on ? 'font-semibold glass-card text-slate-300' : x.isAmrap ? 'font-extrabold bg-rose-600 text-white' : 'font-extrabold bg-emerald-400 text-slate-950';
    return `<button type="button" data-plan="${esc(x.id)}" aria-pressed="${on}" class="shrink-0 px-4 h-11 rounded-full text-[13px] transition active:scale-95 ${look}">${esc(x.name)}${x.id === hint && !on ? '<span class="text-emerald-300 font-bold ml-1.5">Tavsiya</span>' : ''}</button>`;
  }).join('') + `<button type="button" data-newplan class="shrink-0 px-4 h-11 rounded-full text-[13px] font-semibold border border-dashed border-white/20 text-slate-300 flex items-center gap-1">${icon('plus', 'w-3.5 h-3.5')}Yangi reja</button>`;

  $('addExerciseModalBtn').classList.toggle('hidden', Boolean(p.isAmrap));
  $('finishWorkoutBtn').classList.toggle('hidden', !s.done);
  $('exerciseList').innerHTML = p.exercises.length ? p.exercises.map(ex => (p.isAmrap ? amrapCard(ex) : exerciseCard(ex))).join('')
    : '<div class="glass-card rounded-2xl p-6 text-center text-[13px] text-slate-400">Bu rejada hali mashq yoʻq. «Mashq qoʻshish» tugmasini bosing.</div>';

  const def = L.DEFAULT_PLANS[p.id];
  const changed = def && !p.isAmrap && JSON.stringify(def.exercises) !== JSON.stringify(p.exercises);
  $('planActions').innerHTML = p.custom ? '<button type="button" data-delplan class="w-full py-3 text-[13px] font-semibold text-rose-300">Rejani oʻchirish</button>'
    : changed ? '<button type="button" data-restoreplan class="w-full py-3 text-[13px] font-semibold text-slate-400">Rejani asl holiga qaytarish</button>' : '';
}
function renderWater() {
  const n = state.waterByDate[L.dateKey()] || 0, t = state.profile.waterTarget;
  $('statWater').textContent = `${n}/${t}`;
  $('waterMiniBar').style.width = `${Math.min(100, n / t * 100)}%`;
}
const amrapCard = ex => `<div class="glass-card rounded-[22px] p-4"><h4 class="font-display text-[15px] font-bold text-white">${esc(ex.name)}</h4><p class="text-[13px] text-slate-400 mt-1">${esc(ex.muscle)}, ${esc(ex.reps)}</p><p class="text-[13px] text-slate-300 mt-2">${esc(ex.note)}</p></div>`;
function exerciseCard(ex) {
  const p = state.activePlanId, arr = state.sessionLogs[p]?.[ex.id] || [];
  const done = arr.slice(0, ex.sets).filter(Boolean).length, all = done === ex.sets, prev = L.lastWeight(state, ex.id);
  return `<div class="glass-card rounded-[22px] p-4 space-y-3 ${all ? '!border-emerald-400/50' : ''}">
    <div class="flex items-start justify-between gap-2">
      <div class="min-w-0"><h4 class="font-display text-[15px] font-bold ${all ? 'text-emerald-300' : 'text-white'}">${esc(ex.name)}</h4>
      <p class="text-[13px] text-slate-400 mt-1">${esc(ex.muscle)}. <span class="text-slate-200 font-medium">${ex.sets} × ${esc(ex.reps)}</span>, dam ${ex.rest} s</p></div>
      <button type="button" data-edit="${esc(ex.id)}" aria-label="${esc(ex.name)}: oʻzgartirish" class="w-11 h-11 -mr-1.5 -mt-1.5 rounded-xl text-slate-400 flex items-center justify-center shrink-0 active:scale-95 transition">${icon('pencil')}</button>
    </div>
    ${ex.note ? `<p class="text-[13px] text-slate-300 leading-snug">${esc(ex.note)}</p>` : ''}
    <div class="flex flex-wrap gap-1.5">${Array.from({ length: ex.sets }, (_, i) => `<button type="button" data-ex="${esc(ex.id)}" data-set="${i}" aria-pressed="${Boolean(arr[i])}" class="flex-1 min-w-[58px] h-11 rounded-xl border text-[13px] font-bold flex items-center justify-center gap-1 transition active:scale-95 ${arr[i] ? 'bg-emerald-400/20 border-emerald-400/60 text-emerald-300' : 'bg-black/35 border-white/[0.1] text-slate-300'}">${i + 1}-set${arr[i] ? icon('check', 'w-3.5 h-3.5') : ''}</button>`).join('')}</div>
    <label class="flex items-center justify-between gap-2 pt-1"><span class="text-[13px] text-slate-400">Vazn, kg${prev ? ` <span class="text-slate-300">(oʻtgan safar ${fmt(prev)})</span>` : ''}</span>
    <input type="text" inputmode="decimal" maxlength="6" data-weight="${esc(ex.id)}" value="${esc(state.sessionWeights[p]?.[ex.id])}" placeholder="—" class="w-20 h-11 rounded-lg input-luxury px-2 text-center font-bold text-white" /></label>
  </div>`;
}
function setWeight(exId, value) {
  (state.sessionWeights[state.activePlanId] ||= {})[exId] = value.trim();
  save();
}
function finish() {
  const p = state.activePlanId, before = Object.fromEntries(L.records(state).map(r => [r.id, r.weight]));
  const rec = L.finishWorkout(state, p);
  if (!rec) { toast('Avval kamida bitta yondashuvni belgilang'); return null; }
  save(); stopRest();
  if (rec.rounds) { cindy.end = 0; cindy.left = state.cindy.minutes * 60; device.awake(false); }
  party();
  return { rec, best: rec.items.filter(x => x.weight && before[x.id] && x.weight > before[x.id]) };
}

/* ---------- Cindy ---------- */
function renderCindy() {
  const on = Boolean(plan().isAmrap), r = state.cindy.rounds;
  $('cindyCard').classList.toggle('hidden', !on);
  if (!on) return;
  $('cindyTimerDisplay').textContent = L.clock(cindyLeft());
  $('cindyStartPauseBtn').textContent = cindy.end ? 'Pauza' : 'Boshlash';
  $('cindyRoundsDisplay').textContent = String(r);
  $('cindyPullCount').textContent = r * 5;
  $('cindyPushCount').textContent = r * 10;
  $('cindySquatCount').textContent = r * 15;
  document.querySelectorAll('[data-cindy-min]').forEach(b => {
    const a = Number(b.dataset.cindyMin) === state.cindy.minutes;
    b.setAttribute('aria-pressed', a);
    b.className = `px-2.5 h-9 rounded-lg text-[12px] font-bold ${a ? 'bg-rose-500/30 text-rose-100' : 'text-slate-300'}`;
  });
}
function resetCindy() { cindy.end = 0; cindy.left = state.cindy.minutes * 60; device.awake(false); renderCindy(); }
function addRound(n) {
  state.cindy.rounds = Math.max(0, Math.min(200, state.cindy.rounds + n));
  state.sessionDate = L.dateKey();
  if (n > 0) state.sessionStart.spiderman ||= Date.now();
  save(); device.tap(); renderToday();
  if (n > 0 && state.cindy.rounds === 27) { signal(); party(); toast('27 aylana! Tom Holland rekordiga yetdingiz'); }
}

/* ---------- workout mode: one exercise on the screen, one big button ---------- */
function openPlayer() {
  const n = L.nextSet(state, state.activePlanId);
  player.open = true; player.done = null; player.exId = n?.ex.id || null;
  $('player').classList.remove('hidden');
  document.body.style.overflow = 'hidden';
  device.awake(true);
  device.askNotifications();
  drawRest(); drawPlayer();
}
function closePlayer() {
  player.open = false; work.end = 0;
  hide('player');
  document.body.style.overflow = '';
  device.awake(Boolean(cindy.end));
  drawRest(); render();
}
const ringHtml = () => `<div class="relative w-56 h-56 mx-auto shrink"><svg viewBox="0 0 96 96" class="w-full h-full -rotate-90" aria-hidden="true"><circle cx="48" cy="48" r="44" fill="none" stroke="rgba(255,255,255,.08)" stroke-width="5"/><circle id="countRing" cx="48" cy="48" r="44" fill="none" stroke="#34d399" stroke-width="5" stroke-linecap="round" stroke-dasharray="276.46"/></svg><p id="countText" role="timer" class="absolute inset-0 flex items-center justify-center font-display text-[56px] font-extrabold text-white tabular-nums"></p></div>`;
function drawCount(left, total) {
  const r = $('countRing');
  if (!player.open || !r) return;
  r.style.strokeDashoffset = 276.46 * (1 - Math.max(0, Math.min(1, left / total)));
  $('countText').textContent = L.clock(left);
}
function drawPlayer() {
  const p = plan(), s = L.planStats(state, p.id), box = $('playerBody');
  const top = `<div class="safe-pt px-4 pb-3 flex items-center gap-3"><button data-p="close" aria-label="Yopish" class="w-11 h-11 rounded-xl bg-white/[0.08] text-slate-200 flex items-center justify-center shrink-0">${icon('x', 'w-5 h-5')}</button><div class="flex-1"><div class="h-2 rounded-full bg-white/[0.1] overflow-hidden"><div class="h-full bg-emerald-400 rounded-full" style="width:${player.done ? 100 : s.pct}%"></div></div></div><span class="text-[13px] font-bold text-slate-300 tabular-nums">${player.done ? '' : `${s.done}/${s.total}`}</span></div>`;
  const big = 'w-full h-16 rounded-2xl btn-primary-glow text-slate-950 font-display font-extrabold text-lg active:scale-[0.98] transition';
  const soft = 'h-12 rounded-xl bg-white/[0.08] text-slate-100 text-[14px] font-bold active:scale-95 transition';
  const wrap = (mid, foot) => `${top}<div class="flex-1 min-h-0 overflow-y-auto px-5 flex flex-col"><div class="my-auto py-4 text-center space-y-4">${mid}</div></div><div class="px-5 pt-3 space-y-2" style="padding-bottom:calc(1.25rem + var(--sab))">${foot}</div>`;

  if (player.done) {
    const { rec, best } = player.done;
    const wd = L.weekDays(state);
    box.innerHTML = wrap(`<div class="w-20 h-20 mx-auto rounded-full bg-emerald-400 text-slate-950 flex items-center justify-center">${icon('check', 'w-10 h-10')}</div><h2 class="font-display text-[28px] font-extrabold text-white">Mashq saqlandi</h2>
      <div class="grid grid-cols-3 gap-2 text-center">${[[`${rec.setsDone}/${rec.setsTotal}`, 'yondashuv'], [rec.minutes || '<1', 'daqiqa'], [`~${rec.kcal}`, 'kkal']].map(([a, b]) => `<div class="rounded-2xl bg-white/[0.06] py-4"><p class="font-display text-xl font-extrabold text-white tabular-nums">${a}</p><p class="text-[13px] text-slate-400 mt-1">${b}</p></div>`).join('')}</div>
      ${best.map(b => `<p class="text-[15px] font-semibold text-amber-300">Yangi rekord: ${esc(b.name)}, ${fmt(b.weight)} kg</p>`).join('')}
      <p class="text-[15px] text-slate-300">Shu hafta ${wd}/${state.profile.daysPerWeek} kun.</p>`, `<button data-p="close" class="${big}">Tayyor</button>`);
    return;
  }
  const n = L.nextSet(state, p.id, player.exId);
  if (!n) {
    box.innerHTML = wrap(`<h2 class="font-display text-[28px] font-extrabold text-white">Hamma yondashuvlar bajarildi</h2><p class="text-[15px] text-slate-300">Natijani tarixga saqlang.</p>`, `<button data-p="finish" class="${big}">Yakunlash va saqlash</button>`);
    return;
  }
  player.exId = n.ex.id;
  if (rest.end || rest.left) {
    box.innerHTML = wrap(`<h2 class="font-display text-xl font-bold text-emerald-300">Dam oling</h2>${ringHtml()}<p class="text-[15px] text-slate-400">Keyingisi</p><p class="font-display text-lg font-bold text-white !mt-1">${esc(n.ex.name)}, <span class="whitespace-nowrap">${n.set + 1}-set</span></p>`,
      `<div class="grid grid-cols-2 gap-2"><button data-p="plus" class="${soft}">+15 soniya</button><button data-p="pause" class="${soft}">${rest.end ? 'Pauza' : 'Davom'}</button></div><button data-p="skip" class="${big}">Davom etish</button>`);
    drawCount(restLeft(), rest.total);
    return;
  }
  const sec = L.timedSeconds(n.ex.reps), prev = L.lastWeight(state, n.ex.id);
  const head = `<p class="text-[15px] font-semibold text-emerald-300">${n.set + 1}-set, jami ${n.ex.sets}</p><h2 class="font-display text-[26px] leading-tight font-extrabold text-white !mt-1">${esc(n.ex.name)}</h2>`;
  const foot = `<button data-p="next" class="w-full h-11 text-[14px] font-semibold text-slate-400">Boshqa mashqqa oʻtish</button>`;
  if (work.end) {
    box.innerHTML = wrap(head + ringHtml(), `<button data-p="done" class="${big}">Bajarildi</button><button data-p="stopwork" class="w-full h-11 text-[14px] font-semibold text-slate-400">Qaytadan</button>`);
    drawCount((work.end - Date.now()) / 1000, work.total);
    return;
  }
  box.innerHTML = wrap(`${head}<p class="font-display text-[40px] leading-none font-extrabold text-white">${esc(n.ex.reps)}</p>${n.ex.note ? `<p class="text-[15px] text-slate-300 leading-relaxed max-w-[34ch] mx-auto">${esc(n.ex.note)}</p>` : ''}
    ${sec ? '' : `<label class="inline-flex items-center gap-3 text-[14px] text-slate-400">Vazn, kg<input type="text" inputmode="decimal" maxlength="6" data-weight="${esc(n.ex.id)}" value="${esc(state.sessionWeights[p.id]?.[n.ex.id])}" placeholder="${prev ? fmt(prev) : '—'}" class="w-24 h-12 rounded-xl input-luxury text-center font-bold text-white" /></label>`}`,
    sec ? `<button data-p="work" data-sec="${sec}" class="${big}">${L.clock(sec)} taymerni boshlash</button><div class="grid grid-cols-2 gap-2"><button data-p="done" class="${soft}">Bajarildi</button><button data-p="next" class="${soft}">Boshqa mashq</button></div>` : `<button data-p="done" class="${big}">Bajarildi</button>${foot}`);
}
function completeSet() {
  work.end = 0;
  const n = L.nextSet(state, state.activePlanId, player.exId);
  if (!n) return drawPlayer();
  L.toggleSet(state, state.activePlanId, n.ex.id, n.set);
  save(); device.tap();
  if (L.nextSet(state, state.activePlanId, player.exId)) startRest(n.ex.rest); else drawPlayer();
}
function playerAction(a, el) {
  if (a === 'close') {
    if (player.done) { player.done = null; }
    return closePlayer();
  }
  if (a === 'done') return completeSet();
  if (a === 'skip') return stopRest();
  if (a === 'pause') return pauseRest();
  if (a === 'plus') {
    if (rest.end) rest.end += 15000; else rest.left += 15;
    rest.total = Math.max(rest.total, restLeft());
    return drawRest();
  }
  if (a === 'work') { work.total = Number(el.dataset.sec); work.end = Date.now() + work.total * 1000; return drawPlayer(); }
  if (a === 'stopwork') { work.end = 0; return drawPlayer(); }
  if (a === 'next') {
    const ex = plan().exercises, at = ex.findIndex(e => e.id === player.exId);
    player.exId = ex[(at + 1) % ex.length].id;
    return drawPlayer();
  }
  if (a === 'finish') { player.done = finish(); drawPlayer(); }
}

/* ---------- coach ---------- */
function renderCoach() {
  const pr = state.profile;
  $('coachGoalSelect').value = pr.goal;
  $('coachLevelSelect').value = pr.level;
  $('coachPlanSummary').innerHTML = `<strong class="text-white">${esc(L.GOAL_META[pr.goal].label)}.</strong> ${esc(L.GOAL_META[pr.goal].summary)}<p class="text-emerald-300 font-semibold mt-2">${esc(L.LEVEL_META[pr.level])}</p>`;
  const box = $('coachMessages');
  box.innerHTML = state.coachMessages.map(m => `<div class="flex ${m.role === 'user' ? 'justify-end' : ''}"><div class="max-w-[85%] rounded-2xl px-3.5 py-2.5 text-[14px] leading-relaxed ${m.role === 'user' ? 'rounded-br-sm bg-emerald-400 text-slate-950 font-medium' : 'rounded-bl-sm bg-black/40 border border-white/[0.08] text-slate-200'}">${esc(m.text)}</div></div>`).join('');
  box.scrollTop = box.scrollHeight;
}
function askCoach(text) {
  text = text.trim().slice(0, 300);
  if (!text) return;
  state.coachMessages.push({ role: 'user', text }, { role: 'coach', text: L.coachReply(state, text) });
  state.coachMessages = state.coachMessages.slice(-30);
  save(); renderCoach();
}

/* ---------- progress ---------- */
const charts = {};
function chart(id, type, labels, data, extra, target) {
  charts[id]?.destroy();
  const axis = { ticks: { color: '#94a3b8', font: { size: 12 }, precision: type === 'bar' ? 0 : undefined, maxTicksLimit: 7, autoSkip: type !== 'bar' }, border: { display: false } };
  const sets = [{ data, ...extra }];
  if (target) sets.push({ data: labels.map(() => target), borderColor: '#34d399', borderDash: [5, 5], borderWidth: 1.5, pointRadius: 0 });
  charts[id] = new Chart($(id), { type, data: { labels, datasets: sets }, options: { responsive: true, maintainAspectRatio: false, animation: false, plugins: { legend: { display: false } }, scales: { y: { ...axis, beginAtZero: type === 'bar', suggestedMax: type === 'bar' ? 5 : undefined, grid: { color: 'rgba(255,255,255,0.06)' } }, x: { ...axis, grid: { display: false } } } } });
}
function renderProgress() {
  const H = state.history, now = new Date(), byDate = {};
  for (const h of H) byDate[h.date] = (byDate[h.date] || 0) + h.setsDone;
  const wd = L.weekDays(state), goal = state.profile.daysPerWeek;
  $('weekGoalLabel').textContent = `${wd}/${goal} kun`;
  $('weekGoalBars').innerHTML = Array.from({ length: goal }, (_, i) => `<div class="h-2.5 flex-1 rounded-full ${i < wd ? 'bg-emerald-400' : 'bg-white/[0.1]'}"></div>`).join('');
  $('weekGoalHint').textContent = wd >= goal ? 'Haftalik maqsad bajarildi.' : `Maqsadgacha ${goal - wd} kun qoldi.`;
  $('totalWorkoutsStat').textContent = H.length;
  $('totalSetsStat').textContent = H.reduce((a, h) => a + h.setsDone, 0);
  $('totalKcalStat').textContent = H.reduce((a, h) => a + h.kcal, 0);

  const y = calMonth.getFullYear(), m = calMonth.getMonth(), first = (new Date(y, m, 1).getDay() + 6) % 7, today = L.dateKey();
  $('calTitle').textContent = `${L.monthName(m)[0].toUpperCase()}${L.monthName(m).slice(1)} ${y}`;
  $('calNext').disabled = y === now.getFullYear() && m === now.getMonth();
  $('calGrid').innerHTML = [1, 2, 3, 4, 5, 6, 0].map(d => `<span class="text-[12px] text-slate-500 py-1">${DAYS[d]}</span>`).join('') + '<span></span>'.repeat(first) +
    Array.from({ length: new Date(y, m + 1, 0).getDate() }, (_, i) => {
      const k = L.dateKey(new Date(y, m, i + 1)), on = byDate[k];
      return `<span class="h-10 flex items-center justify-center rounded-xl text-[13px] tabular-nums ${on ? 'bg-emerald-400 text-slate-950 font-extrabold' : k === today ? 'ring-1 ring-emerald-400 text-white font-bold' : 'text-slate-400'}"${on ? ` title="${on} yondashuv"` : ''}>${i + 1}</span>`;
    }).join('');

  const week = Array.from({ length: 7 }, (_, i) => L.addDays(now, i - 6));
  chart('weeklyChart', 'bar', week.map(d => [DAYS[d.getDay()], d.getDate()]), week.map(d => byDate[L.dateKey(d)] || 0), { backgroundColor: '#34d399', borderRadius: 8, maxBarThickness: 28 });

  const W = state.weightLogs, last = W.at(-1), tg = Number(state.profile.targetWeight) || 0;
  $('weightLatestBadge').textContent = last ? `${fmt(last.weight)} kg` : 'Hali yoʻq';
  const gap = last && tg ? Math.round((last.weight - tg) * 10) / 10 : 0;
  $('weightGoalHint').textContent = !tg ? 'Maqsad vaznni Profil boʻlimida kiriting, grafikda chiziq boʻlib koʻrinadi.' : !last ? `Maqsad: ${fmt(tg)} kg.` : gap ? `Maqsad: ${fmt(tg)} kg, farqi ${fmt(Math.abs(gap))} kg.` : 'Maqsad vaznga yetdingiz.';
  $('weightChart').parentElement.classList.toggle('hidden', W.length < 2);
  if (W.length > 1) chart('weightChart', 'line', W.slice(-60).map(x => `${x.date.slice(8)}.${x.date.slice(5, 7)}`), W.slice(-60).map(x => x.weight), { borderColor: '#38bdf8', backgroundColor: 'rgba(56,189,248,.12)', fill: true, tension: 0.3, borderWidth: 2.5, pointRadius: W.length > 20 ? 0 : 4, pointBackgroundColor: '#38bdf8' }, tg);

  const R = L.records(state);
  $('recordsCard').classList.toggle('hidden', !R.length);
  $('recordsList').innerHTML = R.map(r => `<div class="flex items-center justify-between gap-3 py-1.5"><div class="min-w-0"><p class="text-[14px] font-semibold text-white truncate">${esc(r.name)}</p><p class="text-[13px] text-slate-400">${L.formatDateUz(r.date)}</p></div><span class="font-display font-extrabold text-amber-300 tabular-nums shrink-0">${fmt(r.weight)} kg</span></div>`).join('');

  $('historyList').innerHTML = H.length ? H.map((h, i) => [h, i]).sort((a, b) => b[0].date.localeCompare(a[0].date) || b[1] - a[1]).slice(0, 60).map(([h]) => {
    const open = openHist === h.id;
    return `<div class="rounded-2xl bg-black/30 border border-white/[0.07]"><button type="button" data-hist="${esc(h.id)}" aria-expanded="${open}" class="w-full text-left px-3.5 py-3 flex items-center justify-between gap-2"><span class="min-w-0"><span class="block font-display text-[14px] font-bold text-white truncate">${esc(h.planName)}</span><span class="block text-[13px] text-slate-400 mt-0.5">${L.formatDateUz(h.date)}. ${h.rounds ? `${h.rounds} aylana` : `${h.setsDone} yondashuv`}${h.minutes ? `, ${h.minutes} daqiqa` : ''}, ~${h.kcal} kkal</span></span><span class="text-slate-400 shrink-0 transition ${open ? 'rotate-180' : ''}">${icon('chevron-down')}</span></button>
    ${open ? `<div class="px-3.5 pb-3 space-y-1.5">${h.items.map(x => `<p class="text-[13px] text-slate-300 flex justify-between gap-3"><span>${esc(x.name)}</span><span class="tabular-nums shrink-0">${x.sets} set${x.weight ? `, ${fmt(x.weight)} kg` : ''}</span></p>`).join('')}<button type="button" data-delhist="${esc(h.id)}" class="h-11 text-[13px] font-semibold text-rose-300 flex items-center gap-1.5">${icon('trash-2', 'w-3.5 h-3.5')}Oʻchirish</button></div>` : ''}</div>`;
  }).join('') : '<p class="text-[14px] text-slate-400">Hali mashq yoʻq. Birinchi mashqni «Bugun» boʻlimida bajaring.</p>';
}

/* ---------- profile ---------- */
function renderProfile() {
  const p = state.profile;
  $('profName').value = p.name; $('profHeight').value = p.height; $('profWeight').value = p.weight; $('profTargetWeight').value = p.targetWeight;
  $('profWaterTarget').value = p.waterTarget; $('profDaysPerWeek').value = p.daysPerWeek;
  $('profDaysLabel').textContent = `${p.daysPerWeek} kun / hafta`;
  const b = L.bmi(p.height, p.weight);
  const [cat, hint, col] = !b ? ['Kiritilmagan', 'Boʻy va vazningizni kiriting, avtomatik hisoblaymiz.', 'bg-white/[0.08] text-slate-300']
    : b < 18.5 ? ['Kam vazn', 'Oqsilli ovqat va kuch mashqlarini koʻpaytiring.', 'bg-sky-500/20 text-sky-300']
    : b < 25 ? ['Meʼyorida', 'Shu vaznni saqlab, kuchni rivojlantiring.', 'bg-emerald-500/20 text-emerald-300']
    : b < 30 ? ['Ortiqcha vazn', 'Kardio mashqlar va kaloriya nazorati yordam beradi.', 'bg-amber-500/20 text-amber-300']
    : ['Yuqori vazn', 'Piyoda yurish va yengil mashqlardan boshlang, zarur boʻlsa shifokor bilan maslahatlashing.', 'bg-rose-500/20 text-rose-300'];
  $('bmiValue').textContent = b ? fmt(b.toFixed(1)) : '—';
  $('bmiCategory').textContent = cat;
  $('bmiCategory').className = `px-3 py-1.5 rounded-full text-[13px] font-bold shrink-0 ${col}`;
  $('bmiHint').textContent = hint + (b ? ' TVI kattalar uchun taxminiy koʻrsatkich, mushak va yogʻni ajratmaydi.' : '');
  renderReminder();
}
function renderReminder() {
  const r = state.reminder;
  $('reminderCard').classList.toggle('hidden', !device.native);
  $('remOn').checked = r.enabled;
  $('remBody').classList.toggle('hidden', !r.enabled);
  $('remTime').value = r.time;
  $('remDays').innerHTML = [1, 2, 3, 4, 5, 6, 0].map(d => `<button type="button" data-rem="${d}" aria-pressed="${r.days.includes(d)}" class="h-11 rounded-xl text-[13px] font-bold ${r.days.includes(d) ? 'bg-emerald-400 text-slate-950' : 'bg-white/[0.06] text-slate-300'}">${DAYS[d]}</button>`).join('');
}
async function applyReminder() {
  save(); renderReminder();
  try { await device.setReminders(state.reminder); } catch { toast('Eslatmani oʻrnatib boʻlmadi'); }
}
function saveProfile() {
  const read = (id, min, max, label) => {
    const v = $(id).value.trim();
    if (!v) return '';
    const n = L.parseWeight(v);
    if (n < min || n > max) throw new Error(`${label}: ${min}–${max} oraligʻida kiriting`);
    return n;
  };
  const p = state.profile;
  try {
    const next = { height: read('profHeight', 100, 240, 'Boʻy'), weight: read('profWeight', 25, 250, 'Vazn'), targetWeight: read('profTargetWeight', 25, 250, 'Maqsad vazn'), waterTarget: Math.round(read('profWaterTarget', 4, 20, 'Suv')) || 8 };
    const changed = next.weight && next.weight !== p.weight;
    Object.assign(p, next, { name: $('profName').value.trim().slice(0, 40), daysPerWeek: Number($('profDaysPerWeek').value) });
    if (changed) logWeight(next.weight);
  } catch (e) { return toast(e.message); }
  save(); renderProfile(); toast('Saqlandi');
}
function logWeight(v) {
  const d = L.dateKey(), old = state.weightLogs.find(x => x.date === d);
  if (old) old.weight = v; else state.weightLogs.push({ date: d, weight: v });
  state.weightLogs.sort((a, b) => a.date.localeCompare(b.date));
  state.profile.weight = v;
}
async function importBackup(file) {
  let data;
  try { data = JSON.parse(await file.text()); } catch { data = null; }
  if (data?.app !== 'fitcoach' || !data.state) return toast('Bu FitCoach nusxasi emas');
  const next = L.normalizeState(data.state);
  ask('Nusxadan tiklash', `Nusxada ${next.history.length} ta mashq bor. Hozirgi maʼlumotlar shu nusxa bilan almashtiriladi.`, 'Tiklash', () => {
    state = next; state.onboarded = true;
    L.rollover(state); save(); resetCindy(); applyReminder(); render(); toast('Maʼlumotlar tiklandi');
  });
}

/* ---------- exercise and plan forms ---------- */
function exerciseForm(ex) {
  editing = ex?.id || null;
  $('exModalTitle').textContent = ex ? 'Mashqni oʻzgartirish' : 'Yangi mashq';
  $('exSubmit').textContent = ex ? 'Saqlash' : 'Rejaga qoʻshish';
  $('exDelete').classList.toggle('hidden', !ex);
  $('newExName').value = ex?.name || ''; $('newExMuscle').value = ex?.muscle || ''; $('newExSets').value = ex?.sets || 3;
  $('newExReps').value = ex?.reps || '12 marta'; $('newExRest').value = ex?.rest || 60; $('newExNote').value = ex?.note || '';
  $('addExerciseModal').classList.remove('hidden');
}
function submitExercise(e) {
  e.preventDefault();
  const clamp = (id, a, b, d) => Math.round(Math.max(a, Math.min(b, Number($(id).value) || d)));
  const data = { name: $('newExName').value.trim().slice(0, 120), muscle: $('newExMuscle').value.trim().slice(0, 120) || 'Umumiy', sets: clamp('newExSets', 1, 10, 3), reps: $('newExReps').value.trim().slice(0, 40) || '12 marta', rest: clamp('newExRest', 10, 300, 60), note: $('newExNote').value.trim() };
  if (!data.name) return;
  const old = plan().exercises.find(x => x.id === editing);
  if (old) Object.assign(old, data); else plan().exercises.push({ id: 'ex_' + Date.now(), ...data });
  save(); hide('addExerciseModal'); renderToday(); toast(old ? 'Saqlandi' : 'Mashq qoʻshildi');
}

/* ---------- events ---------- */
const on = (id, ev, fn) => $(id).addEventListener(ev, fn);
document.addEventListener('pointerdown', device.unlockAudio);
document.addEventListener('click', e => {
  const q = a => e.target.closest(`[data-${a}]`);
  let el;
  if ((el = q('p'))) playerAction(el.dataset.p, el);
  else if ((el = q('tab'))) go(el.dataset.tab);
  else if ((el = q('plan'))) { state.activePlanId = el.dataset.plan; save(); renderToday(); }
  else if (q('newplan')) { $('planName').value = ''; $('planModal').classList.remove('hidden'); $('planName').focus(); }
  else if (q('delplan')) ask('Rejani oʻchirish', `«${plan().name}» rejasi oʻchiriladi. Tarixdagi mashqlar qoladi.`, 'Oʻchirish', () => { delete state.plans[state.activePlanId]; state.activePlanId = 'full_body'; save(); renderToday(); });
  else if (q('restoreplan')) ask('Asl holiga qaytarish', 'Bu rejadagi oʻzgarishlar va siz qoʻshgan mashqlar yoʻqoladi.', 'Qaytarish', () => { state.plans[state.activePlanId].exercises = JSON.parse(JSON.stringify(L.DEFAULT_PLANS[state.activePlanId].exercises)); save(); renderToday(); });
  else if ((el = q('edit'))) exerciseForm(plan().exercises.find(x => x.id === el.dataset.edit));
  else if ((el = q('set'))) {
    const ex = plan().exercises.find(x => x.id === el.dataset.ex);
    const now = L.toggleSet(state, state.activePlanId, ex.id, Number(el.dataset.set));
    save(); device.tap(); renderToday();
    if (now) startRest(ex.rest);
  }
  else if ((el = q('timer'))) startRest(Number(el.dataset.timer));
  else if ((el = q('cindy-min'))) { state.cindy.minutes = Number(el.dataset.cindyMin); save(); resetCindy(); }
  else if ((el = q('q'))) askCoach(el.dataset.q);
  else if ((el = q('hist'))) { openHist = openHist === el.dataset.hist ? null : el.dataset.hist; renderProgress(); }
  else if ((el = q('delhist'))) { const id = el.dataset.delhist; ask('Yozuvni oʻchirish', 'Bu mashq tarixdan oʻchiriladi.', 'Oʻchirish', () => { state.history = state.history.filter(x => x.id !== id); save(); render(); }); }
  else if ((el = q('rem'))) { const d = Number(el.dataset.rem), r = state.reminder; r.days = r.days.includes(d) ? r.days.filter(x => x !== d) : [...r.days, d]; applyReminder(); }
});
document.addEventListener('input', e => { if (e.target.dataset.weight) setWeight(e.target.dataset.weight, e.target.value); });

on('openCoachQuickBtn', 'click', () => go('coach'));
on('startBtn', 'click', openPlayer);
on('finishWorkoutBtn', 'click', () => { const d = finish(); if (d) { player.done = d; player.open = true; $('player').classList.remove('hidden'); document.body.style.overflow = 'hidden'; drawPlayer(); } });
on('soundToggleBtn', 'click', () => { state.soundEnabled = !state.soundEnabled; save(); renderHeader(); toast(state.soundEnabled ? 'Taymer ovozi yoqildi' : 'Taymer ovozi oʻchirildi'); });
on('timerPauseBtn', 'click', pauseRest);
on('timerStopBtn', 'click', stopRest);
const water = n => { const k = L.dateKey(); state.waterByDate[k] = Math.max(0, Math.min(60, (state.waterByDate[k] || 0) + n)); save(); device.tap(); renderWater(); };
on('waterPlusBtn', 'click', () => water(1));
on('waterMinusBtn', 'click', () => water(-1));

on('cindyStartPauseBtn', 'click', () => {
  if (cindy.end) { cindy.left = cindyLeft(); cindy.end = 0; } else { if (cindy.left <= 0) cindy.left = state.cindy.minutes * 60; cindy.end = Date.now() + cindy.left * 1000; }
  device.awake(Boolean(cindy.end)); renderCindy();
});
on('cindyResetTimerBtn', 'click', resetCindy);
on('cindyRoundPlusBtn', 'click', () => addRound(1));
on('cindyRoundMinusBtn', 'click', () => addRound(-1));

on('addExerciseModalBtn', 'click', () => exerciseForm(null));
on('closeAddModalBtn', 'click', () => hide('addExerciseModal'));
on('addExerciseForm', 'submit', submitExercise);
on('exDelete', 'click', () => { const id = editing; ask('Mashqni oʻchirish', 'Mashq shu rejadan olib tashlanadi.', 'Oʻchirish', () => { const p = plan(); p.exercises = p.exercises.filter(x => x.id !== id); delete state.sessionLogs[p.id]?.[id]; save(); hide('addExerciseModal'); renderToday(); }); });
on('planCancel', 'click', () => hide('planModal'));
on('planForm', 'submit', e => {
  e.preventDefault();
  const name = $('planName').value.trim(), id = 'plan_' + Date.now();
  if (!name) return;
  state.plans[id] = { id, name, custom: true, kcalPerSet: 14, exercises: [] };
  state.activePlanId = id; save(); hide('planModal'); renderToday();
});
on('confirmCancelBtn', 'click', () => hide('confirmModal'));
on('confirmOkBtn', 'click', () => { const f = onConfirm; hide('confirmModal'); f?.(); });

on('coachGoalSelect', 'change', e => { state.profile.goal = e.target.value; save(); renderCoach(); });
on('coachLevelSelect', 'change', e => { state.profile.level = e.target.value; save(); renderCoach(); });
on('coachForm', 'submit', e => { e.preventDefault(); askCoach($('coachInput').value); $('coachInput').value = ''; });

on('calPrev', 'click', () => { calMonth = new Date(calMonth.getFullYear(), calMonth.getMonth() - 1, 1); renderProgress(); });
on('calNext', 'click', () => { calMonth = new Date(calMonth.getFullYear(), calMonth.getMonth() + 1, 1); renderProgress(); });
on('weightLogForm', 'submit', e => {
  e.preventDefault();
  const v = L.parseWeight($('weightLogInput').value);
  if (v < 25 || v > 250) return toast('Vaznni 25–250 kg oraligʻida kiriting');
  logWeight(v); save(); $('weightLogInput').value = ''; renderProgress(); toast(`Vazn saqlandi: ${fmt(v)} kg`);
});

on('profDaysPerWeek', 'input', e => { $('profDaysLabel').textContent = `${e.target.value} kun / hafta`; });
on('saveProfileBtn', 'click', saveProfile);
on('remOn', 'change', async e => {
  const want = e.target.checked;
  if (want && !(await device.askNotifications())) { e.target.checked = false; return toast('Telefon sozlamalarida FitCoach bildirishnomalariga ruxsat bering'); }
  state.reminder.enabled = want; applyReminder();
});
on('remTime', 'change', e => { if (e.target.value) { state.reminder.time = e.target.value; applyReminder(); } });
on('exportBtn', 'click', async () => {
  try { await device.saveBackup(`fitcoach-${L.dateKey()}.json`, JSON.stringify({ app: 'fitcoach', version: 1, saved: new Date().toISOString(), state }, null, 1)); } catch (e) { if (!/cancel/i.test(e?.message)) toast('Nusxa olib boʻlmadi'); }
});
on('importBtn', 'click', () => $('importFile').click());
on('importFile', 'change', e => { const f = e.target.files[0]; e.target.value = ''; if (f) importBackup(f); });
on('resetDataBtn', 'click', () => ask('Hammasini tozalash', 'Tarix, vazn yozuvlari, rejalar va profil butunlay oʻchiriladi.', 'Tozalash', () => {
  state = L.defaultState(); L.rollover(state); save(); stopRest(); resetCindy(); applyReminder(); go('today'); $('welcome').classList.remove('hidden');
}));
on('welcomeForm', 'submit', e => {
  e.preventDefault();
  Object.assign(state.profile, { name: $('wName').value.trim(), goal: $('wGoal').value, level: $('wLevel').value, daysPerWeek: Number(document.querySelector('[name=wDays]:checked').value) });
  state.onboarded = true; state.activePlanId = L.suggestPlan(state);
  save(); hide('welcome'); go('today');
});

device.onLifecycle({
  back() {
    for (const id of ['confirmModal', 'planModal', 'addExerciseModal']) if (isOpen(id)) { hide(id); return true; }
    if (player.open) { playerAction('close'); return true; }
    if (tab !== 'today' && !isOpen('welcome')) { go('today'); return true; }
    return false;
  },
  hide() {
    save();
    const ends = [[rest.end, 'Dam olish tugadi'], [work.end, 'Vaqt tugadi'], [cindy.end, 'Cindy: vaqt tugadi']].filter(x => x[0]).sort((a, b) => a[0] - b[0])[0];
    if (ends) device.restNotification(ends[0], ends[1], state.soundEnabled);
  },
  show() { device.restNotification(0); tick(); renderHeader(); }
});

drawIcons();
L.rollover(state); save();
if (!state.onboarded) $('welcome').classList.remove('hidden');
go('today');
setInterval(tick, 250);
