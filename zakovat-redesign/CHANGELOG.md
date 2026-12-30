## v114 — Yangi bosh sahifa: videoli fan kartalari

- Reelmark uslubi: 3D yoy bo'ylab aylanadigan, qo'l bilan suriladigan kartalar, har fanda haqiqiy qisqa video. Hozircha tasviriy videolar
  (Pexels litsenziyasi); `core/static/core/reels/` ga markaz videosi qo'yilsa (matematika.mp4), namuna o'rnini egallaydi va ovozi bilan ochiladi.
- Fanlar, dars vaqti va narxlar bitta ro'yxatda; Telegram xabarlari, savollar, ariza oynasi. Orol sahnasi olib tashlandi.

## v113 — Bulutlar ustidagi markaz (fotorealistik, jonli sahna)

- Bosh sahifa «Solar Fog» va «Moss Island» uslublarida: bulutlar ustidagi orol va o'quv binosi. Bulutlar suriladi, orol ustidan soya o'tadi,
  barglar tebranadi, tunda derazalar yonadi. «Tong / Tun»: orol tuman ichiga cho'kib almashadi. Skrollda kamera binoga yaqinlashadi.
- three.js olib tashlandi: sahna o'z WebGL shaderlarimizda (`core/static/core/orol/`), jami ~0,7 MB. WebGL bo'lmasa tayyor rasm ko'rinadi.

## v112 — Uchar oroldagi o'quv markaz (yangi 3D sayt)

