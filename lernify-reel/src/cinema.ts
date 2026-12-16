// CINEMA MONTAJI — sahna vaqtlari, fokus kalitlari, matnlar. Faqat shu faylni tahrirlang.
// Koordinatlar ASL skrinshot pikselida (720 x 1570), faqat Bosh sahifa uchun taxminiy (marketing rasmidan olingan).
import type { Rect } from './timeline';
export type Key = { t: number; rect: Rect | null; z: number; label?: string; screen?: 1 | 2 }; // t: sahna boshidan soniya; rect=null -> umumiy plan
export type Tap = { t: number; x: number; y: number };
export type CScene = { id: 'bosh' | 'grammatika' | 'yutuqlar' | 'lugat'; n: string; from: number; to: number; img: string; img2?: string; swapAt?: number; text: string; keys: Key[]; taps?: Tap[] };

export const SW = 720, SHH = 1570; // skrinshot o'lchami
export const R = {
  daraja: { x: 28, y: 705, w: 664, h: 375 }, maqsad: { x: 28, y: 1090, w: 664, h: 290 },
  tabs: { x: 28, y: 473, w: 664, h: 104 }, boshlash: { x: 28, y: 603, w: 664, h: 268 },
  xp: { x: 28, y: 278, w: 664, h: 262 }, level: { x: 28, y: 873, w: 664, h: 233 },
  prog: { x: 28, y: 292, w: 664, h: 138 }, card: { x: 28, y: 822, w: 664, h: 578 },
  q1: { x: 40, y: 570, w: 640, h: 180 },
};
export const TABS = [[38, 193], [200, 356], [362, 520], [526, 684]]; // A1 A2 B1 B2 (y 483, h 84)
export const CSCENES: CScene[] = [
  { id: 'bosh', n: '1/4', from: 3, to: 6.6, img: 'screens4k/bosh.png', text: 'O‘rganish endi [qiziqarli!]',
    keys: [{ t: 0.85, rect: R.daraja, z: 1.3, label: 'Joriy daraja' }, { t: 2.0, rect: R.maqsad, z: 1.3, label: 'Bugungi maqsad' }, { t: 3.15, rect: null, z: 1 }] },
  { id: 'grammatika', n: '2/4', from: 6.6, to: 10.2, img: 'screens4k/grammatika.png', text: 'Grammatikani [bosqichma-bosqich] o‘rganing.',
    keys: [{ t: 0.6, rect: R.tabs, z: 1.35, label: 'Darajani tanlang' }, { t: 2.2, rect: R.boshlash, z: 1.3, label: 'Boshlash: Aussprache' }, { t: 3.3, rect: null, z: 1 }], taps: [{ t: 2.75, x: 277, y: 789 }] },
  { id: 'yutuqlar', n: '3/4', from: 10.2, to: 13.8, img: 'screens4k/yutuqlar.png', text: 'Har bir qadamingiz — [yangi yutuq!]',
    keys: [{ t: 0.7, rect: R.xp, z: 1.3, label: 'Jami XP' }, { t: 1.8, rect: R.level, z: 1.35, label: '2-daraja · 102 / 200 XP' }, { t: 3.2, rect: null, z: 1 }] },
  { id: 'lugat', n: '4/4', from: 13.8, to: 19, img: 'screens4k/lugat.png', img2: 'screens4k/test.png', swapAt: 3.75, text: 'Yangi so‘zlar va [interaktiv mashqlar.]',
    keys: [{ t: 0.65, rect: R.prog, z: 1.35, label: 'So‘zlar o‘zlashtirilgan' }, { t: 1.4, rect: R.card, z: 1.2, label: 'Hallo' }, { t: 3.25, rect: null, z: 1 }, { t: 4.0, rect: R.q1, z: 1.3, label: 'Lektionstest', screen: 2 }, { t: 4.75, rect: null, z: 1, screen: 2 }],
    taps: [{ t: 2.95, x: 360, y: 1333 }] },
];
export const FINAL = { from: 19, tag: 'Nemis tilini o‘rganish sari [yangi qadam!]', soon: 'TEZ ORADA', handle: '@lernify.app', follow: 'Bizni kuzatib boring!' };
export const INTRO = { word: 'HALLO!', sub: 'Nemis tilini [o‘rganmoqchimisiz?]' };
