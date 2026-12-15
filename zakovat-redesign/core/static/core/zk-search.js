/* Zakovat: tezkor qidiruv. Server qidiruvi (core/student_search.py) bilan bir xil qoida:
   apostrof turlari, lotin/kirill, so'z tartibi, imlo farqlari (Muhammad/Muxammad), telefon (har qanday yozuv, 0901234567). */
(function (root) {
  "use strict";
  var CYR = { "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "yo", "ж": "j", "з": "z", "и": "i",
    "й": "y", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t",
    "у": "u", "ф": "f", "х": "x", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sh", "ъ": "", "ь": "", "ы": "i",
    "э": "e", "ю": "yu", "я": "ya", "ў": "o", "қ": "q", "ғ": "g", "ҳ": "h" };
  function key(v) {
    var t = String(v == null ? "" : v);
    if (t.normalize) t = t.normalize("NFKC");
    t = t.toLowerCase().replace(/[’‘ʻʼ`´']/g, "");
    var out = "";
    for (var i = 0; i < t.length; i++) { var c = t.charAt(i); out += CYR.hasOwnProperty(c) ? CYR[c] : c; }
    return out.replace(/\s+/g, " ").trim();
  }
  function loose(v) {
    var t = key(v);
    [["kh", "h"], ["x", "h"], ["q", "k"], ["w", "v"], ["ts", "s"], ["yo", "o"], ["yu", "u"], ["ya", "a"]].forEach(function (p) {
      t = t.split(p[0]).join(p[1]);
    });
    return t.replace(/(.)\1+/g, "$1");
  }
  function digits(v) { return String(v == null ? "" : v).replace(/\D/g, ""); }
  function tokens(s) { return s.split(" ").filter(Boolean); }
  function nameMatch(name, q) {
    var qt = tokens(key(q));
    if (!qt.length) return true;
    var k = key(name);
    if (qt.every(function (t) { return k.indexOf(t) !== -1; })) return true;
    var l = loose(name);
    return tokens(loose(q)).every(function (t) { return t.length >= 3 && l.indexOf(t) !== -1; });
  }
  function phoneMatch(phones, q) {
    var qd = digits(q);
    if (qd.length === 10 && qd.charAt(0) === "0") qd = qd.slice(1);
    if (qd.length < 3) return false;
    return phones.some(function (p) { return digits(p).indexOf(qd) !== -1; });
  }
  /** phones: massiv yoki «|» bilan ajratilgan matn */
  function matches(name, phones, q) {
    if (!String(q || "").trim()) return true;
    var list = Array.isArray(phones) ? phones : String(phones || "").split("|");
    return nameMatch(name, q) || phoneMatch(list, q);
  }
  /** Ro'yxat elementlarini filtrlaydi: element [data-name] va [data-phone] (ixtiyoriy) atributlariga ega bo'lsin. */
  function bind(input, items, emptyEl) {
    function run() {
      var q = input.value, shown = 0;
      items.forEach(function (el) {
        var ok = matches(el.getAttribute("data-name"), el.getAttribute("data-phone"), q);
        el.style.display = ok ? "" : "none";
        if (ok) shown++;
      });
      if (emptyEl) emptyEl.classList.toggle("hidden", shown > 0 || items.length === 0);
    }
    input.addEventListener("input", run);
    run();
  }
  var api = { key: key, loose: loose, matches: matches, bind: bind };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.zkSearch = api;
})(typeof window !== "undefined" ? window : this);
