// CINEMA MONTAJI — sahna vaqtlari, fokus kalitlari, matnlar. Faqat shu faylni tahrirlang.
// Koordinatlar skrinshot birliklarida (telefon rasmi 454 x 1005).
import type { Rect } from './timeline';
export type Key = { t: number; rect: Rect | null; z: number; label?: string }; // t: sahna boshidan soniya, rect=null -> umumiy plan
export type Tap = { t: number; x: number; y: number };
export type CScene = { id: 'bosh' | 'grammatika' | 'yutuqlar' | 'lugat'; n: string; from: number; to: number; img: string; text: string; keys: Key[]; taps?: Tap[] };

export const R = {
  daraja: { x: 28, y: 457, w: 396, h: 221 }, maqsad: { x: 28, y: 696, w: 396, h: 172 },
  tabs: { x: 28, y: 313, w: 396, h: 62 }, boshlash: { x: 28, y: 390, w: 396, h: 160 },
  xp: { x: 28, y: 198, w: 396, h: 157 }, level: { x: 28, y: 553, w: 396, h: 140 },
  prog: { x: 28, y: 206, w: 396, h: 82 }, modes: { x: 28, y: 303, w: 396, h: 150 }, card: { x: 28, y: 522, w: 396, h: 340 },
};
export const TABS = [[34, 127], [130, 226], [230, 324], [326, 422]]; // A1 A2 B1 B2 (y 321, h 50)
export const CSCENES: CScene[] = [
  { id: 'bosh', n: '1/4', from: 3, to: 7, img: 'screens/bosh.png', text: 'O‘rganish endi [qiziqarli!]',
    keys: [{ t: 0.95, rect: R.daraja, z: 1.7, label: 'Joriy daraja' }, { t: 2.45, rect: R.maqsad, z: 1.7, label: 'Bugungi maqsad' }, { t: 3.7, rect: null, z: 1 }] },
  { id: 'grammatika', n: '2/4', from: 7, to: 11, img: 'screens/grammatika.png', text: 'Grammatikani [bosqichma-bosqich] o‘rganing.',
    keys: [{ t: 0.65, rect: R.tabs, z: 1.75, label: 'Darajani tanlang' }, { t: 2.35, rect: R.boshlash, z: 1.7, label: 'Boshlash: Aussprache' }, { t: 3.75, rect: null, z: 1 }], taps: [{ t: 3.05, x: 176, y: 501 }] },
  { id: 'yutuqlar', n: '3/4', from: 11, to: 15, img: 'screens/yutuqlar.png', text: 'Har bir qadamingiz — [yangi yutuq!]',
    keys: [{ t: 0.75, rect: R.xp, z: 1.7, label: 'Jami XP' }, { t: 2.0, rect: R.level, z: 1.7, label: '2-daraja · 102 / 200 XP' }, { t: 3.5, rect: null, z: 1 }] },
  { id: 'lugat', n: '4/4', from: 15, to: 19, img: 'screens/lugat.png', text: 'Yangi so‘zlar va [interaktiv mashqlar.]',
    keys: [{ t: 0.7, rect: R.prog, z: 1.7, label: 'So‘zlar o‘zlashtirilgan' }, { t: 1.55, rect: R.modes, z: 1.55, label: 'Kartochkalar' }, { t: 2.2, rect: R.card, z: 1.4, label: 'Hallo' }, { t: 3.75, rect: null, z: 1 }], taps: [{ t: 3.25, x: 226, y: 826 }] },
];
export const FINAL = { from: 19, tag: 'Nemis tilini o‘rganish sari [yangi qadam!]', soon: 'TEZ ORADA', handle: '@lernify.app', follow: 'Bizni kuzatib boring!' };
export const INTRO = { word: 'HALLO!', sub: 'Nemis tilini [o‘rganmoqchimisiz?]' };
