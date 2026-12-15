/*
 * Zakovat: brauzerning qora <select> oynasi o'rniga zamonaviy, shaffof ro'yxat.
 * Asl <select> sahifada yashirin qoladi: qiymat, forma yuborish va boshqa skriptlar shu bilan ishlaydi.
 * Ko'rinadigan qism — tugma va ochiladigan oq kartochka (Tailwind klasslari bilan).
 */
(function () {
  "use strict";

  var CHEVRON = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" class="h-4 w-4 shrink-0 text-slate-400 transition-transform duration-200"><path d="m6 9 6 6 6-6"/></svg>';
  var CHECK = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" class="h-4 w-4 shrink-0 text-slate-900"><path d="m5 12 5 5 9-10"/></svg>';
  var openWrap = null;

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  function optionText(opt) {
    var text = (opt.text || "").trim();
    if (opt.value === "" && /^-+$/.test(text)) return "Tanlang…";
    return text;
  }

  function selectedText(sel) {
    var opt = sel.options[sel.selectedIndex];
    return opt && sel.value !== "" ? optionText(opt) : "";
  }

  function renderList(sel, wrap, filter) {
    var list = wrap.querySelector(".zk-dd-list");
    var q = (filter || "").trim().toLowerCase();
    var current = sel.value;
    var html = [];

    function addOption(opt) {
      if (opt.hidden) return;
      var text = optionText(opt);
      if (q && text.toLowerCase().indexOf(q) === -1) return;
      var isCurrent = opt.value === current;
      var cls = "zk-dd-opt flex w-full items-center justify-between gap-3 rounded-xl px-3 py-2.5 text-left text-sm transition ";
      cls += opt.disabled ? "cursor-not-allowed opacity-40 " : "cursor-pointer hover:bg-slate-100 ";
      cls += isCurrent ? "bg-slate-100 font-semibold text-slate-900" : "text-slate-800";
      html.push('<button type="button" data-value="' + esc(opt.value) + '"' + (opt.disabled ? " disabled" : "") +
        ' class="' + cls + '"><span class="min-w-0 truncate">' + esc(text) + '</span>' + (isCurrent ? CHECK : "") + "</button>");
    }

    Array.prototype.forEach.call(sel.children, function (child) {
      if (child.tagName === "OPTGROUP") {
        html.push('<div class="px-3 pb-1 pt-3 text-xs font-medium text-slate-400">' + esc(child.label) + "</div>");
        Array.prototype.forEach.call(child.children, addOption);
      } else if (child.tagName === "OPTION") {
        addOption(child);
      }
    });

    list.innerHTML = html.length ? html.join("") : '<div class="px-3 py-4 text-center text-sm text-slate-400">Ma\'lumot yo\'q</div>';
  }

  function build(sel) {
    if (sel.dataset.zkReady || sel.multiple || sel.size > 1) return;
    sel.dataset.zkReady = "1";

    var wrap = document.createElement("div");
    wrap.className = "zk-dd relative";
    sel.parentNode.insertBefore(wrap, sel);
    wrap.appendChild(sel);
    sel.classList.add("zk-native");
    sel.tabIndex = -1;
    sel.setAttribute("aria-hidden", "true");
    if (sel.required) {
      // Yashirin maydonda brauzer tekshiruvi ishlamasligi uchun; buning o'rniga pastda tekshiramiz
      sel.dataset.zkRequired = "1";
      sel.required = false;
    }

    var btn = document.createElement("button");
    btn.type = "button";
    btn.id = (sel.id || "zk-" + Math.random().toString(36).slice(2)) + "_btn";
    btn.className = "zk-dd-btn flex w-full items-center justify-between gap-3 rounded-xl border border-slate-500 bg-white px-4 py-2.5 text-left text-base text-slate-900 transition";
    btn.setAttribute("aria-haspopup", "listbox");
    btn.innerHTML = '<span class="zk-dd-label min-w-0 truncate"></span>' + CHEVRON;

    var panel = document.createElement("div");
    panel.className = "zk-dd-panel absolute left-0 right-0 z-50 mt-2 hidden overflow-hidden rounded-xl bg-white shadow-lg";
    panel.innerHTML =
      '<div class="zk-dd-search-wrap hidden border-b border-slate-100 p-2">' +
        '<input type="search" placeholder="Qidirish…" class="zk-dd-search w-full rounded-xl bg-slate-50 px-3 py-2 text-sm ">' +
      "</div>" +
      '<div class="zk-dd-list max-h-72 overflow-y-auto p-1.5"></div>';

    wrap.appendChild(btn);
    wrap.appendChild(panel);

    var searchWrap = panel.querySelector(".zk-dd-search-wrap");
    var search = panel.querySelector(".zk-dd-search");
    if (sel.options.length > 7) searchWrap.classList.remove("hidden");

    // Eski <label for="..."> bosilganda yangi tugma ochilsin
    if (sel.id) {
      var label = document.querySelector('label[for="' + sel.id + '"]');
      if (label) label.setAttribute("for", btn.id);
    }

    function updateLabel() {
      var span = btn.querySelector(".zk-dd-label");
      var text = selectedText(sel);
      span.textContent = text || "Tanlang…";
      span.classList.toggle("text-slate-400", !text);
    }

    function refresh() {
      renderList(sel, wrap, search.value);
      updateLabel();
    }

    function open() {
      if (openWrap && openWrap !== wrap) close(openWrap);
      openWrap = wrap;
      wrap.style.zIndex = "50";
      panel.classList.remove("hidden");
      btn.querySelector("svg").classList.add("rotate-180");
      search.value = "";
      refresh();
      if (!searchWrap.classList.contains("hidden")) search.focus();
    }

    function close(w) {
      var target = w || wrap;
      var p = target.querySelector(".zk-dd-panel");
      var b = target.querySelector(".zk-dd-btn");
      p.classList.add("hidden");
      b.querySelector("svg").classList.remove("rotate-180");
      target.style.zIndex = "";
      if (openWrap === target) openWrap = null;
    }

    btn.addEventListener("click", function () {
      if (panel.classList.contains("hidden")) open(); else close();
    });

    panel.querySelector(".zk-dd-list").addEventListener("click", function (e) {
      var item = e.target.closest("button[data-value]");
      if (!item || item.disabled) return;
      sel.value = item.getAttribute("data-value");
      sel.dispatchEvent(new Event("change", { bubbles: true }));
      updateLabel();
      close();
      btn.focus();
    });

    search.addEventListener("input", function () { renderList(sel, wrap, search.value); });
    search.addEventListener("keydown", function (e) { if (e.key === "Escape") { close(); btn.focus(); } });
    btn.addEventListener("keydown", function (e) { if (e.key === "Escape") close(); });

    // Skriptlar optionlarni o'zgartirganda (masalan, fan filtri) ro'yxat yangilansin
    new MutationObserver(function () {
      refresh();
    }).observe(sel, { childList: true, subtree: true, attributes: true, attributeFilter: ["disabled", "hidden", "selected"] });

    sel.addEventListener("change", function () {
      updateLabel();
      if (!panel.classList.contains("hidden")) refresh();
    });

    updateLabel();
  }

  // Ochiq ro'yxatdan tashqariga bosilsa, yopiladi
  document.addEventListener("click", function (e) {
    if (openWrap && !openWrap.contains(e.target)) close(openWrap);
  });
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && openWrap) close(openWrap);
  });
  function close(w) {
    var p = w.querySelector(".zk-dd-panel");
    var b = w.querySelector(".zk-dd-btn");
    if (p) p.classList.add("hidden");
    if (b) b.querySelector("svg").classList.remove("rotate-180");
    w.style.zIndex = "";
    openWrap = null;
  }

  // Majburiy tanlov: yashirin select bo'sh bo'lsa, forma yuborilmaydi va tugma qizil bo'ladi
  document.addEventListener("submit", function (e) {
    var form = e.target;
    var ok = true;
    form.querySelectorAll("select[data-zk-required]").forEach(function (sel) {
      var btn = sel.parentNode.querySelector(".zk-dd-btn");
      var empty = sel.value === "";
      if (btn) btn.classList.toggle("ring-2", empty);
      if (btn) btn.classList.toggle("ring-rose-400", empty);
      if (empty) ok = false;
    });
    if (!ok) e.preventDefault();
  }, true);

  function init() {
    document.querySelectorAll("select").forEach(build);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
