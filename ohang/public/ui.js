// Small building blocks of the page: elements, icons, buttons, messages, questions, sliding pill, colour theme.
import { ICONS } from './icons.js';
export const $ = (s, r = document) => r.querySelector(s);
export const el = (tag, props = {}, ...kids) => { const n = Object.assign(document.createElement(tag), props); n.append(...kids); return n; };
export const store = { get: (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } }, set: (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* full or blocked */ } } };

export function icon(name, cls = '') {
  const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('class', `ic ${cls}`.trim()); s.setAttribute('aria-hidden', 'true'); s.innerHTML = ICONS[name]; return s;
}
/** Elements written in the page as <i data-icon="name"></i>. */
export const fillIcons = (root = document) => { for (const i of root.querySelectorAll('i[data-icon]')) i.replaceWith(icon(i.dataset.icon)); };
export const button = (text, cls, onclick, pic) => { const b = el('button', { type: 'button', className: cls }); if (pic) b.append(icon(pic)); if (text) b.append(el('span', { textContent: text })); b.onclick = () => onclick(b); return b; };
export const iconButton = (name, label, cls, onclick) => Object.assign(button('', `icon ${cls}`, onclick, name), { ariaLabel: label, title: label });
/** Changes the words (and the icon) of a button, keeping the rest. */
export function relabel(b, text, pic) { $('span', b).textContent = text; if (pic) $('svg', b)?.replaceWith(icon(pic)); }

// ---------- short messages
const box = el('div', { id: 'toasts', role: 'status', ariaLive: 'polite' }); box.setAttribute('popover', 'manual'); document.body.append(box);
export function toast(text, kind = 'ok') {
  const t = el('div', { className: `toast ${kind}` }, icon(kind === 'ok' ? 'circle-check' : kind === 'error' ? 'circle-alert' : 'info'), el('p', { textContent: text }));
  if (box.showPopover) { if (box.matches(':popover-open')) box.hidePopover(); box.showPopover(); } // above an open dialog
  const gone = () => { t.classList.add('out'); setTimeout(() => t.remove(), 200); };
  t.onclick = gone; setTimeout(gone, kind === 'error' ? 8000 : 3500); while (box.childElementCount > 2) box.firstChild.remove(); box.append(t);
}

// ---------- questions instead of the browser's own windows
/** → true / false, or with `input` the typed text / null. */
export function ask(title, { text = '', yes = 'Davom etish', danger = false, input } = {}) {
  return new Promise((done) => {
    const field = input !== undefined && el('input', { type: 'text', value: input, maxLength: 80, ariaLabel: title }), no = button('Bekor qilish', 'second', () => d.close());
    const go = el('button', { className: danger ? 'danger' : 'primary', value: 'ok', textContent: yes });
    const d = el('dialog', { className: 'ask' }, el('form', { method: 'dialog' }, el('h2', { textContent: title }), ...(text ? [el('p', { textContent: text })] : []), ...(field ? [field] : []), el('div', { className: 'tools end' }, no, go)));
    d.onclose = () => { const ok = d.returnValue === 'ok'; d.remove(); done(field ? (ok ? field.value.trim() || null : null) : ok); };
    document.body.append(d); d.showModal(); if (field) field.select(); else (danger ? no : go).focus();
  });
}
/** A dialog also closes with a press outside of it. */
export const closable = (d) => { d.addEventListener('pointerdown', (e) => { if (e.target === d) d.close(); }); return d; };

// ---------- the pill that slides under the chosen item
const pills = new Map();
const place = (list) => { const { pill, active } = pills.get(list), a = $(active, list); pill.hidden = !a; if (!a) return; pill.style.width = `${a.offsetWidth}px`; pill.style.transform = `translateX(${a.offsetLeft}px)`; requestAnimationFrame(() => pill.classList.add('moves')); };
const sizes = new ResizeObserver((es) => { for (const e of es) place(e.target.closest('.seg')); });
export function slider(list, active) {
  if (!pills.has(list)) { const pill = el('span', { className: 'pill' }); pill.ariaHidden = 'true'; list.prepend(pill); pills.set(list, { pill, active }); sizes.observe(list); list.addEventListener('change', () => place(list)); } place(list);
}
/** Radio buttons in one row with a sliding pill. Has `value` like a select. */
export function segmented(name, label, pairs, value, onchange) {
  const box = el('fieldset', { className: 'seg' }, el('legend', { className: 'sr', textContent: label }), ...pairs.map(([v, t]) => { const r = el('input', { type: 'radio', name, value: v, checked: v === value }); r.onchange = () => onchange(v); return el('label', {}, r, t); }));
  return withValue(box, () => slider(box, 'label:has(:checked)'));
}
/** The same choice as chips that wrap. */
export const chips = (name, label, pairs) => withValue(el('fieldset', { className: 'picks' }, el('legend', { textContent: label }), ...pairs.map(([v, t]) => el('label', {}, el('input', { type: 'radio', name, value: v }), t))));
function withValue(box, after = () => {}) {
  Object.defineProperty(box, 'value', { get: () => $('input:checked', box)?.value, set: (v) => { for (const r of box.querySelectorAll('input')) r.checked = r.value === v; after(); } }); after(); return box;
}

// ---------- light and dark
const dark = matchMedia('(prefers-color-scheme: dark)');
export const theme = {
  get choice() { return store.get('ohang-theme', 'light'); },
  get now() { return document.documentElement.dataset.theme; },
  set(choice) { store.set('ohang-theme', choice); this.apply(); },
  apply() { const c = this.choice, now = c === 'auto' ? (dark.matches ? 'dark' : 'light') : c; document.documentElement.dataset.theme = now; window.ohang?.bars?.(now === 'dark'); dispatchEvent(new Event('themed')); },
};
dark.addEventListener('change', () => theme.apply());
