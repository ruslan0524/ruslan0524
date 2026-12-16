// MONTAJ MA'LUMOTLARI: matnlar, vaqtlar, urg'u (highlight) joylari shu yerda. Videoni o'zgartirish uchun faqat shu faylni tahrirlang.
// Koordinatlar "skrinshot birliklari"da: telefon rasmi 454 x 1005 birlik (2x PNG = 908 x 2010 px).
export const FPS = 30;
export const W = 1080;
export const H = 1920;
export const DURATION = 23; // soniya

export type Rect = { x: number; y: number; w: number; h: number };
export type Scene = {
  id: string; from: number; to: number;
  img?: string;
  /** [qavs ichidagi] so'zlar oltin rangda ko'rinadi */
  text: string;
  /** Sekin yaqinlashish: oxirgi masshtab va markaz (%) */
  zoom?: { to: number; ox: number; oy: number };
  /** Urg'u ramkalari: sahna boshidan t0..t1 soniya */
  hl?: (Rect & { t0: number; t1: number })[];
  /** Bitta ramka ketma-ket sakraydi (A1 → A2 → B1 → B2) */
  seq?: { rects: Rect[]; t0: number; step: number };
};

// Tekshirilgan skrinshot koordinatlari (assets/screens/*.png, 454x1005 birlik)
const TAB = (x0: number, x1: number): Rect => ({ x: x0, y: 321, w: x1 - x0, h: 50 });

export const SCENES: Scene[] = [
  { id: 'logo', from: 0, to: 3, text: 'Nemis tilini [o‘rganmoqchimisiz?]' },
  { id: 'bosh', from: 3, to: 7, img: 'screens/bosh.png', text: 'O‘rganish endi [qiziqarli!]', zoom: { to: 1.12, ox: 50, oy: 38 } },
  {
    id: 'grammatika', from: 7, to: 11, img: 'screens/grammatika.png', text: 'Grammatikani [bosqichma-bosqich] o‘rganing.', zoom: { to: 1.14, ox: 50, oy: 36 },
    seq: { rects: [TAB(34, 127), TAB(130, 226), TAB(230, 324), TAB(326, 422)], t0: 0.8, step: 0.7 },
  },
  {
    id: 'lugat', from: 11, to: 15, img: 'screens/lugat.png', text: 'Yangi so‘zlar va [interaktiv mashqlar.]', zoom: { to: 1.16, ox: 50, oy: 62 },
    hl: [{ x: 28, y: 524, w: 398, h: 338, t0: 0.8, t1: 4.4 }],
  },
  {
    id: 'yutuqlar', from: 15, to: 19, img: 'screens/yutuqlar.png', text: 'Har bir qadamingiz — [yangi yutuq!]', zoom: { to: 1.12, ox: 50, oy: 40 },
    hl: [{ x: 28, y: 198, w: 192, h: 157, t0: 0.7, t1: 2.2 }, { x: 28, y: 556, w: 398, h: 139, t0: 2.2, t1: 4.4 }],
  },
  { id: 'final', from: 19, to: 23, text: 'Lernify bilan [boshlang!]' },
];
export const HANDLE = '@lernify.app';
export const FAN = ['screens/yutuqlar.png', 'screens/grammatika.png', 'screens/lugat.png', 'screens/bosh.png'];
