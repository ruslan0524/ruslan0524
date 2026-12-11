# PANDI — THE WORLD ADVENTURER · seriya bibliyasi

**Auditoriya:** 8–12 yosh · **Til:** o‘zbek (lotin) · **Format:** YouTube Shorts 9:16, 1080x1920, 30–60 s.
**Maqsad:** quvnoq sarguzasht orqali dunyo haqida to‘g‘ri va qiziq narsani o‘rgatish.

## Asosiy qahramon: Pandi
Dumaloq momiq oq-qora ayiq bolasi, katta ifodali ko‘zlar, yumaloq qora quloqlar, qisqa oyoqlar, kichik **yorqin qizil** sayohat ryukzagi. Qiziquvchan, jasur, do‘stona.
Doimiy spetsifikatsiya: `characters/pandi.json` (har bir prompt unga tayanadi). Lokal 3D modeli: `src/characters/Pandi3D.tsx` — **bitta komponent**, shuning uchun barcha epizodlarda bir xil. O‘zgartirilmaydi: yuz shakli, ko‘z dizayni, mo‘yna naqshi, nisbatlar, ryukzak, ranglar.

> Foydalanuvchining birinchi referens rasmi hali berilmagan. Berilganda `characters/reference/pandi_main.png` ga qo‘yib, `pandi.json → reference_images` ga yozing (AI rasm/video adapterlari uni referens sifatida oladi).

## Hikoya formulasi (har epizodda)
| Vaqt | Bosqich | Maqsad |
|---|---|---|
| 0–5 s | HOOK | kutilmagan / kulgili / sirli narsa |
| 5–15 s | SARGUZASHT | yangi joy, qahramon yoki muammo |
| 15–35 s | KASHFIYOT | 2 ta aniq fakt, suhbat va harakat orqali |
| 35–48 s | KULGILI/HAYAJONLI LAHZA | hazil, kutilmagan hodisa, sinov |
| 48–60 s | YAKUN | mini-hikoya yechimi + keyingi sarguzasht |
| oxirida | SAVOL | mavzuga oid qisqa savol |

## Har epizod o‘rgatadi
2 ta fakt · 1 ta yangi madaniy/geografik tushuncha · 1 ta ijobiy qiymat (mehribonlik, qiziquvchanlik, jasorat, do‘stlik).

## Faktlar qoidasi
Faktlar `episodes/epNN.json → education.facts` da, **manba URL va tekshirilgan sana** bilan. Manbasiz fakt `verified:false` bo‘lib qoladi va `qc` buni FAIL qiladi. To‘qima (sehrli xarita, gapiruvchi tulki) `education.fiction` da alohida ajratiladi. Fakt tarixiy bo‘lsa — kamida 2 ishonchli manba.

## Doimiy yordamchilar
- **Tulki (Renard)** — to‘q sariq tulki bolasi, ko‘k sharf, ovozi: Dilzoda. `characters/fox.json`.
- Har epizodda **yangi** yordamchi qahramon (roadmap): `series/roadmap.json`.

## Ovoz
Pandi = Pnky (`bbhGidhi3NEVUcUNtVpE`), Tulki = Dilzoda (`dQR1p9Ft6NUixxE7xn1l`); ElevenLabs `eleven_v4` hissiyot teglari bilan. Musiqa — sarguzasht ruhidagi, ovozdan ≥10 dB past. SFX/musiqa: `pipeline/synth.py`.

## Sifat nazorati
`node pipeline/cli.mjs qc epNN` — avtomatik tekshiruvlar va qo‘lda ko‘riladigan bandlar (MANUAL) ro‘yxati. MANUAL bandlar avtomatik «o‘tdi» deb hisoblanmaydi.