- Bosh sahifa butunlay yangi: osmondagi orol va ustida Zakovat binosi. Skrollda tom ochiladi, kamera har fan xonasiga kiradi
  (doska, ustoz, o'quvchilar, fan buyumi; narx va dars vaqti bazadan), oxirida Telegram xabarlari chiqadigan 3D telefon.
- «Tong / Tun» tugmasi: tuman ko'tarilib, osmon va yorug'lik almashadi; boshlang'ich holat tashrif vaqtiga qarab.
- Ranglar: osmon, to'q ko'k, marjon va krem. Yangi sarlavha shrifti (Bricolage Grotesque, OFL) o'z serverimizda.

## v111 — 3D bosh sahifa

- Bosh sahifa haqiqiy 3D sahna bilan (three.js 0.170, o'z serverimizdan): logotip va ochiq kitob, fanlar halqasi (tanlangan fan oldinga chiqadi,
  narx va dars vaqti bazadan), Telegram xabarlari chiqadigan 3D telefon. Model fayllari yo'q, hammasi `core/static/core/site3d/` da kodda quriladi.
- 3D ishlamaydigan qurilmada tayyor rasm ko'rinadi; «harakatni kamaytirish» sozlamasi hisobga olinadi. Ariza va «Kirish» o'zgarmadi.

## v110.1 — Parolni botning o'zida almashtirish

- «🔑 Parolni almashtirish» (bot menyusi, «Sozlamalar / Yordam» yoki `/parol`): yangi parol ikki marta yoziladi, bot solishtiradi,
  saqlaydi va parol yozilgan xabarlarni o'chiradi. Saytdagi parol sahifasi olib tashlandi.

## v110 — Ilova uslubidagi bosh sahifa

- Ixcham hero (bepul sinov darsi, qo'ng'iroq, bazadan olinadigan raqamlar), yopishqoq tablar (Kurslar, Ota-onaga, Natija, Savollar),
  Bento kurs kartalari, pastdan chiqadigan ariza oynasi (`core/static/core/site.js`), ixcham footer.

## v109.6 — Parolni bot orqali tiklash

- Xodim botga `/parol` yozadi (yoki «🔑 Parolni tiklash» tugmasi), 10 daqiqalik bir martalik havolada yangi parol qo'yadi.

## v109.5 — Sayt va panel tuzatishlari

- Ortiqcha «→» belgilari olib tashlandi (saytda va paneldagi ikki joyda).
- Saytda dars vaqtlari kunlar bo'yicha tartiblab ko'rsatiladi (yozilishdagi farqlar bir xillashtiriladi, baza o'zgarmaydi).
- Narx qatori sinmaydi; fan kartasidagi «Yozilish» fanni formada oldindan tanlaydi.

## v109.4 — Bosh sahifa HEAD so'roviga ham javob beradi

## v109.3 — Aloqa ma'lumotlari

- Saytda telefon, Telegram va Instagram (`.env` dagi `SITE_*` bilan o'zgartirish mumkin).

## v109.1 — Tanishtiruv sahifasining yangi dizayni

- Fan kartalarida faol guruhlarning dars vaqtlari, savol-javob bo'limi, xodimlar uchun alohida kirish bloki va yuqorida ko'zga tashlanadigan «Kirish» tugmasi.
- Yashil-oltin bosh qism, yopishqoq menyu, fan ikonkalari, ota-onalar uchun afzalliklar, yozilish bosqichlari, telefonda pastki tugma.

## v109 — Tanishtiruv sahifasi

- `/` endi ochiq sahifa: logotip, faol guruhi bor fanlar va oylik narxlar (CRM bazasidan), manzil va xarita, «Kursga yozilish» formasi,
  «Kirish» tugmasi. Tizimga kirgan xodim `/` ochsa, avvalgidek panelga o'tadi.
- Ariza «Lidlar»ga «Saytdan ariza» manbasi bilan tushadi (migratsiya 0046). Himoya: CSRF, yashirin bot maydoni, IP bo'yicha
  10 daqiqada 5 ta, bir kunlik takror tekshiruvi.
- Aloqa ma'lumotlari `.env` da: `SITE_PHONE`, `SITE_TELEGRAM`, `SITE_INSTAGRAM` (bo'sh bo'lsa ko'rinmaydi).

## v108.1 — O'rnatish skriptlari tuzatishi

- `ops/staging_check.sh`: vaqtinchalik fayllar `/tmp/work` da (v107 dan beri konteyner root emas, `/work` yaratib bo'lmas edi).
- `ops/deploy.sh`: Telegram ogohlantirishi sozlanmagan bo'lsa ham muvaffaqiyatli deploy xato kodi bilan tugamaydi.

## v108 — Eskiz SMS navbati va Payme/Click webhook'lari

- SMS: Eskiz tokeni endi Django keshida (gunicorn worker'lar uchun umumiy, 12 soat; 401 kelsa yangilanib qayta uriniladi).
  SMS request ichida yuborilmaydi: `SmsLog` ga PENDING bo'lib tushadi, bot jarayoni `sms.deliver_queue()` bilan yuboradi
  (SENT / qayta urinish 1-5-15-60 daqiqa / 5 urinishdan keyin FAILED). Dublikatdan himoya (`recently_sms`) navbatdagilarni ham hisobga oladi.
  Sozlamalar bo'sh bo'lsa hech narsa o'zgarmaydi (jimgina o'tadi).
- Payme Merchant API (`POST /pay/payme/`, JSON-RPC): CheckPerform / Create / Perform / Cancel / CheckTransaction / GetStatement.
  Basic auth `Paycom:<PAYME_SECRET_KEY>` (`hmac.compare_digest`); kalit bo'sh bo'lsa 404. Hisob: `account.enrollment_id`
  (faol yozilish), summa tiyinda, kamida 1000 so'm. 12 soatdan eski tranzaksiya bajarilmaydi.
- Click (`POST /pay/click/`): Prepare (action=0) va Complete (action=1), MD5 imzo `hmac.compare_digest` bilan; kalit bo'sh bo'lsa 404.
  `error < 0` bo'lsa to'lov yaratilmaydi, tranzaksiya bekor qilinadi.
- Ikkalasi `OnlineTransaction` (migratsiya 0045) orqali idempotent: bir tranzaksiyaga bitta `Payment` (usul: Click/Payme o'tkazma,
  `recorded_by` bo'sh, izohda tranzaksiya raqami), amal `AuditLog` ga yoziladi. Perform'dan keyin bekor qilinsa to'lov o'chirilmaydi,
  `Payment.cancel` bilan bekor deb belgilanadi. Kalitlar hech qachon logga yozilmaydi.

## v107 — Xavfsizlik, «sof foyda» mantig'i, interfeys tuzatishlari

- Xavfsizlik: Docker konteyner root emas, `app` foydalanuvchisi ostida ishlaydi; `icon()` sinf nomini HTML-escape qiladi; moliya xodimi
  endi Django admin (`is_staff`) huquqini olmaydi (faqat admin/rahbar). Migratsiya 0044 mavjud moliya xodimlaridan `is_staff` ni olib tashlaydi
  (ma'lumot o'chmaydi; superuser tegilmaydi). Moliya xodimi paneldan (`/dashboard/`) odatdagidek ishlayveradi.
- Bosh sahifa: «Sof foyda (kassa)» faqat to'langan chiqimlarni ayiradi; «Kutilayotgan oylik» (hali to'lanmagan ustoz oyliklari) va
  «Taxminiy sof foyda» alohida ko'rsatiladi. To'langan oylik (`SalaryPayout`) va qo'lda «O'qituvchilar oyligi» chiqimi ikki marta
  sanalmaydi (`core.salary.pending`). KPI kartalar yonma-yon; «Yuborilmagan xabarlar» banneri endi ro'yxatga olib boradi
  (`/dashboard/xabarlar/`: kimga yetmagani, «Qayta yuborish»).
- Interfeys: to'lov tablari mobilda bir qatorda (`+ To'lov` sinmaydi); o'quvchilar filtrida qisqa yozuvlar («Fan: hammasi»); «Jadval» menyusi
  alohida ikonka; dars jadvalida xona belgisi va o'quvchisiz guruh ajratilishi; ustoz oyligi qoidasi «Tahrirlash» orqasida (tasodifiy bosish yo'q).

## v106 — To'liq to'langan oyga ikkinchi to'lov himoyasi

- Bir o'quvchiga bir oy uchun xato bilan ikkinchi to'lov yozilib ketmasin: tanlangan oy shu guruh uchun allaqachon to'liq
  to'langan bo'lsa, forma guruh ostida darhol sariq ogohlantirish ko'rsatadi, saqlashda esa «Saqlashdan oldin tekshiring» oynasi
  chiqadi («Baribir saqlash» faqat xodim ongli ravishda tasdiqlasa — avans/ortiqcha to'lov kerak bo'lsa). Qisman to'langan oyning
  qolgan qismini kiritish ogohlantirishsiz ishlaydi.

## v105 — To'lov sanasi, oy yopilish muddati, analitika izchilligi

- To'lov formasida «To'lov sanasi» (standart — bugun; kelajakka yo'q, 90 kundan oldin emas). O'tgan kunlar pulini bugun kiritsangiz,
  o'sha sanani tanlaysiz va u bugungi kassaga qo'shilmaydi (avval hammasi kiritilgan kunga yozilardi, kassa nazorati shuning uchun
  haddan tashqari katta chiqardi). Tizimga kiritilgan vaqt alohida saqlanadi (`entered_at`, migratsiya 0043). Yopilgan kassa kuniga
  faqat administrator sana qo'ya oladi. Admin to'lovni tahrirlashda sanani ham tuzata oladi (tarixda qoladi).
- Kassa nazorati: «Qaysi oy uchun to'langan» taqsimoti, «bugun kiritilgan, lekin boshqa kunlarga tegishli» bloki, «Keyin kiritilgan»
  belgisi; takroriy to'lovni aniqlash kiritilgan vaqt bo'yicha.
- Oy yopilish muddati (`MONTH_CLOSE_DAY`, standart 10): keyingi oyning shu kunigacha o'tgan oy «ish oyi». Hisobot, To'lov holati,
  Analitika kartalari va to'lov formasi shu oyni standart ochadi (masalan, 5 yanvarda — dekabr). Hisobotda oy holati
  («ochiq, 10.01 gacha», «muddat o'tgan», «yopilgan») va administrator uchun «Oyni yopish» tugmasi (narxlar muzlatiladi).
- Analitika: oy chegarasidagi to'lovlar mahalliy sana bo'yicha guruhlanadi; kartalar sarlavhadagi oyni ko'rsatadi; boshqa guruhga
  ko'chirilgan o'quvchi «ketdi» yoki «yangi» hisoblanmaydi.

## v104 — To'lov nazorati: kassa, takror/ortiqcha tekshiruvi, kunni yopish

- To'lov qabul qilishda ikki himoya: (1) shu yozilishga shu summa 10 daqiqa ichida kiritilgan bo'lsa; (2) summa kutilayotgan
  to'lov va bir oylik narxdan ko'p bo'lsa — saqlashdan oldin ogohlantirish chiqadi, xodim «Baribir saqlash» yoki «Bekor qilish»ni tanlaydi
  (kiritilgan ma'lumot yo'qolmaydi).
- Yangi «Kassa» bo'limi (To'lovlar → Kassa): kun bo'yicha jami, usullar, xodimlar bo'yicha qabul qilingan pul, bekor qilingan to'lovlar;
  shubhali to'lovlar sariq belgilanadi (takroriy summa, katta summa, oy ko'rsatilmagan, eski oy, g'alati vaqt, tahrirlangan).
- Kunni yopish: tizim bo'yicha kutilgan naqd pul bilan sanalgan naqd solishtiriladi; farq bo'lsa sababi majburiy; kun bir marta
  yopiladi. Yopilgandan keyin to'lov bekor qilinsa yoki tahrirlansa — kassa sahifasida «yopilgandan keyin o'zgargan» ogohlantirishi.
  Yopilmagan kunlar eslatib turiladi. Migratsiya 0042 (yangi jadval).

## v103 — Hisobot tuzatildi (aralash hisob ajratildi)

- Hisobotda uch xil hisob aralashib ketgan edi: «Kutilgan» oy bo'yicha, «Tushgan» to'lov kiritilgan sana bo'yicha (boshqa oy uchun
  kiritilgan pul ham shu yerga tushardi), «Qarz» esa barcha oylar bo'yicha bugungi jami. Shuning uchun masalan noyabr pullari
  dekabrda kiritilsa, noyabr hisobotida ko'rinmasdi va yig'ilish foizi noto'g'ri chiqardi.
- Endi uch alohida blok: (1) «<Oy> hisobi»: hisoblangan, shu oy uchun to'langan (qachon kiritilganidan qat'i nazar), qoldi, yig'ilish %;
  tuzatish/qog'ozda yopilgan summa alohida ko'rsatiladi; (2) «Kassa»: shu oyda qabul qilingan pul, shundan shu oy uchun va boshqa
  oylar uchun; usul bo'yicha; (3) «Bugungi holat»: barcha oylar bo'yicha kutilayotgan to'lov (tanlangan oyga bog'liq emas).
- Fan va guruh kartochkalari bir xil oy hisobidan: Qoldi = Hisoblangan − To'langan (avval fan kartasida boshqa hisob edi).
- Shu oyda hisobi yo'q fanlar ro'yxatni to'ldirmaydi. Analitika va bosh sahifada «qarz» so'zi yumshatildi.

## v102 — Guruhga qo'shish va chiqarishni soddalashtirish, o'quvchilar harakati

- Guruhga qo'shish: qidiruv (ism, familiya, telefon, ota-ona raqami) → topilgan o'quvchi yonidagi «+ Qo'shish» (bitta bosish).
  Sana odatda bugun; boshqa guruhlarga ham qo'shish va yangi o'quvchi anketasi ixtiyoriy bloklarda yopiq turadi.
  Topilmasa — «yangi o'quvchi sifatida qo'shish» yozilgan matnni anketaga o'zi qo'yadi. Avval shu guruhda bo'lganlar belgilanadi,
  arxivdagilar «avval arxivdan qaytaring» deydi. Tuzatildi: yopiq anketa maydonlari «Qo'shish» tugmasini bloklardi; tanlangan sana
  o'rniga anketadagi sana ishlatilardi; narxsiz guruhga qo'shishda sahifa xato berardi.
- Guruhdan chiqarish endi sabab bilan (narx, vaqt mos kelmadi, boshqa markaz, ko'chib ketdi, kursni tugatdi, …) — migratsiya 0041.
- Boshqa guruhga ko'chirish: bitta amalda (eskisidan chiqaradi, yangisiga yozadi; dars vaqti to'qnashuvi tekshiriladi,
  xato bo'lsa hech narsa o'zgarmaydi). O'quvchi sahifasida ham, guruh sahifasida ham.
- «O'quvchilar harakati» hisoboti (Boshqa → O'quvchilar harakati): oy boshida nechta, kim qo'shildi, kim ketdi va nima uchun,
  saqlab qolish foizi; guruh almashtirganlar «ketgan» hisoblanmaydi.
- Guruh sahifasidagi amallar menyusi telefonda pastki panel ustida to'liq ochiladi.

## v101 — Qidiruv va dizayn tuzatishlari

- Qidiruv: ism yoki familiyaning istalgan qismi, tartib farqi, apostrof turlari (o'/oʻ/o‘), kirill, imlo farqi (Muhammad/Muxammad);
  telefon har qanday yozuvda (901234567, 90 123 45 67, +998 90 123-45-67, 0901234567) va ota-ona raqami bo'yicha ham.
  So'z boshidan mos kelganlar oldinda chiqadi. Qisqa so'rovlar («ya», «zzz») hammaga mos kelib qolmaydi.
- «O'quvchilar» va «To'lov holati» sahifalaridagi tezkor qidiruv serverdagi qoida bilan bir xil (zk-search.js, avtomatik taqqoslanadi).
  O'quvchilar sahifasida fan/guruh filtri bosilganda qidiruv matni yo'qolmaydi.
- Guruh sahifasi: o'quvchi ismi qisqarib ketmaydi (belgi ismning tagida), amallar tugmasi kattalashtirildi.
- Tahlil/jadvallar telefonda kesilib qolmaydi (gorizontal aylantiriladi); tahlildagi sana maydonlari sig'adi.
- Kvitansiya, tahrirlash, bekor, «ochish»/«tahrir» havolalari bosishga qulay o'lchamda; nom berilmagan maydonlarga yorliq qo'shildi.
- CSS qayta yig'ildi (`ops/build_css.sh`): to'lov tablari uchun yetishmagan sinflar qo'shildi.

## v100 — Promo-kodlar, yumshoq to'lov matnlari

- Promo-kod / «do'stini olib kel» chegirmasi: admin panelda «Promo-kodlar» (kod, summa yoki foiz, necha oyga, limit, muddat).
  To'lov qabul qilishda admin guruh ostidagi «Promo-kod» maydoniga kodni yozadi: tekshiriladi, summa avtomatik kamayadi,
  chegirma va to'lov bitta tranzaksiyada yoziladi; bir kod bir yozilishga ikki marta qo'llanmaydi. Migratsiya 0040 (yangi jadvallar).
- «Qarz» o'rniga «Kutilayotgan to'lov / Kutilmoqda»: to'lov formasi, holat sahifasi, kvitansiya, o'quvchi profili, guruh sahifasi,
  ota-ona/o'quvchi kabineti, bot, eslatma va SMS matnlari. Rahbar hisobotlari va qarzdorlar ro'yxati o'zgarmadi.

## v99 — Qog'ozda yopilgan oyni tizimda yopish

- `manage.py close_paper_month --month 2026-11` — reja (bazaga yozmaydi); `--user <admin> --apply` — shu oy qarzlarini «Tuzatish» bilan
  nolga tushiradi. Kassaga soxta to'lov yozilmaydi, qisman to'lagan o'quvchining faqat qolgan qismi yopiladi, takroriy ishga
  tushirish xavfsiz, hammasi Amallar jurnalida. Migratsiya yo'q.

## v98 — Kvitansiya, dars jadvali to'qnashuvi, Payme/Click havolalari

- Kvitansiya: to'lov saqlangach kvitansiya sahifasi ochiladi (chop etishga qulay, bir nechta guruh bir varaqda). Telegramga
  yuborish tugmasi (ota-ona yoki o'quvchiga). Bekor qilingan to'lov «BEKOR QILINGAN» tamg'asi bilan. «So'nggi to'lovlar» va
  o'quvchi profilidagi to'lovlarda «Kvitansiya» havolasi.
- Dars jadvali: guruhga «Xona» va «Dars davomiyligi» qo'shildi (migratsiya 0039). Guruh qo'shish/tahrirlashda ustoz yoki xona
  shu vaqtda boshqa guruhga band bo'lsa xato ko'rsatiladi. Jadval sahifasida dars tugash vaqti va xona ko'rinadi.
- Payme/Click: ota-ona va o'quvchi botda «💳 To'lov qilish» tugmasini bosib, qarz (yoki oylik narx) summasi bilan to'lov
  sahifasiga havola oladi. Qarzdorlik eslatmasiga ham Payme/Click tugmalari qo'shiladi. `.env`: `PAYME_MERCHANT_ID`,
  `CLICK_SERVICE_ID`, `CLICK_MERCHANT_ID` (hech biri bo'lmasa tugmalar chiqmaydi). Tushgan to'lovni xodim qayd etadi.

## v98 (moliya) — Moliyani soddalashtirish: to'lovlar bo'limi, to'lovda chegirma, qidiruv

- Pastki menyudagi «To'lovlar» endi to'g'ridan-to'g'ri to'lov qabul qilish sahifasini ochadi. Moliya bo'limlari orasida
  bitta o'tkazgich: «+ To'lov / Holat / Chiqimlar». «Boshqa» menyusida takrorlangan To'lov holati, To'lovlar va Chiqimlar
  havolalari olib tashlandi.
- To'lov qabul qilishda chegirma: har bir tanlangan guruh uchun «+ Chegirma berish» (so'm yoki %, 1/3/6/12 oy yoki muddatsiz).
  To'lov summasi chegirmaga qarab avtomatik kamayadi. Chegirma va to'lov bitta tranzaksiyada (xato bo'lsa ikkalasi ham
  saqlanmaydi). Chegirmani faqat admin beradi.
- Qidiruv: arxivdagi o'quvchi ham topiladi («Arxivda» belgisi bilan), natijalar 8 tadan 15 tagacha. Guruhi va qarzi yo'q
  o'quvchi uchun «Guruhga qo'shish» havolasi chiqadi. Hisobi shu oyda yo'q o'quvchini topish uchun holat sahifasidan
  to'lov qidiruviga havola.
- «Fanlar» sahifasida ochiladigan ro'yxat (chevron belgisi) olib tashlandi: guruhlar doim ko'rinadi.
- To'lov formasida «Qaysi oy uchun» va «To'lov usuli» maydonlarining yorliqlari aralashib ketgani tuzatildi.
- Telefonda Django admin sarlavhasi va ro'yxatlari ekranga sig'adi.
- Chiqim o'chirilganda Amallar jurnaliga yoziladi (migratsiya 0038).

## v79 — Panel dizayni, talaba portali, ustoz paneli, barqarorlik (v78 ustiga)

### Dizayn
- Panel logodagi yashil rangda (#166534), logo qo'yildi. Tailwind CDN va Google Fonts olib tashlandi: CSS o'zimizda
  (`core/static/core/tw.css`, 72 KB). Shablon/klass o'zgarsa: `bash ops/build_css.sh` (dasturchi kompyuterida), natija git'ga.
- Xabarlar turiga qarab rang (xato endi yashil emas); kontrast (kichik/xira matn), fokus halqasi, `prefers-reduced-motion`.
- Pastki menyuda «O'quvchilar», takror ikonkalar bartaraf. Paneldan chiqish tugmasi (yon menyu va Profil).

### Talaba / ota-ona portali
- Oylar bo'yicha holat (to'langan / qarz / kutilmoqda), chegirma va qisman oy izohi, to'lov qaysi oyga tegishli.
- Barcha guruh jadvallari; bir nechta farzandli ota-ona uchun tanlagich; «Yangilash» tugmasi; sana dd.mm.yyyy.

### Ustoz paneli
- Ustoz bosh sahifasi: «Bugungi darslarim», «Davomati qoldirilgan darslar» (14 kun).
- Davomat so'rovi: yuborilgan davomatni tuzatish yoki qoldirilgan darsni kiritish. Admin/moliya bosh sahifada ko'radi,
  «Bajarildi / Rad etish»; ustoz va xodimlarga bildirishnoma. Davomat avtomatik o'zgarmaydi (xodim qo'lda kiritadi).

### Xavfsizlik va barqarorlik
- Telegram xabarlari navbati (OutboxMessage): davomat saqlash Telegram'ni kutmaydi; bot jarayoni har 5 soniyada yuboradi,
  xato bo'lsa 1/5/15/60/180 daqiqada qayta uriniladi, keyin «yuborilmadi» (bosh sahifada ogohlantirish).
- Bot kirish havolasi BIR MARTALIK (PanelLoginUse). Eski ko'rinishdagi havolalar rad etiladi.
- Xodimlar uchun kirish sahifasi `/kirish/` (ustoz oldin faqat bot havolasi orqali kira olardi). Kirish tezligi cheklangan, jurnalga yoziladi.
- Fayl keshi (bir nechta worker uchun umumiy), gunicorn 2 worker × 4 thread (`GUNICORN_WORKERS`, `GUNICORN_THREADS`), `LOGGING`.

### Baza
- 0031 (AttendanceRequest), 0032 (OutboxMessage, PanelLoginUse): faqat yangi jadvallar, orqaga qaytariladi. Mavjud ma'lumotga tegilmaydi.

## v78 — Moliya: muddatsiz oylik obuna, narx tarixi, chegirma, tuzatish, dars ko'chirish

### Hisob qoidalari (yagona dvigatel: core/billing)
- Oylik obuna, muddatsiz: kurs davomiyligi hisobni to'xtatmaydi. Chiqish / arxiv / «Tugatgan» oyi to'liq, keyingisi yo'q.
- Birinchi oy — qolgan rejalashtirilgan darslar bo'yicha (oyning oxirgi darsidan keyin qo'shilsa — 0). Davomat summani kamaytirmaydi.
- Yangi qoidalar `BILLING_V2_FROM` oyidan; undan oldingi ochiq oylar eski qoida bilan (summa v77.1 bilan bir xil).
- Yaxlitlash: butun so'm, 0,5 yuqoriga. Chegirma: avval foiz, keyin summa (birinchi oyda proporsional), 0 dan pastga tushmaydi.
- To'lov: oy ko'rsatilgan bo'lsa — o'sha oyga, aks holda eng eski qarzdan; hisob oynasidan tashqaridagi oy uchun — ortiqcha to'lov.
- `BILLING_ENGINE=v1` — kod qaytarilmasdan v77.1 hisobiga qaytish.

### Tarix (faqat qo'shiladi)
- Narx tarixi (EnrollmentPrice): guruh narxi o'zgarsa, mavjud o'quvchilar narxi o'zgarmaydi. O'zgartirish — faqat admin, joriy/keyingi oydan, sabab bilan.
- Chegirma (EnrollmentDiscount): summa yoki foiz, har oy yoki bir oy, muddat, to'xtatish — faqat admin.
- Moliyaviy tuzatish (FinancialAdjustment): o'tgan/joriy oy uchun alohida qator. O'tgan oy narxi/chegirmasi tahrirlanmaydi.
- Yopilgan oy (MonthlyCharge): `manage.py close_months` — summa muzlatiladi. Qayta qo'shilishda eski davr avtomatik yopiladi.
- Yozilish: hisob boshlanish sanasi (import — 1-kun, panel/admin/bot — bugun, ro'yxatdan o'tish — tasdiqlangan kun),
  platformaga kiritilgan vaqt (eski yozuvlarda «Noma'lum») va kanal.

### Darslar
- Darsni bekor qilish faqat boshqa kunga ko'chirish bilan (davomat sahifasi). Dars o'chirilmaydi, ko'chirilgan dars asl darsga
  va oyiga bog'lanadi, to'lov o'zgarmaydi. Bekor qilingan kunda davomat yopiq (veb va bot), ko'chirilgan kunda ochiq.
- Narxi yo'q yoki jadvali o'qilmaydigan guruhga o'quvchi qo'shilmaydi; guruh formasi o'qilmaydigan jadvalni qabul qilmaydi.

### Tuzatilgan muammolar
- Guruhdan chiqqan / tugatgan o'quvchining qarzi qarzdorlar, bosh sahifa va hisobotdan tushib qolardi.
- Chiqqan o'quvchining qolgan qarziga to'lov qabul qilinmasdi.
- Kabinetda «Oylik narx» o'rniga jami summa ko'rinardi; ortiqcha to'lov noto'g'ri hisoblanardi.
- `merge_students` yangi moliya yozuvlarini hisobga oladi.
- Ikki menyuda bir xil `aria-label` (ekran o'quvchilar uchun).
- Ishlash tezligi (300 o'quvchi): bosh sahifa 1028 → 33 so'rov, o'quvchilar 4354 → 85, hisobot 2608 → 16,
  admin qarzdorlar filtri 1,0 s → 0,19 s.

### Buyruqlar
- `close_months --previous|--until YYYY-MM [--apply]`, `convert_legacy_discounts [--apply --ids ...]` (standart — faqat reja),
  `debt_snapshot --overpayments | --duration-exceeded`.
- `ops/staging_check.sh` — alohida papkadan (`/root/zakovat-staging`), alohida image tegi bilan; production papkasida ishlamaydi.

### Migratsiyalar
- 0028: `joined_at` → `billing_start_date` faqat kodda (bazadagi ustun o'zgarmaydi — v77.1 kodi shu bazada ishlaydi).
- 0029: yangi ustunlar (bo'sh yoki standart qiymatli) va jadvallar. 0030: narx tarixi — o'sha kungi guruh narxi.
- Hammasi qaytariladi (`migrate core 0027`); production nusxasida sinaldi: qarz va to'lovlar o'zgarmadi.

## v77.1 — Shoshilinch tuzatish: ma'lumotni himoyalash va nazorat qilinadigan deploy

### A. O'chirish o'rniga «bekor qilish»
- Guruh sahifasidagi «Xato qo'shilgan — o'chirish» olib tashlandi: u test natijalarini ham o'chirardi (TestResult CASCADE).
- O'rniga «Xato qo'shilgan — bekor qilish»: sabab majburiy, kim va qachon yoziladi, AuditLog'ga tushadi.
  Davomat va test natijalari bazada qoladi; yozilish ro'yxat, qarz va hisobotlardan chiqadi.
- Bekor qilinmagan to'lovi bor yozilishni bekor qilib bo'lmaydi.
- Bekor qilingan o'quvchini qayta qo'shish mumkin: yozilish qayta ochiladi (dublikat yo'q).
- Admin panelda o'quvchi, fan, guruh, yozilish, dars, davomat va testni o'chirish yopildi (hatto rahbar uchun ham);
  o'rniga arxivlash / bekor qilish / nofaol qilish.

### B. Arxiv va chiqish
- Qaror (24.11.2026): chiqish yoki arxiv oyi TO'LIQ hisoblanadi, undan keyingi oylar hisoblanmaydi.
  Yarim oy (kunlar bo'yicha) faqat qo'shilgan oyga qo'llanadi.
- Migratsiya 0027: v77 dan oldin arxivlangan yozilishlarga left_at = arxivlangan sana. Faqat
  status=left, left_by_archive=True, left_at bo'sh qatorlar. Hech narsa o'chirilmaydi. Qaytarish — no-op.
- `manage.py report_left_without_date` — sanasi noma'lum qo'lda «chiqib ketgan»larni ko'rsatadi (taxmin qilinmaydi).

### C. Bot davomati
- `set_attendance`: yozilish shu dars guruhiga tegishli va faol bo'lmasa — hech narsa yozilmaydi, xabar ketmaydi.

### D. Migratsiya va deploy
- Server ishga tushishda migratsiya AVTOMATIK BAJARILMAYDI: `migrate --check` — bajarilmagan migratsiya bo'lsa
  web va bot ishga tushmaydi (ma'lumot buzilmaydi).
- `ops/deploy.sh`: backup -> eski image teglari (qaytarish uchun) -> build -> migratsiya rejasi -> TASDIQ -> migrate -> tekshiruv.
- `ops/staging_check.sh`: production nusxasida migratsiya + qarzlar surati (oldin/keyin) solishtiruvi. Production'ga tegmaydi.
- `manage.py debt_snapshot` — qarzlar CSV surati va solishtiruvi (faqat o'qiydi).
- `ops/backup/`: kunlik shifrlangan backup (restic + Backblaze B2), oylik restore test, Telegram ogohlantirish.

### Migratsiyalar
- 0026: Enrollment ga cancelled_at, cancelled_by, cancel_reason (bo'sh), status va AuditLog ro'yxatiga yangi qiymat. Mavjud qatorlar o'zgarmaydi.
- 0027: faqat yuqoridagi left_at to'ldirish.

### Testlar
- `core/test_v771.py` (yangi), `core/test_debt_snapshot.py` (yangi); `test_v77` dagi o'chirish va chiqish oyi testlari yangi qoidaga moslandi;
  `test_admin_role_access.test_boss_keeps_delete` yangi siyosatga moslandi (rahbar ham o'chira olmaydi).
- To'liq to'plam: 348 ta, 16 tasi yiqiladi — barchasi v76.1/v77 dan qolgan (yangi yiqilish yo'q), SQLite va PostgreSQL 16 da bir xil.

## v77 — Guruh yozilishi: bir fan ikki guruh, chiqarish, yarim oy

### Bir fan — ikki guruh
- Bir o'quvchi bir fanning ikki guruhiga yozilishi mumkin. Yagona cheklov: dars vaqti to'qnashmasligi kerak.
- Qamrov: yangi anketa, mavjud o'quvchini qo'shish, ro'yxatdan o'tish tasdiqlash, CSV import, bot, fan qo'shish.

### Guruhdan chiqarish va xato qo'shilganini o'chirish
- Guruh sahifasida har bir o'quvchi uchun «⋯» menyusi: **Chiqarish** (chiqish sanasi bilan) va **Xato qo'shilgan — o'chirish**.
- «Chiqarish» yozilishni o'chirmaydi: to'lovlar va davomat tarixi saqlanadi, chiqqan oygacha bo'lgan qarz hisobda qoladi.
- «O'chirish» faqat yozilishda to'lov ham, davomat ham bo'lmasa ishlaydi.
- Chiqarilgan o'quvchini qayta qo'shish mumkin: yozilish qayta faollashadi (dublikat yaratilmaydi).

### Yarim oy hisobi (proporsional)
- Yozilish sanasi (`joined_at`) endi kiritiladi: guruh qo'shish sahifasida «Qo'shilgan sana», admin formasida ham.
- Birinchi oy: qo'shilgan kundan oy oxirigacha bo'lgan kunlar bo'yicha hisoblanadi (masalan, 15-noyabr: 300 000 × 16/30 = 160 000).
- Chiqish oyi ham shu tarzda hisoblanadi (10-noyabrgacha: 300 000 × 10/30 = 100 000), undan keyingi oylar yo'q.
- Sana kiritilmasa — oy boshidan, ya'ni to'liq oy (eski xatti-harakat saqlanadi).
- `Enrollment.amount_due` endi oylik jadval yig'indisi (ledger.charge_schedule) bo'yicha hisoblanadi.
- Ledger qatorida `partial` belgisi: yarim oy bo'lsa.

### Migratsiya 0025
- `joined_at`: auto_now_add o'rniga default (oy boshi). Mavjud yozilishlar oy boshiga keltiriladi (to'liq oy, qarzlar o'zgarmaydi).
- `left_at` (yangi, null). Arxivlash `left_at` ni yozadi, qaytarish uni tozalaydi.
- **Diqqat:** eski yozilishlar oy boshidan hisoblanadi. Oy o'rtasida kelgan haqiqiy o'quvchilar uchun admin panelda «Yozilishlar» bo'limidan «Qo'shilgan sana»ni to'g'rilang, shunda yarim oy qayta hisoblanadi.

### Testlar
- `core/test_v77.py`: proporsional hisob (to'liq oy, yarim oy, fevral, chiqish), chiqarish/o'chirish/qayta qo'shish, sana bilan qo'shish, vaqt to'qnashuvi, sahifa render.
- `test_v62`, `test_v45`, `test_v60`, `test_v61`, `test_forms`: «bir fan — bir guruh» kutilgan natijalari yangi qoidaga moslashtirildi.
- Eslatma: `test_v56` fixture guruh narxi bilan to'ldirildi.
- Ma'lum: 16 ta eski test hali yiqiladi (v76 da ham yiqilgan), keyingi bosqichda ko'rib chiqiladi.

## v76.1 — Enterprise Foundation: tuzatishlar

### 0024 migratsiya rollback xavfsizligi
- Eski `backwards()` default tashkilot/filialni o'chirardi va FK larni NULL qilardi — bu xavfli edi. Endi reverse **no-op**: hech qanday qator o'chirilmaydi va hech qanday FK o'zgarmaydi.
- Forward: default tashkilot/filial `get_or_create` bilan yaratiladi (takror emas). Faqat `organization IS NULL` qatorlar biriktiriladi; oldindan biriktirilgan tashkilotlar o'zgarmaydi.
- `Group.branch` endi faqat default tashkilotdagi guruhlarga default filial bilan biriktiriladi (boshqa tashkilot guruhiga begona filial qo'yilmaydi).
- Rollback tafsiloti: `migrate core 0022` tashkilot/filial jadvallarini va organization ustunlarini olib tashlaydi, lekin Student, Group, Payment va boshqa biznes ma'lumotlari saqlanadi.

### Payment cheklovi
- `payment_amount_positive` (amount > 0) DB darajasida tekshiriladi. Testlar: 0 summa, manfiy summa rad etiladi; musbat summa saqlanadi.

### Tashkilot mosligi (service/model qatlami)
- Yangi `core/tenancy.py`: `check_group_tenancy(group)`.
- Qoidalar: Group.organization va Group.course.organization bir xil (course tashkilotga ega bo'lsa); Group.branch.organization va Group.organization bir xil; filial bor bo'lsa tashkilot ham shart.
- `Group.save()` va `Group.clean()` shu tekshiruvni chaqiradi. Tashkilotsiz (legacy) guruhlar o'zgarishsiz ishlaydi.

### Testlar
- `core/test_v761.py`: migratsiya forward (begona tashkilot saqlanishi, idempotentlik), reverse (hech qanday qator o'chmasligi), Payment DB cheklovi, Group tashkilot mosligi.
- Eslatma: bu testlar bu muhitda ishga tushirilmagan. Serverda `manage.py test` natijasi bilan tasdiqlanadi.

## v76 — Enterprise Foundation, Bosqich 1

### Xavfsizlik
- `DJANGO_DEBUG` standart qiymati endi `0` (production). `DJANGO_SECRET_KEY` muhit o'zgaruvchisi bo'lmasa va DEBUG=0 bo'lsa, loyiha ishga tushmaydi (ImproperlyConfigured).
- Telegram replay himoyasi: bir initData faqat bir marta `/tg/auth/` orqali kira oladi (`TelegramAuthNonce`). Portal API'dagi tekshiruv o'zgarmadi.
- Kelajakdagi `auth_date` (5 daqiqadan ortiq) rad etiladi.
- Rate limiting (IP bo'yicha, cache asosida): `/tg/auth/` 120/daqiqa, `/tg/login/` 30/daqiqa, `/admin/login/` 30/daqiqa. Chegaradan oshsa HTTP 429.
- Payment summasi uchun DB cheklovi: `payment_amount_positive` (amount > 0). Migratsiya oldin nol/manfiy to'lovlar borligini tekshiradi.

### Multi-tenant asos
- Yangi modellar: `Organization` (tashkilot), `Branch` (filial; bir tashkilotda nomi takrorlanmaydi).
- Student, Course, Group, Expense, RegistrationRequest, DailyCode ga nullable `organization` FK. Group ga `branch` FK.
- Mavjud barcha ma'lumotlar default tashkilot "Zakovat markazi" (slug `zakovat`) va filial "Asosiy filial" ga bog'lanadi.

### Migratsiyalar
- `0023_enterprise_foundation_schema`: sxema o'zgarishi, ma'lumotlarga tegmaydi.
- `0024_default_organization_backfill`: mavjud qatorlarni default tashkilotga bog'laydi. Idempotent. Reverse — no-op (v76.1 da o'zgartirildi, pastga qarang).

### Hali qilinmagan (keyingi bosqichlar)
- Payment, Enrollment, Lesson, Attendance jadvallariga to'g'ridan-to'g'ri organization FK yo'q (ular Group orqali bog'langan). Bosqich 3.
- RBAC (Membership, rollar), tenant isolation query filtrlari, PostgreSQL RLS — keyingi bosqichlar.
- Plan/Subscription — bu bosqichda yo'q.

### Test
- `core/test_phase1.py`: Organization/Branch, Payment cheklovi, Telegram replay va auth_date, rate limit.
- Testlar ishga tushganda rate limit avtomatik o'chiriladi (`manage.py test` argumentida "test" bo'lsa).

## v75

### Qidiruv: ism yoki telefon
- O'quvchilar ro'yxati va admin qidiruvi endi telefon bo'yicha ham ishlaydi. Format farqi yo'q: `+`, bo'shliq, `-` e'tiborga olinmaydi, oxirgi raqamlar ham mos keladi (kamida 3 ta raqam).
- Qidiruv maydoni: «Tezkor qidiruv: ism yoki telefon...».

### O'quvchi va ota-ona kabineti: yangi dizayn
- Yorug' SaaS uslubi: fon #F8FAFC, oq kartochkalar, yumshoq soyalar, 14px burchaklar.
- Yuqorida 3 ta KPI kartochka: davomat foizi (progress-bar), qarzdorlik/to'lov holati, dars jadvali.
- Tablar: Guruhlar, Natija, Davomat, To'lov. Ma'lumot yo'q bo'lganda chiroyli bo'sh holat chiqadi.
- Telefon va planshetlarda moslashgan. API va ma'lumotlar o'zgarmadi.

## v74

### Dizayn: qolgan qora tugmalar brend rangiga o'tkazildi
- Asosiy tugmalar (Saqlash, Ko'rsatish, Yangi o'quvchi, Guruh qo'shish, Parolni yangilash, + O'quvchi) endi indigo (#4F46E5) rangida, yumshoq soya bilan.
- Backend o'zgarmadi.

## v73

### Dizayn (faqat frontend)
- Panel: desktop uchun yig'iladigan chap menyu (sidebar), mobil uchun pastki menyu saqlangan.
- Ranglar: fon #F8FAFC, asosiy rang indigo (#4F46E5), aksent zumrad. Kartochkalar 14px burchak, yumshoq soya.
- Bosh sahifa: yuqorida tushum/sof foyda bloki, 4 ta KPI kartochka (progress-bar bilan), oxirgi amallar va kurslar grid'da.
- Talaba kabineti: fon va asosiy rang yangilandi.
- Backend o'zgarmadi.

## v72

### Oila a'zolari uchun qoida
- Telefon ham, F.I.Sh. ham mos kelsa — mavjud profil.
- Faqat F.I.Sh. yagona mos kelsa — o'sha profil.
- Faqat telefon mos kelib, ism boshqa bo'lsa — yangi profil (oila a'zosi). Shu tufayli aka-uka va opa-singil alohida saqlanadi.
- Veb-forma, bot, tasdiqlash va Django admin ushbu qoidaga bo'ysunadi. Admin endi faqat F.I.Sh. takrorlanishini tekshiradi.

## v69

### Talaba yaratishning yagona yo'li
- Barcha joylar (veb-forma, guruh sahifasidagi «+ O'quvchi», CSV import, bot, Django admin) endi `students_service.get_or_attach_student` orqali ishlaydi: mavjud profil topilsa, yangisi ochilmaydi.
- Guruh sahifasidagi xato tuzatildi: mavjud profil endi qayta ishlatiladi.
- Telefon raqamlari `+998XXXXXXXXX` ko'rinishida saqlanadi. Mavjud raqamlar migratsiya 0022 bilan tuzatiladi.
- Django admin: bir xil telefon yoki F.I.Sh. bilan saqlashga yo'l qo'yilmaydi.

### merge_students
- Bir xil guruhdagi yozilishlar endi birlashadi: to'lovlar va davomat asosiy yozilishga ko'chadi.

## v68

### Dublikat o'quvchilarning oldi olindi
- Veb-panelda o'quvchi qo'shishda F.I.Sh. (bo'shliq va katta-kichik harf farqisiz) yoki telefon bo'yicha mavjud profil topilsa, yangi profil ochilmaydi: yozilishlar mavjud profilga qo'shiladi.
- Bir xil F.I.Sh. bilan bir nechta profil bo'lsa, yangi profil qo'shilmaydi va tizim birlashtirishni so'raydi.
- Bot orqali tasdiqlashda ham shu qoida: bir xil ismli bir nechta profil bo'lsa, tasdiqlash to'xtaydi.
- Talabalar ro'yxatida so'rov `distinct()` bilan himoyalangan.

## v67

### Dublikat profillar
- Ism bo'yicha yagona mos profil bo'lsa (va u Telegram'ga bog'lanmagan bo'lsa), bot va tasdiqlash shu profilga Telegram ID bog'laydi, yangi profil ochmaydi. Bir nechta bir xil ismli profil bo'lsa, avtomatik bog'lanmaydi.
- `merge_students` buyrug'i: ikki profilni birlashtiradi. Standart holatda faqat rejani ko'rsatadi, `--apply` bilan bajaradi. Bir xil guruhli yozilishlar bo'lsa yoki noma'lum bog'liq yozuvlar bo'lsa, to'xtaydi.

### Eslatmalar
- `send_lesson_reminders`: bugun dars bo'ladigan o'quvchilarga ertalabki eslatma (kuniga bir marta cron orqali).

## v66

### Dublikat profillar oldi olindi
- Telefon raqami bazada bor bo'lsa, bot ro'yxatdan o'tishda yangi profil ochilmaydi: mavjud profilga Telegram ID bog'lanadi va «/kabinet» xabari chiqadi.
- Admin tasdiqlaganda ham shu tekshiruv ishlaydi: mavjud profilga guruhlar qo'shiladi.
- Boshqa Telegram akkauntga bog'langan profil qayta bog'lanmaydi.
- Veb-panelda talabaning o'z telefoni takrorlanmaydi (ota-ona telefoni oila uchun takrorlanishi mumkin).

### To'lov sahifasi va bot kartasi
- Narx endi guruhning oylik narxi (3 oylik jami emas).

## v65

### Qarz ko'rsatkichi tuzatildi
- Bot va admin ro'yxatida «Qarz» endi faqat muddati o'tgan oylar bo'yicha (ledger) ko'rsatiladi. Avval kurs bo'yicha butun summa (oylik narx x 3) qarz sifatida chiqardi.
- Kelgusi oylar uchun to'lanadigan summa «Kelgusi to'lov» deb alohida ko'rsatiladi.
- Bot kartasida «kerak» o'rniga «jami» yozuvi ishlatiladi.

## v64

### Narx: faqat guruh darajasida
- Pul hisobi (kutilgan summa, oylik qarz, hisobot, bot) faqat o'sha guruhning oylik narxidan hisoblanadi. Fan (kurs) narxi hisobga olinmaydi.
- Talabaning kelishilgan summasi = guruh oylik narxi x kurs davomiyligi - chegirma. Bir fan ichidagi ikki guruh o'z summasiga ega.
- Guruh narxi 0 dan katta bo'lishi shart (veb formada). Bot orqali yaratilgan guruh ham narxni saqlaydi.
- Kurs formasi va fan sahifasidan narx olib tashlandi.

### Migratsiya 0021
- Narxi 0 bo'lgan mavjud guruhlarga bir martalik narx kiritiladi: fan narxi / davomiylik (oylik).
- Diqqat: mavjud guruhlar narxini veb-panelda guruh tahrirlash orqali tekshiring.


### Qarzdorlar: to'g'ri hisob
- Qarzdorlar soni endi **noyob talabalar** bo'yicha: bir talaba bir necha guruhda bo'lsa ham bir marta sanaladi (bosh sahifa va bot).
- Jami qarz — talabaning barcha guruhlari bo'yicha muddati o'tgan qarzlar yig'indisi (`Enrollment.debt`, `Student.debt`), oylik hisob (ledger) asosida.
- Qarzdorlar ro'yxati (bot) talabalar bo'yicha guruhlangan holda chiqadi.

### Kutilgan summa: guruh narxi
- `Enrollment.amount_due` guruhning oylik narxidan hisoblanadi (oylik narx × kurs davomiyligi − chegirma). Guruh narxi yo'q bo'lsa, kurs narxi ishlatiladi.
- Shu tufayli hisobotdagi «Jami kutilgan» va qoldiqlar nol bo'lib qolmaydi.

### Hisobot va statistika
- Veb hisobot va bot hisoboti bir xil `ledger.portfolio()` funksiyasidan foydalanadi: kutilgan, tushgan, shu oy qarzi va jami qarz.
- «Shu oy tushgan» summa to'g'ridan-to'g'ri to'lovlar querysetidan olinadi (bekor qilinganlar hisobga olinmaydi), fan va guruh kesimida ham.

### Telegram bot: ro'yxatdan o'tishni tasdiqlash
- Admin ga keladigan so'rov xabarida tugmalar bor: «✅ Tasdiqlash» va «❌ Rad etish».
- Tasdiqlanganda o'quvchi so'rovda tanlagan BARCHA guruhlarga yoziladi (har guruh uchun oylik hisob ochiladi).
- Tugma bosilgach xabar natija bilan yangilanadi va tugmalar olib tashlanadi. Faqat administrator tasdiqlay oladi.

### Boshqa o'zgarishlar
- Oylik eslatmalar, profil, guruh sahifasi, to'lov sahifasi, admin filtri va portal qarzni `debt` bo'yicha ko'rsatadi.

## v62

### Dars kunlari: bir xil mantiq
- Kun nomlari endi to'liq ham, qisqa ham tanilади: «Shanba», «Seshanba», «Payshanba», «Juma» va «Se», «Pay», «Sha», «Ju» bir xil hisoblanadi (`day_code`, `parse_schedule`).
- Dars jadvali, davomat bo'limi va bot bitta funksiyadan (`parse_schedule`) foydalanadi. Shanba darsi endi jadvalda ham, davomatda ham to'g'ri chiqadi.
- Jadvalda kunlar to'liq nomda chiqadi; davomat ro'yxatida guruhning dars kunlari ko'rsatiladi.

### O'quvchi qo'shish: ko'p guruh
- Veb-admin «O'quvchi qo'shish» formasida guruhlar endi belgilash katakchalari (checkbox) orqali tanlanadi. Bir nechta guruh belgilanadi.
- Har bir tanlangan guruhga alohida yozilish yaratiladi; har biri o'z guruh narxi bo'yicha oylik qarzga ega bo'ladi.
- Bir fanning ikki guruhi yoki dars vaqti to'qnashuvi forma darajasida rad etiladi.
- Guruh sahifasidan «+ O'quvchi» orqali kelganda, o'sha guruh oldindan belgilangan turadi.

### Migratsiya
- Yo'q (ma'lumotlar bazasi tuzilishi o'zgarmadi; o'zgarish mantiq va formada).

### Testlar
- 253 ta test o'tadi. Yangi: `core/test_v62.py`.

## v61

### Bot: ro'yxatdan o'tish va ko'p guruh
- /register: kunlik kod → ism → telefon → ota-ona → **bir nechta guruhni belgilash** (✅ belgilar) → «Tayyor».
- So'rov darhol bazaga tushmaydi. Admin «Tasdiqlar» sahifasida ko'radi: so'rovdagi barcha guruhlar, ixtiyoriy qo'shimcha guruh bilan «Tasdiqlash ✅» yoki «Rad etish ❌».
- Tasdiqlanganda o'quvchi tanlagan BARCHA guruhlarga bir varaqada yoziladi (fan takrorlansa yoki dars vaqti to'qnashsa, rad etiladi).

### Ustoz davomati (bot)
- Ustoz botda «📋 Davomat» → ochiq guruh → kelmagan o'quvchini bosadi (❌). Bir bosish = darhol saqlanadi.
- Ota-ona botiga: «Farzandingiz {ism} bugun {guruh} darsga kelmadi ❌» xabari va sabab tugmalari ketadi.
- «📨 Yuborish» bir marta: davomat qulflanadi, faqat admin tahrirlaydi.

### Dars jadvali
- «Boshqa → Jadval»: hafta kunlari bo'yicha guruhlar, dars vaqtlari, ustozlar.

### Chiqimlar va sof foyda
- «Boshqa → Chiqimlar»: ijara, kommunal, o'qituvchilar oyligi, reklama, jihoz, boshqa. Faqat moliya/admin kiritadi, faqat admin o'chiradi.
- Bosh sahifada «Shu oy sof foyda» kartochkasi: tushum − chiqim, chiqim ulushi progress barda.

### Oylik qarz (ledger)
- Ledger hisob-kitobi so'rovda (on-the-fly) bajariladi: har oyning birinchi kunida alohida "yozuv ochish" shart emas — yangi oy kirishi bilan joriy oy qarzi guruh narxi bo'yicha avtomatik paydo bo'ladi.
- Eslatma: `send_payment_reminders` buyrug'i (qarzdorlarga bot orqali) cron bilan ishlatiladi (quyida).

### Migratsiya
- 0020: `RegistrationRequest.groups`, `Expense`.

### Testlar
- 248 ta test o'tadi. Yangi: `core/test_v61.py`.

## v60

### Guruhga o'quvchi qo'shish
- Guruh sahifasida «+ O'quvchi qo'shish»: mavjud o'quvchini jonli qidiruv orqali (ism yozilganda ro'yxat chiqadi) yoki yangi anketa bilan qo'shish.
- Bir vaqtda bir nechta guruh tanlash mumkin. Bir fanning ikki guruhiga yozish va vaqt to'qnashuvi rad etiladi.

### Ommaviy import
- Admin: «Import» (Boshqa bo'limida). CSV (UTF-8) fayl: full_name, phone, group [, course, parent_phone, discount]. Har bir qator alohida tekshiriladi, xatolar ro'yxatda ko'rsatiladi.

### Bot orqali ro'yxatdan o'tish (tasdiqlash gate)
- O'quvchi botda /register → administrator bergan BUGUNGI kodni kiritadi → ism, telefon, ota-ona telefoni.
- Ma'lumot darhol bazaga tushmaydi: «Tasdiqlar» sahifasida kutiladi. Admin «Tasdiqlash ✅» (guruh tanlab) yoki «Rad etish ❌» bosgandagina Student yaratiladi yoki so'rov rad etiladi.
- Kunlik kod faqat o'sha kuni amal qiladi («Tasdiqlar» sahifasida ko'rinadi, yangisini yaratish mumkin).

### Qarz hisobi (tuzatish)
- Bosh sahifadagi qarzdorlar soni, qarz summasi va shu oy tushumi endi faqat oylik hisobdan (ledger) olinadi. Guruh narxi o'zgarsa, qarz darhol qayta hisoblanadi (alohida sinxronlash talab etilmaydi: qarz so'rovda hisoblanadi, nusxasi saqlanmaydi).

### Migratsiya
- 0019: `DailyCode`, `RegistrationRequest`.

### Testlar
- 240 ta test o'tadi. Yangi: `core/test_v60.py`.

## v57

### Tuzatishlar
- "Qarzsiz" belgisi endi faqat joriy oy to'langan bo'lsa chiqadi. Yangi oy boshlanib, to'lov kiritilmagan bo'lsa, o'quvchi qizil (Qarzdor) bo'ladi.
- Guruh formasida (yaratish va tahrirlash) «Guruh narxi (so'm / oy)» maydoni bor va bazaga saqlanadi (`Group.price`, migratsiya 0018).
- O'quvchi guruhga qo'shilganda oylik qarz guruh narxi bo'ladi. Guruh narxi bo'sh bo'lsa, kurs narxi / davomiylik ishlatiladi.

### Eslatma
- Migratsiyadan oldin yaratilgan guruhlarning narxi 0. Ularga "Tahrirlash" orqali narx kiriting.

### Testlar
- 227 ta test o'tadi. Yangi: `core/test_v57.py`.

## v56

### Navigatsiya
- Bosh sahifadagi fan kartochkasi to'g'ridan-to'g'ri shu fanning guruhlari ro'yxatiga olib boradi (`/dashboard/oquvchilar/?fan=`).
- Guruhlar sahifasida guruh kartochkasining istalgan joyi bosiladi — guruh sahifasiga (o'quvchilar va davomat) o'tadi.

### Oylik to'lov hisobi (Monthly Ledger)
- Kurs narxi davomiylik oylariga bo'linadi (oylik to'lov = (narx − chegirma) / davomiylik).
- Har bir oy alohida holatda: To'langan (yashil), Qarz (qizil), Kutilmoqda (kelgusi oylar).
- To'lov kiritishda «Qaysi oy uchun» tanlanadi. Oy ko'rsatilmasa, to'lov eng eski qarzli oyga taqsimlanadi.
- Talaba profilida oylik holat ko'rinadi; o'quvchilar ro'yxatidagi nuqta joriy oy bo'yicha.
- Ota-ona botdagi farzand natijalarida oylik holat ham chiqadi.
- Migratsiya 0017: `Payment.for_month`.

### Bot
- `/start` har doim eskirgan holatlarni tozalaydi. Ro'yxatdan o'tgan foydalanuvchi uchun darhol yangilangan asosiy menyu chiqadi, qayta ro'yxatdan o'tish shart emas.
- Bot ishga tushganda va `/start` da buyruqlar ro'yxati (`set_my_commands`) Telegram serveriga yuboriladi: /start, /menu, /kabinet, /cancel.

### Testlar
- 222 ta test o'tadi. Yangi: `core/test_v56.py`.

## v49

### Navigatsiya
- Bosh sahifadagi fan kartochkasi fan sahifasiga olib boradi: shu fanning guruhlari, ustozi, jadvali va talabalar soni. Har bir guruhdan guruh o'quvchilari va tafsilotiga o'tish mumkin.

### Telefon va oila
- Bir telefon raqami ostida bir nechta farzand (bitta oila) qo'shilishi mumkin. Takrorlanish cheklovi olib tashlandi (forma va ota-ona Telegram ID'si).
- Bot: ota-ona raqami bilan ulansa, shu raqamdagi BARCHA farzandlar bog'lanadi. «📊 Farzandimning natijalari» har bir farzand uchun alohida xabar yuboradi.

### Ustoz va farzand
- Ustozning o'z farzandi bo'lsa, bosh sahifada «Mening farzandlarim» bo'limi chiqadi. Farzand profili ustozning guruhidan qat'i nazar ochiladi.
- Ustoz botida ham farzand tugmasi chiqadi (farzandi bor bo'lsa). Ustoz paneli va farzand ma'lumotlari alohida.
- Begona o'quvchi profili ustozga ochilmaydi.

### Davomat vaqti
- Davomat dars boshlanishidan 15 daqiqa oldin ochiladi va kun oxirigacha (23:59) ochiq turadi. Istalgan vaqtda saqlanadi. «Yuborish» dan keyin qulflanadi.

### O'quvchilar ro'yxati
- Tezkor (live) qidiruv, fan va guruh bo'yicha filtr.
- Moliyaviy belgi: yashil — to'langan, qizil — qarzdor, kulrang — guruhsiz.

### Migratsiya
- 0016: `Student.parent_telegram_id` dagi takrorlanmaslik cheklovi olib tashlandi.

### Testlar
- 212 ta test o'tadi. Yangi: `core/test_v49.py`.

## v47

### Ota-ona kabineti (bot)
- Ota-ona menyusida «📊 Farzandimning natijalari» tugmasi: har bir farzand uchun guruh, o'qituvchi, jadval, shu oy va umumiy davomat (%), o'rtacha ball va guruhdagi o'rin, oxirgi 5 ta test bali va to'lov/qarz holati.

### Davomat xabarnomalari
- Bot orqali «Kelmadi» belgilansa, ota-onaga darhol xabar ketadi (web'dagi kabi). Bir marta yuboriladi.
- Sabab tugmalari: «🤒 Kasal», «🚗 Oilaviy», «✍️ Boshqa». Ota-ona bosgan sabab bazaga saqlanadi.
- Oylik eslatma (`send_payment_reminders`, har oy 20-sana) o'zgarmagan.

### To'lov turlari
- To'lov usuli: «Naqd pul», «Plastik karta», «Click/Payme o'tkazma». Eski «Click» va «Payme» yozuvlari «Click/Payme o'tkazma» ga avtomatik o'tkaziladi (migratsiya 0015).
- Hisobotda (veb va bot) to'lov turlari bo'yicha shu oydagi summalar.

### Testlar
- 201 ta test o'tadi. Yangi testlar: `core/test_v47.py`.

## v46

### Tuzatishlar (testlar)
- To'lov testi joriy «aqlli to'lov» kontraktiga moslandi (`student_id`, `enrollment[]`, `amount_<id>`).
- Fanlar tartibi testidagi takroriy «A2» guruhi tuzatildi (asosiy sozlamada allaqachon bor edi).

Barcha testlar o'tadi: 194 ta. Migratsiya yo'q.

## v45

### Select oynalari
- Brauzerning qora standart oynasi endi ishlatilmaydi. Barcha dashboard select'lari shaffof, oq ro'yxat bilan almashtirildi (`core/static/core/zk-select.js`).
- Asl `<select>` yashirin qoladi: qiymat va forma yuborish shu bilan ishlaydi. Majburiy maydon bo'sh bo'lsa, forma yuborilmaydi.

### Fan va guruh qo'shish
- Talabaga bir nechta guruh checkbox kartochkalari orqali qo'shiladi.

## v44

### Aqlli to'lov qo'shish
- Talabani telefon raqami yoki ism-familiyasi bo'yicha qidirish (qisman mos keladi, arxivdagilar chiqmaydi).
- Talaba tanlanganda uning faol fan va guruhlari, ustozi va qarzi ro'yxatda chiqadi.
- Guruh tanlanganda uning narxi summaga avtomatik qo'yiladi. Bir nechta guruh tanlansa, jami summa avtomatik hisoblanadi. Har bir guruh summasi qo'lda o'zgartirilishi mumkin (qisman to'lov uchun).
- Har bir tanlangan guruh uchun alohida to'lov yoziladi.

### Dizayn
- Select oynalari endi oq va yumaloq ko'rinadi (qora standart oyna yo'q).
- Qidiruv natijalari va guruh kartalari shaffof (glass) ko'rinishda.

## v41

### Fanlar va guruhlar
- Har bir fan bosiladigan kartaga aylandi. Ichida shu fanning barcha guruhlari tabiiy tartibda chiqadi (A1, A2, A10, B1).
- Guruh qatoridan guruh sahifasiga o'tish mumkin. Admin uchun fan va guruhni tahrirlash havolalari bor.

### Dizayn
- Barcha sahifalar headeridagi logotip olib tashlandi (dashboard, admin, talaba portali).
- Hamma «orqaga» tugmalari yagona komponentga (`dashboard/_back.html`) o'tkazildi.

## v38

### Bot menyusi
- Pastki klaviatura hamma rol uchun aynan 3 ta toza tugma: 🌐 Boshqaruv paneli, 📊 Hisobot / Statistika, ⚙️ Sozlamalar / Yordam.
- `/start` (ro'yxatdan o'tgan foydalanuvchi uchun) va `/menu` inline tugmali menyu chiqaradi. Hisobot va Yordam ham inline tugmalardan ochiladi.

### Ota-onaga kelmaslik xabari
- Davomat saqlanganda «Kelmadi» belgilangan talabaning ota-onasiga xabar ketadi: «Assalomu alaykum! Farzandingiz [Ism] bugun [Fan · Guruh] darsiga qatnashmadi. Iltimos, sababini belgilang:» va tugmalar: 🤒 Tobim yo'q, 🚗 Oilaviy sabab, ✍️ Boshqa sabab yozish.
- Xabar bir marta ketadi (`parent_notified_at`). Talaba keyin boshqa holatga o'tsa, belgi tozalanadi.
- Sabab bazaga yoziladi (`Attendance.absence_reason`, `absence_reason_text`, `absence_reason_at`). Ustoz va adminga bildirishnoma yaratiladi (`Notification`) va Telegram orqali ham yuboriladi. Bosh sahifada «Bildirishnomalar» kartasi bor.
- Faqat shu talabaning ota-onasi (yoki talabaning o'zi) tugmalarga javob bera oladi.

### Oylik to'lov eslatmasi
- Yangi buyruq: `python manage.py send_payment_reminders` (`--dry-run` bilan sinash mumkin).
- Qarzdor talabaning ota-onasiga: ism, guruh, qarz summasi va eslatma. Bir talabaga bir oyda bir marta (`PaymentReminderLog`).
- Server cron: har oy 20-sanasi soat 10:00 da (README.md ga qarang).

### Profil (talaba) yangilandi
- Davomat foizi progress bar bilan, markaz reytingi o'rni va o'rtacha foizi, to'lov holati kartalari.
- Har guruh kartasida davomat foizi (butun tarix bo'yicha) va guruhdagi o'rin.

### Aqlli guruh formasi
- Guruh qo'shishda ustoz tanlansa, uning fani avtomatik tanlanadi. Admin uni keyin o'zgartirishi mumkin.

### Migratsiya
- `0014_absence_notifications_reminders`: Attendance ga 4 ta maydon, `Notification` va `PaymentReminderLog` jadvallari.

## v37

### Pastki menyu va «Boshqa»
- Pastki menyu 4 ta: Bosh sahifa, Guruhlar, Davomat, Boshqa (o'zgarmagan).
- «Boshqa» sahifasidan Django Admin havolasi olib tashlandi. Faqat veb-interfeys bo'limlari qoldi: reyting, testlar, fanlar, to'lovlar, hisobot, ustozlar, profil.

### Forma soddalashtirildi
- Talaba qo'shish: F.I.Sh., telefon, ota-ona telefoni va bitta guruh. Chegirma va fan filtri olib tashlandi. Qo'shimcha fanlar «Fan qo'shish» orqali qo'shiladi. Dublikat telefon raqam rad etiladi.
- Ustoz qo'shish/tahrirlash: F.I.Sh., telefon va fani (yangi maydon: `User.subject`, migratsiya `0013_user_subject`). Faollik belgisi olib tashlandi.
- Umumiy forma (`form.html`) va barcha `.zk-input` maydonlari mobil uchun ixcham, yagona uslubda.

### Yagona zamonaviy uslub
- Qayta yozildi: Fanlar (rangli kartochkalar), Hisobot (progress barlar va rangli kartochkalar), Ustozlar (avatar, fan, guruhlar), Profil, Testlar va ball kiritish (mobil kartochkalar, sticky tugma), Davomat belgilash (radio chiplar).
- Hisobotda yig'ilish foizi uchun `paid_percent` qo'shildi.

### Mavjud (v35 dan o'zgarmagan)
- Bosh sahifa va guruhlar sahifasidagi progress barlar, reyting kartochkalari, 4 talik pastki menyu.

### Ma'lum cheklovlar
- Talaba profili sahifasi (`profile.html`) hali eski uslubda.
- Ustozning «fani» hozircha ma'lumot sifatida saqlanadi. Guruh yaratishda avtomatik tanlanmaydi.
- Yangi migratsiya: `core.0013_user_subject` (ustoz fani). Testlar bilan birga `migrate` qilinadi.

## v35

### Dizayn (Web App)
- Tailwind CSS (CDN) va yumshoq burchakli (rounded-2xl), soyali kartochkalar, bosilganda animatsiya (active:scale).
- Vektor (SVG) ikonkalar: `{% icon "nom" %}` tegi (`core/templatetags/zk_ui.py`). Emojilar o'rniga.
- Progress barlar: bosh sahifada tushum yig'ilishi, faollik, qarzdorlik, davomat foizi — animatsiya bilan to'lib boradi (`dashboard/_progress.html`).
- Fan ranglari: Matematika — indigo, Nemis tili — zumrad, Ingliz — ko'k, Fizika — binafsha va h.k. (`subject_color` filtri).
- Reyting: 1/2/3-o'rin shohsupasi (oltin, kumush, bronza, toj ikonkasi), qolgan o'rinlar ro'yxati.
- Nishonlar (badges): talaba — "Davomat qiroli", "Qarzsiz", "Tirishqoq", "Top 3"; guruh — "Faol guruh", "Katta guruh" (`core/gamification.py`).
- Pastki menyu 4 ta saqlandi: Bosh sahifa, Guruhlar, Davomat, Boshqa. Faol tugma gradient, ko'tarilgan va nuqta animatsiyasi bilan.
- Talaba kabineti (Mini App): progress animatsiyasi, yumaloq kartochkalar, fanlar uchun rangli chiziq.

## v34

### Arxitektura va UI
- Boshqaruv paneli (bosh sahifa) faqat statistika: shu oy tushumi, faol o'quvchilar, faol guruhlar, qarzdorlar, kurslar va oxirgi amallar. Davomat tugmalari va jadvallari olib tashlandi.
- Davomat alohida bo'lim: `/dashboard/davomat/` — guruhlar va bugungi holat. Belgilash `/dashboard/davomat/<id>/` da, dars vaqtida (ustoz uchun). Sahifada so'nggi darslar ro'yxati ham bor.
- Pastki menyu 4 ta: Bosh sahifa, Guruh va o'quvchi, Davomat, Boshqa.
- «Boshqa» (`/dashboard/menu/`): reyting, testlar, fanlar, to'lovlar, hisobot, ustozlar, profil (rolga qarab).
- Reyting alohida sahifada: `/dashboard/reyting/`.
- O'quvchilar sahifasida guruhlar ro'yxati.

### Bot
- Menyuda faqat 3 ta tugma: 🌐 Boshqaruv paneli (Kabinet), 📊 Hisobot / Statistika, ⚙️ Sozlamalar / Yordam.
- Boshqaruv amallari (o'quvchi, to'lov, guruh, davomat, sababli, tahrirlash) botdan olib tashlandi, veb panelda bajariladi.
- Bot kodi: `bot_panels.py` (3 tugma), `bot_create.py` o'chirildi, `/tolov`, `/qarzdorlar`, `/rekvizit` olib tashlandi.

### Tuzatishlar
- Bosh sahifadagi oy tushumi bekor qilingan to'lovlarni hisobga olmaydi.
- Qidiruv qarzdorlar ro'yxatiga ham qo'llanadi (endi o'quvchilar sahifasida).

## v33

### Tuzatishlar
- Bosh sahifada ism bo'yicha qidiruv endi qarzdorlar ro'yxatiga ham qo'llanadi (KPI jami summalari o'zgarmaydi).
- Regressiya testlari qo'shildi: ustoz bir nechta guruhda, talaba faqat o'z natijasi va guruhdagi o'rni, qidiruv qarzdorlarga.

# O'zgarishlar

## v32

### Boshqaruv paneli (bosh sahifa)
- 1-qism: kurslar bo'yicha statistika (guruhlar, faol o'quvchilar). Moliya kartochkalari (tushum, qarzdorlar) faqat admin/moliyada.
- 2-qism: o'quvchilar jadvali — ism bo'yicha qidiruv va kurs filtri. Har bir qatorda fan, guruh va ustoz ko'rinadi.
- 3-qism: reyting — tanlangan guruh bo'yicha va markaz bo'yicha TOP 10. Ustoz faqat o'z o'quvchilarining reytingini ko'radi.

### Reyting (core/rankings.py)
- `overall_standings(teacher=None, limit=None)`: markaz bo'yicha umumiy reyting. Ustoz uchun faqat o'z guruhlari.

### Ustoz kabineti (veb panel)
- `/dashboard/testlar/`: guruhlardagi testlar, guruh reytingi.
- `/dashboard/testlar/yangi/`: yangi test (faqat o'z guruhiga).
- `/dashboard/testlar/<id>/tahrirlash/`: test nomi, sana, maksimal ball (guruhini o'zgartirib bo'lmaydi).
- `/dashboard/testlar/<id>/natijalar/`: har bir talaba uchun ball kiritish va tahrirlash. Bitta xato bo'lsa hech narsa saqlanmaydi. Bo'sh maydon natijani o'chiradi.
- Boshqa ustozning guruhi 404 qaytaradi.

### Admin va profil
- `/dashboard/profil/`: har qanday xodim o'z ism, telefon va parolini o'zgartiradi (sarlavhadagi 👤 tugmasi).
- `/dashboard/ustoz/qoshish/` va `/dashboard/ustoz/<id>/tahrirlash/`: admin ustoz qo'shadi va tahrirlaydi. Ustoz parolsiz yaratiladi va Telegram orqali kiradi.
- Ustozlar ro'yxatida ✏️ va «+ Ustoz qo'shish» tugmalari (faqat admin).
- Django admin → Testlar: talaba ro'yxati faqat shu testning guruhidagi faol talabalar bo'ladi.

### Telegram bot
- «🧭 Veb bo'limlar» tugmasi (admin, moliya, ustoz). Bo'lim tanlanganda har safar yangi 5 daqiqalik havola yaratiladi:
  bosh sahifa, testlar, profil; admin va moliya uchun o'quvchilar, ustozlar, fanlar va guruhlar, to'lovlar.
- Kirish havolasida `next` parametri: faqat `/dashboard/` ichidagi manzilga yo'naltiradi (ochiq yo'naltirishdan himoya).

### Tuzatilgan kamchiliklar
- O'quvchi profilida guruh reytingi har bir yozilish uchun qayta hisoblanardi. Endi har bir guruh uchun bir marta.
- Django admin'da test natijasi uchun talabalar ro'yxatida boshqa guruhlarning talabalari ham chiqardi. Endi faqat shu guruh.
- `tg/login` havolasi har doim `/dashboard/` ga yo'naltirardi. Endi `next` ruxsat etilgan yo'lga yo'naltiradi.
- Ustozga test natijalarini ko'rish uchun veb-sahifa yo'q edi (faqat admin Django panelida).

### Ma'lum cheklovlar
- Ustoz botdan to'g'ridan-to'g'ri ball kiritmaydi. Bot veb natija sahifasiga havola beradi.
- Davomatni tahrirlash mavjud `/dashboard/davomat/<id>/` sahifasi orqali; o'tgan darslar uchun ruxsat qoidalari o'zgarmagan.
- Migratsiya yo'q (v32 da yangi model qo'shilmagan): `core.0012` o'rnatilgan bo'lishi kerak.

## v89
- O‘quvchi profilida oylik davomat kalendari (oylar bo‘yicha o‘tish, rangli kunlar, ro‘yxat)
- «Orqaga» tugmalaridagi ikki marta strelka tuzatildi; Jadval sahifasiga tugma qo‘shildi; Davomat sahifasi tugmasi to‘g‘ri joyga qaytadi

## v90
- SMS zaxira kanal (Eskiz, sukut bo‘yicha o‘chiq): Telegramga ulanmagan qarzdorlarga; SMS jurnali (SmsLog, migratsiya 0037)
- O‘quvchilar eksporti (CSV): dashboard/oquvchilar/eksport/
- O‘quvchi kabineti (Mini App): davomat oylik kalendar, 6 oy ichida o‘tish

## v91
- «Orqaga» tugmasi qayerdan kelingan bo‘lsa o‘sha sahifaga qaytaradi (to‘lovlar -> o‘quvchi -> orqaga = to‘lovlar)
- Kabinet bo‘limlari brauzer tarixiga yoziladi, Telegram BackButton ulandi
- Pastki menyuda «Boshqa» ichki sahifalarda faol
- Profil: darssiz o‘quvchida «0%» o‘rniga «—»; 🗄 belgisi SVG ikonkaga almashtirildi
- Yetishmayotgan 8 ta CSS utilita qo‘shildi

## v92
- Emoji o'rniga hamma joyda SVG ikonkalar (davomat, guruh, jadval, profil, to'lov holati, tasdiqlar, test natijalari).
- Pastki menyu: admin/moliya rollari uchun 5-tab "To'lovlar" (oldin 4 ta edi; test shunga moslandi). "Boshqa" ichki sahifalarda faol.
- Past kontrastli (slate-400) matnlar slate-500 ga; bo'sh holat kartalari tozalandi.
- Tailwind to'liq qayta qurildi (tw.css).

## v93
- Chegirma bitta qadamda: «Chegirma berish» (foiz yoki summa, qaysi oydan, necha oyga yoki butun kurs davomida). O'tgan oylar uchun tizim «Tuzatish»ni o'zi yozadi (bir tranzaksiyada, xato bo'lsa hech narsa yozilmaydi).
- Admin bloki bitta tanlovga keltirildi: Chegirma / Narxni o'zgartirish / Bir oyga tuzatish. Eski «Narx, chegirma, tuzatish» matni almashtirildi.
- Yangi: services.give_discount, test_v92 (4 test).
- Qidiruv: yagona qoida (core/student_search.py). Apostrof turlari (o', oʻ, o’), lotin/kirill, so'z tartibi va ortiqcha bo'shliq farq qilmaydi. To'lov qidiruvi, o'quvchilar ro'yxati, guruhga qo'shish, bot va lidlar qidiruvida ishlatiladi.
- Profilda har bir fan kartasida «Faqat shu fandan chiqarish» (boshqa fanlar saqlanadi). Umumiy tugma «Arxivlash (barcha fanlardan)» deb nomlandi, arxivlash sahifasida barcha fanlardan chiqishi haqida ogohlantirish qo'shildi.

## v94
- Yangi dizayn: iliq qog'oz tusidagi ranglar tizimi (tokens.css), Geist shrifti (serverdan, tashqi yuklashsiz), qayta ishlangan kartalar, statuslar, menyu va kompyuter ko'rinishidagi yon panel. Mantiq o'zgarmagan, migratsiya yo'q.

## v95
- Telegram ichida panel: BackButton ulandi (bosh sahifadan boshqa sahifalarda ko'rinadi, bitta sahifa orqaga qaytaradi; tizimdagi «orqaga» ilovani yopmaydi).
- Dars jadvali o'qish: kunlar vaqtdan keyin ham yozilsa, uzun chiziqcha (–, —), nuqtali vaqt (16.30), qisqartmalar (Ch, Pa, Sh, Ya), kirill/ruscha kunlar tanildi.
- Qidiruv: imlo farqlariga chidamli zaxira solishtirish (Muhammad/Muxammad/Mukhammad, Qodir/Kodir).

## v96
- Davomat sahifasini shunchaki ochish endi jadvalda yo'q kunga (masalan yakshanba) bo'sh dars yozuvi yaratmaydi; yozuv davomat saqlanganda yaratiladi.
- Kalendar: jadvaldan tashqari kunda faqat haqiqiy dars (davomat belgilangan/yuborilgan yoki ko'chirilgan) ko'rinadi. Oldin yaratilgan bo'sh «sharpa» darslar yashiriladi.
- To'lovlar ro'yxatidan o'quvchi profiliga kirilganda «Orqaga» va pastki menyu To'lovlar'da qoladi (oldin O'quvchilar'ga o'tib ketardi).
