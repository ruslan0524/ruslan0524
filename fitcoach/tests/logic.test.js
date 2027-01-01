import test from 'node:test';
import assert from 'node:assert/strict';
import * as L from '../src/logic.js';
const at = (d, h = 12) => new Date(`${d}T${String(h).padStart(2, '0')}:00:00`);
const fresh = () => L.normalizeState(null);

test('damaged or hostile data still gives a usable state', () => {
  for (const x of [null, 5, 'x', [], { plans: 3, history: 'a', profile: null, sessionLogs: [1] }, { history: [null, { date: 'x' }, { date: '2026-01-01', setsDone: '<b>' }] }]) {
    const s = L.normalizeState(x);
    assert.ok(s.plans.full_body.exercises.length === 5 && Array.isArray(s.history));
  }
  const s = L.normalizeState({ plans: { full_body: { name: 'F', exercises: [{ id: 'a', name: 'A', sets: '<img>', rest: 'x' }] } } });
  assert.equal(s.plans.full_body.exercises[0].sets, 3);
  assert.equal(s.plans.full_body.exercises[0].rest, 60);
});
test('a save from the old web page is kept and skips the welcome screen', () => {
  const s = L.normalizeState({ profile: { name: 'Ali', weight: '80' }, history: [{ id: 'h1', date: '2026-12-30', planId: 'upper', planName: 'Yuqori tana', setsDone: 9, setsTotal: 13, kcal: 108 }], weightLogs: [{ date: '2026-12-30', weight: 80 }] });
  assert.equal(s.onboarded, true); assert.equal(s.history[0].setsDone, 9); assert.equal(s.profile.weight, 80); assert.equal(s.weightLogs.length, 1);
});
test('normalize is stable: saving and loading changes nothing', () => {
  const s = fresh(); L.rollover(s, at('2027-01-01')); L.toggleSet(s, 'full_body', 'fb1', 2, at('2027-01-01')); s.sessionWeights.full_body = { fb1: '12,5' };
  const a = JSON.parse(JSON.stringify(s));
  assert.deepEqual(JSON.parse(JSON.stringify(L.normalizeState(a))), a);
});
test('sets, finishing, weights and records', () => {
  const s = fresh(), d = at('2027-01-01'); L.rollover(s, d);
  assert.equal(L.finishWorkout(s, 'upper', d), null);
  L.toggleSet(s, 'upper', 'up2', 0, d); L.toggleSet(s, 'upper', 'up2', 1, d); L.toggleSet(s, 'upper', 'up2', 1, d); s.sessionWeights.upper = { up2: '12,5' };
  assert.equal(L.planStats(s, 'upper').done, 1);
  const r = L.finishWorkout(s, 'upper', new Date(d.getTime() + 25 * 60000));
  assert.equal(r.minutes, 25); assert.deepEqual(r.items.map(x => [x.id, x.sets, x.weight]), [['up2', 1, 12.5]]);
  assert.equal(L.planStats(s, 'upper').done, 0); assert.equal(L.records(s)[0].weight, 12.5); assert.equal(L.lastWeight(s, 'up2'), 12.5);
});
test('a new day clears the ticks and files unsaved work under its own date', () => {
  const s = fresh(); L.rollover(s, at('2027-01-01')); L.toggleSet(s, 'full_body', 'fb1', 0, at('2027-01-01', 23));
  assert.equal(L.rollover(s, at('2027-01-01', 23)), 0);
  assert.equal(L.rollover(s, at('2027-01-02', 8)), 1);
  assert.equal(s.history[0].date, '2027-01-01'); assert.equal(L.planStats(s, 'full_body').done, 0); assert.equal(L.rollover(s, at('2027-01-02', 9)), 0);
});
test('next set walks through the plan and wraps around', () => {
  const s = fresh(), d = at('2027-01-01'); s.plans.t = { id: 't', name: 'T', kcalPerSet: 1, exercises: [{ id: 'a', sets: 2, reps: '1', rest: 30 }, { id: 'b', sets: 1, reps: '1', rest: 30 }] };
  const go = from => { const n = L.nextSet(s, 't', from); return n && n.ex.id + n.set; };
  assert.equal(go(), 'a0'); assert.equal(go('b'), 'b0'); L.toggleSet(s, 't', 'b', 0, d); assert.equal(go('b'), 'a0');
  L.toggleSet(s, 't', 'a', 0, d); L.toggleSet(s, 't', 'a', 1, d); assert.equal(go('a'), null);
});
test('streak and week', () => {
  const s = fresh(); s.history = ['2026-12-27', '2026-12-28', '2026-12-30', '2026-12-31', '2026-12-31'].map((date, i) => ({ id: String(i), date, items: [] }));
  assert.equal(L.streak(s, at('2027-01-01')), 2); assert.equal(L.streak(s, at('2027-01-02')), 0);
  assert.equal(L.weekDays(s, at('2027-01-01')), 3); assert.equal(L.weekDays(s, at('2027-01-04')), 0);
});
test('reading numbers from text', () => {
  assert.deepEqual(['30–45 soniya', '1 daqiqa', '12–15 marta', '', '10 marta (har oyoq)'].map(L.timedSeconds), [45, 60, 0, 0, 0]);
  assert.deepEqual(['12,5', '12.5', 'abc', '-3', '900'].map(L.parseWeight), [12.5, 12.5, 0, 0, 0]);
  assert.equal(L.clock(59.2), '01:00'); assert.equal(L.clock(0), '00:00');
});
test('suggestion prefers the plan not done for longest', () => {
  const s = fresh(); s.profile.goal = 'muscle_gain'; assert.equal(L.suggestPlan(s), 'upper');
  s.history.push({ id: '1', date: '2027-01-01', planId: 'upper', items: [] }); assert.equal(L.suggestPlan(s), 'lower');
});
test('coach answers the right topic with any apostrophe', () => {
  const s = fresh(), a = q => L.coachReply(s, q);
  assert.match(a("Tizzam og'riyapti"), /shifokor/); assert.match(a('Tizzam ogʻriyapti'), /shifokor/);
  assert.match(a('Yondashuvlar orasida qancha dam olay?'), /soniya/); assert.match(a('Ovqatlanish qanday boʻlsin?'), /taom/);
  assert.match(a('Mashqdan oldin qanday isinish kerak?'), /isining/); assert.match(a('Bugungi natijamni tahlil qil'), /Bugungi reja/);
  assert.match(a('Spider-Man Cindy mashqi haqida'), /20 daqiqa/); assert.match(a('Menga motivatsiya ber!'), /5 daqiqani/);
  assert.match(a('Odamlar avtomatda nima qiladi'), /tayyor javobim yoʻq/);
});
