// Phones with an old system WebView lack Array.at
if (![].at) Array.prototype.at = function (i) { return this[i < 0 ? this.length + i : i]; };

// Pure logic: no DOM, so it can be tested with `npm test`.
export const STORAGE_KEY = 'fitcoach_2027_state_v1';

export const DEFAULT_PLANS = {
  full_body: {
    id: 'full_body',
    name: 'Umumiy (Full Body)',
    kcalPerSet: 14,
    exercises: [
      { id: 'fb1', name: 'Oʻtirib-turish (Prisedaniye)', muscle: 'Oyoq va dumba', sets: 3, reps: '12–15 marta', rest: 60, note: 'Belni tekis tuting, tizzalar oyoq uchidan oʻtmasin.' },
      { id: 'fb2', name: 'Yotib turish (Otjimaniye)', muscle: 'Koʻkrak va qoʻl', sets: 3, reps: '10–12 marta', rest: 60, note: 'Qiyin boʻlsa tizzani yerga qoʻyib bajaring.' },
      { id: 'fb3', name: 'Planka (Plank)', muscle: 'Press va kor', sets: 3, reps: '30–45 soniya', rest: 45, note: 'Qorinni tarang tuting, belni osiltirmang.' },
      { id: 'fb4', name: 'Oʻpka qadam (Vypady)', muscle: 'Oyoq mushaklari', sets: 3, reps: '10 marta (har oyoq)', rest: 60, note: 'Muvozanatni saqlab sekin tushing.' },
      { id: 'fb5', name: 'Sakrab qoʻl ochish (Jumping Jack)', muscle: 'Kardio', sets: 3, reps: '40 soniya', rest: 45, note: 'Yurak urishini oshirish uchun yaxshi.' }
    ]
  },
  upper: {
    id: 'upper',
    name: 'Yuqori tana',
    kcalPerSet: 12,
    exercises: [
      { id: 'up1', name: 'Keng otjimaniye', muscle: 'Koʻkrak', sets: 4, reps: '10–12 marta', rest: 60, note: 'Koʻkrak mushaklariga zoʻr yuklama beradi.' },
      { id: 'up2', name: 'Gantel yoki suv idish bilan koʻtarish', muscle: 'Bitseps', sets: 3, reps: '12 marta', rest: 45, note: 'Tirsakni tanaga yaqin tuting.' },
      { id: 'up3', name: 'Stuldan teskari otjimaniye', muscle: 'Tritseps', sets: 3, reps: '10–12 marta', rest: 60, note: 'Yelkani qisib olmang.' },
      { id: 'up4', name: 'Yelkani yon tomonga koʻtarish', muscle: 'Yelka', sets: 3, reps: '12–15 marta', rest: 45, note: 'Sekin tushiring, nazoratni yoʻqotmang.' }
    ]
  },
  lower: {
    id: 'lower',
    name: 'Oyoq va Press',
    kcalPerSet: 15,
    exercises: [
      { id: 'lw1', name: 'Sumo prisedaniye', muscle: 'Ichki son', sets: 4, reps: '15 marta', rest: 60, note: 'Oyoqlarni yelkadan kengroq qoʻying.' },
      { id: 'lw2', name: 'Yotgan holda son koʻtarish (Mostik)', muscle: 'Dumba va bel', sets: 3, reps: '15 marta', rest: 45, note: 'Yuqori nuqtada 1 soniya ushlab turing.' },
      { id: 'lw3', name: 'Velosiped (Press)', muscle: 'Press', sets: 3, reps: '20 marta', rest: 45, note: 'Tirsakni qarama-qarshi tizzaga yaqinlashtiring.' },
      { id: 'lw4', name: 'Oyoq uchini koʻtarish', muscle: 'Boldir', sets: 3, reps: '20 marta', rest: 30, note: 'Sekin koʻtarilib, toʻliq tushing.' }
    ]
  },
  cardio: {
    id: 'cardio',
    name: 'Kardio & Choʻzilish',
    kcalPerSet: 16,
    exercises: [
      { id: 'cd1', name: 'Joyida yengil yugurish', muscle: 'Kardio', sets: 3, reps: '60 soniya', rest: 40, note: 'Nafasni burun orqali oling.' },
      { id: 'cd2', name: 'Alpinist (Mountain Climber)', muscle: 'Kor va kardio', sets: 3, reps: '30 soniya', rest: 45, note: 'Tizzalarni koʻkrakka navbatma-navbat torting.' },
      { id: 'cd3', name: 'Mushuk-sigir choʻzilishi', muscle: 'Umurtqa', sets: 2, reps: '10 marta', rest: 30, note: 'Belni yumshoq boʻshashtiring.' },
      { id: 'cd4', name: 'Bola pozasi (Child Pose)', muscle: 'Relaks va bel', sets: 2, reps: '45 soniya', rest: 20, note: 'Chuqur nafas olib chiqaring.' }
    ]
  },
  spiderman: {
    id: 'spiderman',
    name: 'Spider-Man (Cindy)',
    isAmrap: true,
    amrapMinutes: 20,
    kcalPerSet: 18,
    exercises: [
      { id: 'sp1', name: 'Turnikda tortilish (Pull-ups)', muscle: 'Orqa va qoʻl', sets: 3, reps: '5 marta / aylana', rest: 30, note: 'Boshlovchilar rezina lenta (expander) bilan yengillashtirishi mumkin.' },
      { id: 'sp2', name: 'Otjimaniye (Push-ups)', muscle: 'Koʻkrak va tritseps', sets: 3, reps: '10 marta / aylana', rest: 30, note: 'Texnika buzilsa tizzaga tushib davom eting.' },
      { id: 'sp3', name: 'Oʻtirib-turish (Air Squats)', muscle: 'Oyoq va dumba', sets: 3, reps: '15 marta / aylana', rest: 30, note: 'Bir xil tempda bajaring, belni tekis tuting.' }
    ]
  }
};

