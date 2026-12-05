/* Zakovat UI: tasdiqlash oynasi, yuborish holati, "Yana ko'rsatish" */
(function () {
  "use strict";
  function modal(message, onOk) {
    var bg = document.createElement("div");
    bg.className = "zk-modal-bg";
    bg.innerHTML = '<div class="zk-modal" role="alertdialog" aria-modal="true"><p class="zk-modal-msg"></p>' +
      '<div class="zk-modal-act"><button type="button" class="zk-btn-ghost" data-x>Bekor qilish</button>' +
      '<button type="button" class="zk-btn-danger" data-ok>Ha, tasdiqlayman</button></div></div>';
    bg.querySelector(".zk-modal-msg").textContent = message;
    function close() { bg.remove(); document.removeEventListener("keydown", key); }
    function key(e) { if (e.key === "Escape") close(); }
    bg.addEventListener("click", function (e) { if (e.target === bg || e.target.hasAttribute("data-x")) close(); });
    bg.querySelector("[data-ok]").addEventListener("click", function () { close(); onOk(); });
    document.addEventListener("keydown", key);
    document.body.appendChild(bg);
    bg.querySelector("[data-ok]").focus();
  }
  // «Orqaga» tugmasi: foydalanuvchi qayerdan kelgan bo'lsa, o'sha sahifaga qaytaradi (masalan, to'lovlar -> o'quvchi -> orqaga = to'lovlar).
  // Forma sahifalaridan (saqlashdan keyin) qaytmaydi: href dagi sahifaga boradi.
  var NO_RETURN = /(qoshish|tahrirlash|yangi|import|\/tolov\/($|\d)|aloqa|yozish|chiqish|kirish|arxiv|qaytarish|bekor|chiqarish|toxtatish|tasdiq|rad|login)/;
  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest("a[data-zk-back]");
    if (!a || e.defaultPrevented || e.metaKey || e.ctrlKey || e.shiftKey || e.button) return;
    try {
      if (!document.referrer || history.length < 2) return;
      var ref = new URL(document.referrer);
      if (ref.origin !== location.origin || ref.pathname === location.pathname) return;
      if (NO_RETURN.test(ref.pathname) || ref.pathname.indexOf("/dashboard/") !== 0) return;
      e.preventDefault();
      history.back();
    } catch (err) { /* oddiy havola ishlaydi */ }
  });
  document.addEventListener("submit", function (e) {
    var f = e.target;
    if (!(f instanceof HTMLFormElement) || e.defaultPrevented) return;
    var msg = f.getAttribute("data-confirm");
    if (msg && !f.__zkOk) {
      e.preventDefault();
      modal(msg, function () { f.__zkOk = true; if (f.requestSubmit) f.requestSubmit(); else f.submit(); });
      return;
    }
    if (f.method && f.method.toLowerCase() === "post") {
      var b = f.querySelector('button[type=submit],input[type=submit]');
      if (b && !b.disabled) {
        setTimeout(function () { b.disabled = true; b.classList.add("zk-loading"); }, 0);
        setTimeout(function () { b.disabled = false; b.classList.remove("zk-loading"); f.__zkOk = false; }, 8000);
      }
    }
  }, true);
  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll("[data-more]").forEach(function (box) {
      var step = parseInt(box.getAttribute("data-more"), 10) || 30;
      var items = Array.prototype.slice.call(box.querySelectorAll("[data-item]"));
      if (items.length <= step) return;
      var shown = step;
      function apply() { items.forEach(function (el, i) { el.style.display = i < shown ? "" : "none"; }); btn.style.display = shown >= items.length ? "none" : ""; btn.textContent = "Yana ko'rsatish (" + (items.length - shown) + ")"; }
      var btn = document.createElement("button");
      btn.type = "button"; btn.className = "zk-more";
      btn.addEventListener("click", function () { shown += step; apply(); });
      box.appendChild(btn); apply();
    });
  });
})();
