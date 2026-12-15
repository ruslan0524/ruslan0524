// Tailwind build sozlamasi. Natija core/static/core/tw.css (git'da saqlanadi, serverda build kerak emas).
//
// Dizayn tizimi: Hallmark · Coral (iliq qog'oz, siyoh, bitta marjon urg'u). Palitra OKLCH'da tuzilib,
// eski Telegram brauzerlari uchun HEX'ga o'giriladi. Shablonlardagi klass nomlari o'zgarmagan:
// `slate` = iliq neytral, `brand` = siyoh, qolgan "rang oilalari" (kurs ranglari) past to'yinishli.

// ---- OKLCH -> sRGB HEX ----
function oklchToHex(L, C, H) {
  const h = (H * Math.PI) / 180;
  const a = C * Math.cos(h), b = C * Math.sin(h);
  const l_ = L + 0.3963377774 * a + 0.2158037573 * b;
  const m_ = L - 0.1055613458 * a - 0.0638541728 * b;
  const s_ = L - 0.0894841775 * a - 1.291485548 * b;
  const l = l_ ** 3, m = m_ ** 3, s = s_ ** 3;
  const lin = [
    4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
    -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
    -0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s,
  ];
  const enc = (x) => {
    x = Math.min(1, Math.max(0, x));
    const v = x <= 0.0031308 ? 12.92 * x : 1.055 * x ** (1 / 2.4) - 0.055;
    return Math.round(v * 255).toString(16).padStart(2, '0');
  };
  return '#' + lin.map(enc).join('');
}

// Bir rang oilasi: 50..900 (yorug'lik pog'onalari) va to'yinish cho'qqisi `c` (500-600 atrofida).
const STEPS = { 50: 97.5, 100: 94.5, 200: 89, 300: 81, 400: 69, 500: 58, 600: 49, 700: 41, 800: 33, 900: 25 };
const CHROMA = { 50: 0.1, 100: 0.2, 200: 0.38, 300: 0.6, 400: 0.82, 500: 1, 600: 1, 700: 0.9, 800: 0.75, 900: 0.6 };
function ramp(hue, c) {
  const out = {};
  for (const k of Object.keys(STEPS)) out[k] = oklchToHex(STEPS[k] / 100, c * CHROMA[k], hue);
  return out;
}

// Iliq neytral (qog'oz, chiziq, matn). 500 = muted matn (kontrast >= 4.5 oq-iliq fonda).
const warm = {
  50: oklchToHex(0.975, 0.005, 60), 100: oklchToHex(0.945, 0.007, 55), 200: oklchToHex(0.895, 0.009, 55),
  300: oklchToHex(0.81, 0.011, 55), 400: oklchToHex(0.68, 0.012, 50), 500: oklchToHex(0.5, 0.013, 45),
  600: oklchToHex(0.42, 0.013, 42), 700: oklchToHex(0.33, 0.013, 40), 800: oklchToHex(0.27, 0.012, 38),
  900: oklchToHex(0.21, 0.012, 38), 950: oklchToHex(0.16, 0.01, 38),
};
// Siyoh (asosiy tugma, faol belgi): neytraldan biroz to'q.
const ink = {
  50: oklchToHex(0.955, 0.006, 55), 100: oklchToHex(0.93, 0.008, 52), 200: oklchToHex(0.87, 0.01, 50),
  300: oklchToHex(0.78, 0.012, 48), 400: oklchToHex(0.62, 0.014, 45), 500: oklchToHex(0.48, 0.014, 42),
  600: oklchToHex(0.38, 0.014, 40), 700: oklchToHex(0.3, 0.013, 40), 800: oklchToHex(0.22, 0.011, 40),
  900: oklchToHex(0.17, 0.01, 40),
};

const hues = { // oila: [hue, to'yinish cho'qqisi]. Past to'yinish: kurs ranglari tinch, lekin ajratiladi.
  emerald: [155, 0.095], teal: [195, 0.075], sky: [240, 0.085], indigo: [268, 0.09], violet: [300, 0.085],
  fuchsia: [340, 0.09], rose: [18, 0.15], red: [27, 0.17], orange: [52, 0.12], amber: [78, 0.11], lime: [125, 0.1],
};
const families = {};
for (const [name, [h, c]] of Object.entries(hues)) families[name] = ramp(h, c);

const colors = ['indigo', 'emerald', 'sky', 'violet', 'amber', 'lime', 'orange', 'rose', 'slate', 'fuchsia', 'teal', 'red'];
const shade = '32% 0.03 50'; // yagona yorug'lik chapdan: soya o'ngga tushadi
const edge = `inset 0 1px 0 rgba(255,255,255,.9), inset 0 -1px 0 ${oklchToHex(0.32, 0.03, 50)}12, 0 0 0 .5px ${oklchToHex(0.32, 0.03, 50)}38, 0 1px 0 ${oklchToHex(0.32, 0.03, 50)}1f`;

module.exports = {
  content: ['./core/templates/**/*.html', './core/**/*.py', './core/static/core/*.js'],
  // Fan va nishon ranglari Python/shablonda dinamik tuziladi (bg-{{ color }}-50), shuning uchun oldindan beriladi
  safelist: [{ pattern: new RegExp('^(bg|text|ring|from|to)-(' + colors.join('|') + ')-(50|100|200|400|500|600|700)$') }],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Geist', 'ui-sans-serif', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'Helvetica Neue', 'Arial', 'sans-serif'],
        mono: ['"Geist Mono"', 'ui-monospace', 'SFMono-Regular', 'Menlo', 'monospace'],
      },
      colors: {
        white: oklchToHex(0.988, 0.0045, 80),   // "paxta" qog'oz: toza oq emas
        slate: warm,
        gray: warm,
        brand: ink,
        ...families,
        coral: { DEFAULT: oklchToHex(0.54, 0.165, 29), soft: oklchToHex(0.74, 0.125, 30) },
      },
      borderRadius: { md: '6px', lg: '6px', xl: '8px', '2xl': '8px', '3xl': '10px' },
      boxShadow: {
        sm: `${edge}, 6px 5px 10px -8px ${oklchToHex(0.32, 0.03, 50)}4d`,
        DEFAULT: `${edge}, 6px 5px 10px -8px ${oklchToHex(0.32, 0.03, 50)}4d`,
        md: `${edge}, 8px 7px 14px -8px ${oklchToHex(0.32, 0.03, 50)}4d`,
        lg: `${edge}, 12px 10px 18px -8px ${oklchToHex(0.32, 0.03, 50)}4d`,
        xl: `${edge}, 12px 10px 18px -8px ${oklchToHex(0.32, 0.03, 50)}4d`,
      },
    },
  },
};