export const GOAL_META = {
  weight_loss: {
    label: 'Ozish (yogʻ eritish)',
    summary: 'Haftasiga 4–5 kun kardio + umumiy mashqlar. Yondashuvlar orasida 30–45 soniya qisqa dam oling. Ovqatlanishda shirinlik va qovurilgan taomlarni kamaytirib, koʻproq oqsil (tuxum, tovuq, tvorog) va sabzavot isteʼmol qiling.'
  },
  muscle_gain: {
    label: 'Mushak yigʻish',
    summary: 'Haftasiga 3–4 kun kuch mashqlari (Yuqori tana / Oyoq boʻlib). Dam olish 60–90 soniya. Har kuni vazningizga mos oqsil isteʼmol qiling va kamida 7–8 soat uxlang — mushak dam olishda oʻsadi.'
  },
  endurance: {
    label: 'Chidamlilik',
    summary: 'Aylana (circuit) mashqlar va kardioni uygʻunlashtiring. Har hafta takrorlash sonini 1–2 taga yoki plank vaqtini 5 soniyaga oshirib boring.'
  },
  general: {
    label: 'Umumiy sogʻliq',
    summary: 'Barqarorlik eng muhimi! Haftasiga 3–4 kun 25–35 daqiqa mashq, kuniga kamida 8 stakan suv va 7000+ qadam yurish Yangi yilda oʻzingizni tetik his qilishingizga yordam beradi.'
  }
};

export const LEVEL_META = {
  beginner: 'Boshlangʻich: Texnikaga eʼtibor bering, shoshilmang. Ogʻriq boʻlsa darhol toʻxtang.',
  intermediate: 'Oʻrta: Har hafta yuklama yoki takrorlashni asta-sekin oshirib boring.',
  advanced: 'Tajribali: Tempni nazorat qiling (sekin tushish), qisqa dam olish bilan intensivlikni saqlang.'
};

const MONTHS = ['yanvar', 'fevral', 'mart', 'aprel', 'may', 'iyun', 'iyul', 'avgust', 'sentabr', 'oktabr', 'noyabr', 'dekabr'];
export const monthName = m => MONTHS[m];

export function dateKey(d = new Date()) {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}
export function addDays(d, n) {
  return new Date(d.getFullYear(), d.getMonth(), d.getDate() + n);
}
export function mondayOf(d = new Date()) {
  return addDays(d, -((d.getDay() + 6) % 7));
}
export function formatDateUz(iso) {
  const p = String(iso).split('-');
  return p.length === 3 ? `${Number(p[2])}-${MONTHS[Number(p[1]) - 1] || ''}, ${Number(p[0])}` : String(iso);
}
export function clock(sec) {
  const s = Math.max(0, Math.ceil(sec));
  return `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;
}

const clone = x => JSON.parse(JSON.stringify(x));
const num = (v, min, max, def) => {
  const n = Number(v);
  return v !== '' && v !== null && Number.isFinite(n) ? Math.max(min, Math.min(max, n)) : def;
};
const str = (v, max = 120) => (typeof v === 'string' || typeof v === 'number' ? String(v).slice(0, max) : '');
const obj = v => (v && typeof v === 'object' && !Array.isArray(v) ? v : {});
const isDate = v => /^\d{4}-\d{2}-\d{2}$/.test(v);

/** "12,5" and "12.5" both mean 12.5. Anything that is not a weight gives 0. */
export function parseWeight(v) {
  const n = parseFloat(String(v ?? '').replace(',', '.'));
  return Number.isFinite(n) && n > 0 && n <= 500 ? Math.round(n * 100) / 100 : 0;
}

export function defaultState() {
  return {
    onboarded: false,
    activePlanId: 'full_body',
    soundEnabled: true,
    profile: { name: '', height: '', weight: '', targetWeight: '', waterTarget: 8, daysPerWeek: 4, goal: 'general', level: 'beginner' },
    plans: clone(DEFAULT_PLANS),
    sessionDate: '',
    sessionStart: {},
    sessionLogs: {},
    sessionWeights: {},
    cindy: { minutes: 20, rounds: 0 },
    waterByDate: {},
    history: [],
    weightLogs: [],
    reminder: { enabled: false, time: '18:00', days: [1, 3, 5] },
    coachMessages: [{ role: 'coach', text: 'Assalomu alaykum! Savolingizni yozing yoki yuqoridagi tayyor savollardan birini tanlang.' }]
  };
}

function cleanExercise(e) {
  e = obj(e);
  if (!e.id || !e.name) return null;
  return { id: str(e.id, 60), name: str(e.name), muscle: str(e.muscle) || 'Umumiy', sets: Math.round(num(e.sets, 1, 10, 3)), reps: str(e.reps, 40) || '12 marta', rest: Math.round(num(e.rest, 10, 300, 60)), note: str(e.note, 300) };
}

/** Accepts anything (old saves, a backup file, damaged data) and always returns a usable state. */
export function normalizeState(raw) {
  const p = obj(raw), d = defaultState();
  const plans = {};
  for (const [id, pl] of Object.entries({ ...d.plans, ...obj(p.plans) })) {
    const x = obj(pl);
    if (!x.name || !Array.isArray(x.exercises)) continue;
    plans[id] = { id, name: str(x.name, 40), kcalPerSet: num(x.kcalPerSet, 1, 60, 14), exercises: x.exercises.map(cleanExercise).filter(Boolean) };
    if (id === 'spiderman') Object.assign(plans[id], { isAmrap: true, exercises: clone(DEFAULT_PLANS.spiderman.exercises) });
    if (x.custom) plans[id].custom = true;
  }
  const pr = obj(p.profile), rem = obj(p.reminder), cin = obj(p.cindy);
  const history = (Array.isArray(p.history) ? p.history : []).map(obj).filter(h => isDate(h.date)).map((h, i) => ({
    id: str(h.id, 60) || 'h_' + i, date: h.date, planId: str(h.planId, 60), planName: str(h.planName, 90) || 'Mashq',
    setsDone: num(h.setsDone, 0, 999, 0), setsTotal: num(h.setsTotal, 0, 999, 0), kcal: Math.round(num(h.kcal, 0, 9999, 0)), minutes: Math.round(num(h.minutes, 0, 600, 0)), rounds: num(h.rounds, 0, 200, 0),
    items: (Array.isArray(h.items) ? h.items : []).map(obj).filter(x => x.name).map(x => ({ id: str(x.id, 60), name: str(x.name), sets: num(x.sets, 0, 10, 0), reps: str(x.reps, 40), weight: parseWeight(x.weight) }))
  }));
  const s = {
    // people who already used the web page have a history or a name: no welcome screen for them
    onboarded: Boolean(p.onboarded || pr.name || history.length),
    activePlanId: plans[p.activePlanId] ? p.activePlanId : 'full_body',
    soundEnabled: p.soundEnabled !== false,
    profile: {
      name: str(pr.name, 40), height: num(pr.height, 100, 240, ''), weight: num(pr.weight, 25, 250, ''), targetWeight: num(pr.targetWeight, 25, 250, ''),
      waterTarget: Math.round(num(pr.waterTarget, 4, 20, 8)), daysPerWeek: Math.round(num(pr.daysPerWeek, 1, 7, 4)),
      goal: GOAL_META[pr.goal] ? pr.goal : 'general', level: LEVEL_META[pr.level] ? pr.level : 'beginner'
    },
    plans,
    sessionDate: isDate(p.sessionDate) ? p.sessionDate : '',
    sessionStart: obj(p.sessionStart), sessionLogs: {}, sessionWeights: {},
    cindy: { minutes: [10, 15, 20].includes(Number(cin.minutes)) ? Number(cin.minutes) : 20, rounds: Math.round(num(cin.rounds, 0, 200, 0)) },
    waterByDate: Object.fromEntries(Object.entries(obj(p.waterByDate)).filter(([k]) => isDate(k)).map(([k, v]) => [k, Math.round(num(v, 0, 60, 0))])),
    history,
    weightLogs: (Array.isArray(p.weightLogs) ? p.weightLogs : []).map(obj).filter(w => isDate(w.date) && parseWeight(w.weight)).map(w => ({ date: w.date, weight: parseWeight(w.weight) })).sort((a, b) => a.date.localeCompare(b.date)),
    reminder: { enabled: Boolean(rem.enabled), time: /^([01]\d|2[0-3]):[0-5]\d$/.test(rem.time) ? rem.time : '18:00', days: Array.isArray(rem.days) ? [...new Set(rem.days.map(Number))].filter(x => x >= 0 && x <= 6) : [1, 3, 5] },
    coachMessages: (Array.isArray(p.coachMessages) ? p.coachMessages : []).map(obj).filter(m => m.text).slice(-30).map(m => ({ role: m.role === 'user' ? 'user' : 'coach', text: str(m.text, 900) }))
  };
  for (const id of Object.keys(plans)) {
    const lg = obj(obj(p.sessionLogs)[id]), w = obj(obj(p.sessionWeights)[id]);
    s.sessionLogs[id] = Object.fromEntries(Object.entries(lg).filter(([, a]) => Array.isArray(a)).map(([k, a]) => [k, Array.from(a, Boolean).slice(0, 10)]));
    s.sessionWeights[id] = Object.fromEntries(Object.entries(w).map(([k, v]) => [k, str(v, 8)]));
  }
  if (!s.coachMessages.length) s.coachMessages = d.coachMessages;
  return s;
}

/** Rough estimate: the plan's figure is for 70 kg, heavier people burn more. */
const kcalFactor = s => (Number(s.profile.weight) || 70) / 70;

export function planStats(s, planId) {
  const plan = s.plans[planId];
  if (!plan) return { done: 0, total: 0, kcal: 0, pct: 0 };
  if (plan.isAmrap) {
    const r = s.cindy.rounds;
    return { done: r, total: 27, kcal: Math.round(r * 14 * kcalFactor(s)), pct: Math.min(100, Math.round(r / 27 * 100)) };
  }
  const logs = s.sessionLogs[planId] || {};
  let total = 0, done = 0;
  for (const ex of plan.exercises) {
    total += ex.sets;
    done += (logs[ex.id] || []).slice(0, ex.sets).filter(Boolean).length;
  }
  return { done, total, kcal: Math.round(done * plan.kcalPerSet * kcalFactor(s)), pct: total ? Math.round(done / total * 100) : 0 };
}

/** The first set that is not done yet, searching from `fromId` on and then from the start. */
export function nextSet(s, planId, fromId) {
  const ex = s.plans[planId]?.exercises || [], logs = s.sessionLogs[planId] || {};
  const at = Math.max(0, ex.findIndex(e => e.id === fromId));
  for (const e of [...ex.slice(at), ...ex.slice(0, at)]) {
    for (let i = 0; i < e.sets; i++) if (!(logs[e.id] || [])[i]) return { ex: e, set: i };
  }
  return null;
}

/** "30–45 soniya" -> 45, "1 daqiqa" -> 60, "12 marta" -> 0 */
export function timedSeconds(reps) {
  const t = String(reps).toLowerCase(), n = (t.match(/\d+/g) || []).map(Number);
  if (!n.length) return 0;
  if (/soniya|sekund/.test(t)) return Math.min(600, Math.max(...n));
  if (/daqiqa|minut/.test(t)) return Math.min(3600, Math.max(...n) * 60);
  return 0;
}

export function toggleSet(s, planId, exId, set, now = new Date()) {
  const logs = (s.sessionLogs[planId] ||= {}), arr = (logs[exId] ||= []);
  for (let i = 0; i < set; i++) arr[i] = Boolean(arr[i]);
  arr[set] = !arr[set];
  s.sessionDate = dateKey(now);
  if (arr[set] && !s.sessionStart[planId]) s.sessionStart[planId] = now.getTime();
  return arr[set];
}

/** Moves what was done into the history and clears the day's ticks. Returns the record, or null if nothing was done. */
export function finishWorkout(s, planId, now = new Date(), date = dateKey(now)) {
  const plan = s.plans[planId], st = planStats(s, planId);
  if (!plan || !st.done) return null;
  const logs = s.sessionLogs[planId] || {}, w = s.sessionWeights[planId] || {}, start = Number(s.sessionStart[planId]) || 0;
  const mins = start && date === dateKey(now) ? Math.round((now.getTime() - start) / 60000) : 0;
  const rec = {
    id: 'h_' + now.getTime() + '_' + planId, date, planId, planName: plan.name,
    setsDone: st.done, setsTotal: st.total, kcal: st.kcal, minutes: mins > 0 && mins <= 240 ? mins : 0, rounds: plan.isAmrap ? st.done : 0,
    items: plan.isAmrap ? [] : plan.exercises.map(e => ({ id: e.id, name: e.name, sets: (logs[e.id] || []).slice(0, e.sets).filter(Boolean).length, reps: e.reps, weight: parseWeight(w[e.id]) })).filter(x => x.sets)
  };
  s.history.push(rec);
  s.sessionLogs[planId] = {};
  delete s.sessionStart[planId];
  if (plan.isAmrap) s.cindy.rounds = 0;
  return rec;
}

/** A new day starts with clean ticks. Work left unsaved yesterday goes to the history under its own date. */
export function rollover(s, now = new Date()) {
  const today = dateKey(now);
  if (s.sessionDate === today) return 0;
  let saved = 0;
  if (s.sessionDate) for (const id of Object.keys(s.plans)) if (finishWorkout(s, id, now, s.sessionDate)) saved++;
  s.sessionDate = today;
  s.sessionStart = {};
  return saved;
}

export function streak(s, now = new Date()) {
  const days = new Set(s.history.map(h => h.date));
  let d = days.has(dateKey(now)) ? now : addDays(now, -1), n = 0;
  while (days.has(dateKey(d))) { n++; d = addDays(d, -1); }
  return n;
}

/** Different days trained since Monday */
export function weekDays(s, now = new Date()) {
  const from = dateKey(mondayOf(now)), to = dateKey(now);
  return new Set(s.history.filter(h => h.date >= from && h.date <= to).map(h => h.date)).size;
}

/** Heaviest weight per exercise, from the history */
export function records(s) {
  const best = {};
  for (const h of s.history) for (const x of h.items) {
    if (x.weight && (!best[x.id] || x.weight > best[x.id].weight)) best[x.id] = { id: x.id, name: x.name, weight: x.weight, date: h.date };
  }
  return Object.values(best).sort((a, b) => b.date.localeCompare(a.date));
}
export function lastWeight(s, exId) {
  for (let i = s.history.length - 1; i >= 0; i--) {
    const x = s.history[i].items.find(y => y.id === exId && y.weight);
    if (x) return x.weight;
  }
  return 0;
}

const GOAL_PLANS = { weight_loss: ['full_body', 'cardio', 'lower'], muscle_gain: ['upper', 'lower', 'full_body'], endurance: ['cardio', 'full_body', 'lower'], general: ['full_body', 'upper', 'lower', 'cardio'] };
/** The plan for this goal that was done longest ago */
export function suggestPlan(s) {
  const last = id => s.history.reduce((m, h) => (h.planId === id && h.date > m ? h.date : m), '');
  return GOAL_PLANS[s.profile.goal].filter(id => s.plans[id]?.exercises.length).sort((a, b) => last(a).localeCompare(last(b)))[0] || 'full_body';
}

export function bmi(height, weight) {
  const h = Number(height), w = Number(weight);
  return h > 0 && w > 0 ? w / (h / 100) ** 2 : 0;
}

/** Ready-made answers chosen by the words in the question. It is not an AI and works without the internet. */
export function coachReply(s, question, now = new Date()) {
  const words = String(question || '').toLowerCase().replace(/[ʻʼ’‘`']/g, '').split(/[^a-zа-яё0-9]+/).filter(Boolean);
  const has = (...k) => words.some(w => k.some(x => w.startsWith(x)));
  const goal = s.profile.goal, st = planStats(s, s.activePlanId), water = s.waterByDate[dateKey(now)] || 0, target = s.profile.waterTarget;
  if (has('ogri', 'jarohat', 'shikast', 'yurak', 'boshim', 'shish', 'homila')) {
    return 'Oʻtkir ogʻriq, bosh aylanishi yoki koʻkrakda noqulaylik boʻlsa, mashqni darhol toʻxtating va shifokorga murojaat qiling. Mashqdan 1–2 kun keyingi yengil mushak ogʻrigʻi odatiy hol: yengil yurish, suv va uyqu yordam beradi.';
  }
  if (has('uyqu', 'uxla')) return 'Kattalarga odatda kuniga 7–9 soat uyqu kerak. Mushak ham, kuch ham aynan dam olishda tiklanadi. Yomon uxlagan kuningiz yengilroq reja tanlang.';
  if (has('suv', 'chanqa')) return `Bugun ${water}/${target} stakan suv ichdingiz. ${water >= target ? 'Kunlik maqsad bajarildi!' : 'Mashqdan oldin va keyin bittadan stakan iching.'}`;
  if (has('ovqat', 'yeyish', 'yey', 'dieta', 'nonushta', 'oqsil', 'kaloriya')) {
    if (goal === 'weight_loss') {
      return 'Ozish uchun kaloriya tanqisligi muhim: nonushtada tuxum yoki suli yormasi (kasha), tushlikda tovuq/baliq + koʻp sabzavot, kechqurun esa yengil tvorog yoki salat. Shirin ichimlik va oq nonni cheklang.';
    }
    if (goal === 'muscle_gain') {
      return 'Mushak yigʻish uchun kuniga 3–4 marta toʻyimli ovqatlaning: tovuq goʻshti, tuxum, mol goʻshti, guruch, grechka va yongʻoq. Mashqdan keyin 1–2 soat ichida oqsilli ovqat yeng.';
    }
    return 'Muvozanatli ovqatlaning: har bir taomda oqsil (goʻsht/tuxum/tvorog), foydali uglevod (grechka, guruch, suli) va sabzavot boʻlsin. Kuniga kamida ' + target + ' stakan suv iching.';
  }
  if (has('isin', 'razminka', 'boshla')) {
    return 'Mashqdan oldin 5–7 daqiqa isining: boʻyin, yelka, bel va tizzalarni sekin aylantiring (har biri 10 marta), soʻng 1 daqiqa joyida yengil qadam tashlang yoki sakrang. Shundan keyin asosiy mashqlarga oʻting!';
  }
  if (has('dam', 'tanaffus', 'taymer', 'timer')) {
    if (goal === 'weight_loss') return 'Ozish maqsadida yondashuvlar orasida 30–45 soniya dam olish maʼqul. Yuqoridagi taymer tugmasini bosib kuzatib boring.';
    if (goal === 'muscle_gain') return 'Kuch va mushak uchun 60–90 soniya dam oling — keyingi yondashuvda kuchingiz tiklanadi.';
    return 'Oʻrtacha 45–60 soniya dam oling. Agar nafas rostlash qiyin boʻlsa, 90 soniyagacha choʻzishingiz mumkin.';
  }
  if (has('tahlil', 'natija', 'progres')) {
    const wd = weekDays(s, now), left = s.profile.daysPerWeek - wd;
    const wl = s.weightLogs, diff = wl.length > 1 ? Math.round((wl.at(-1).weight - wl[0].weight) * 10) / 10 : 0;
    return `Bugungi reja: ${st.done}/${st.total} (${st.pct}%), suv ${water}/${target} stakan. Shu hafta ${wd}/${s.profile.daysPerWeek} kun mashq qildingiz${left > 0 ? `, maqsadgacha ${left} kun qoldi` : ', haftalik maqsad bajarildi'}. Jami ${s.history.length} ta mashq, ketma-ket ${streak(s, now)} kun.${diff ? ` Birinchi yozuvdan beri vazningiz ${diff > 0 ? '+' : '−'}${Math.abs(diff)} kg.` : ''}`;
  }
  if (has('motiv', 'charch', 'dangasa', 'qiyin')) return 'Eng qiyin qadam — birinchi 5 daqiqani boshlash. Ideal boʻlish shart emas: bugun bitta mashqni bajarsangiz ham, odatni saqlab qolasiz.';
  if (has('spider', 'cindy', 'tom', 'holland')) return 'Spider-Man (Cindy) mashqi: 20 daqiqa davomida 5 tortilish, 10 otjimaniye va 15 prisedaniye. Tom Holland rekordi: 27 aylana. Boshlanishiga 10 daqiqalik variantni tanlang.';
  return 'Bu savolga tayyor javobim yoʻq. Men ovqatlanish, isinish, dam olish, uyqu, suv, ogʻriq, natija tahlili va motivatsiya haqida javob bera olaman.';
}
