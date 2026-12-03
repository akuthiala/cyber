/* The Vanishing Perimeter website: back button, glossary pop-ups, search, contents drawer.
   Everything stays inside the page's own frame, so it works when embedded in Google Sites. */
(function () {
  "use strict";
  /* The back trail is kept in sessionStorage and mirrored in window.name, which survives
     page changes inside an embedded frame even where a browser blocks storage there. */
  var KEY = "vp-back", RKEY = "vp-restore", canStore = true;
  try { sessionStorage.setItem("vp-t", "1"); sessionStorage.removeItem("vp-t"); } catch (e) { canStore = false; }
  function nameState() { try { return window.name.indexOf("vp:") === 0 ? JSON.parse(window.name.slice(3)) : {}; } catch (e) { return {}; } }
  function get(k) {
    if (canStore) try { var v = sessionStorage.getItem(k); if (v !== null) return JSON.parse(v); } catch (e) {}
    var n = nameState(); return k in n ? n[k] : null;
  }
  function put(k, v) {
    if (canStore) try { if (v === null) sessionStorage.removeItem(k); else sessionStorage.setItem(k, JSON.stringify(v)); } catch (e) {}
    if (canStore && window.name !== "" && window.name.indexOf("vp:") !== 0) return; // leave a frame name set by the host page alone
    try { var n = nameState(); if (v === null) delete n[k]; else n[k] = v; window.name = "vp:" + JSON.stringify(n); } catch (e) {}
  }
  function load() { var s = get(KEY); return Array.isArray(s) ? s : []; }
  function save(s) { put(KEY, s); }
  var page = document.body.getAttribute("data-page") || "index.html";
  var short = document.body.getAttribute("data-short") || document.title;
  var bar = function () { var t = document.querySelector(".vp-top"); return t ? t.offsetHeight : 0; };

  /* ---------- where the reader is now ---------- */
  function sectionLabel() {
    var hs = document.querySelectorAll("main h2, main h1, .vp-mapmain h2, .vp-mapmain .card h3, .gloss dt");
    var y = bar() + 40, best = null;
    for (var i = 0; i < hs.length; i++) {
      var r = hs[i].getBoundingClientRect();
      if (r.height === 0) continue;
      if (r.top <= y) best = hs[i]; else break;
    }
    if (!best) return "";
    var c = best.cloneNode(true), n = c.querySelector(".num"); if (n) n.remove();
    var t = c.textContent.replace(/\s+/g, " ").trim();
    return t.length > 44 ? t.slice(0, 42) + "…" : t;
  }
  function here() {
    var sec = sectionLabel();
    return { u: page, y: Math.round(window.scrollY), l: short + (sec && sec !== short ? " · " + sec : "") };
  }
  function mark() {
    var s = load(), h = here(), top = s[s.length - 1];
    if (top && top.u === h.u && Math.abs(top.y - h.y) < 40) return;
    s.push(h); if (s.length > 30) s.shift(); save(s); render();
  }
  window.VP = { mark: mark };

  /* ---------- back button ---------- */
  var back = document.getElementById("vp-back");
  function render() {
    if (!back) return;
    var s = load();
    if (!s.length) { back.hidden = true; return; }
    back.hidden = false;
    back.firstChild.textContent = "↩ Back to " + s[s.length - 1].l;
    back.firstChild.title = "Return to where you were";
  }
  if (back) {
    back.firstChild.addEventListener("click", function () {
      var s = load(), e = s.pop(); save(s);
      if (!e) return render();
      if (e.u === page) { jump(e.y); history.replaceState(null, "", location.pathname + location.search); render(); }
      else {
        put(RKEY, e);
        location.href = e.u;
      }
    });
    back.lastChild.addEventListener("click", function () { save([]); render(); });
  }

  /* ---------- arriving: restore a position, or highlight the target ---------- */
  function flash(el) { if (!el) return; el.classList.remove("vp-flash"); void el.offsetWidth; el.classList.add("vp-flash"); setTimeout(function () { el.classList.remove("vp-flash"); }, 1900); }
  function target() {
    if (!location.hash || location.hash.length < 2) return null;
    try { return document.getElementById(decodeURIComponent(location.hash.slice(1))); } catch (e) { return null; }
  }
  function jump(y) { window.scrollTo({ top: y, left: 0, behavior: "instant" }); }
  function arrive() {
    var r = null;
    r = get(RKEY); put(RKEY, null);
    if (r && r.u === page) { jump(r.y); requestAnimationFrame(function () { jump(r.y); }); return; }
    var t = target();
    if (t) {
      var go = function () { jump(t.getBoundingClientRect().top + window.scrollY - bar() - 12); };
      go(); requestAnimationFrame(go); setTimeout(go, 120);
      var f = t.closest ? (t.closest("dt, .card, figure") || t) : t;
      flash(f);
    }
  }
  window.addEventListener("hashchange", function () { var t = target(); if (t) flash(t.closest("dt, .card, figure") || t); });
  if (document.readyState === "complete") arrive(); else window.addEventListener("load", arrive);
  render();

  /* ---------- remember the spot before any jump: text, contents, top bar, previous/next ---------- */
  document.addEventListener("click", function (ev) {
    var a = ev.target.closest && ev.target.closest("a[href]");
    if (!a || ev.defaultPrevented || ev.button !== 0 || ev.metaKey || ev.ctrlKey || ev.shiftKey) return;
    if (a.target === "_blank") return;
    if (a.classList.contains("vp-g") && touch && popFor !== a) return; // first tap only opens the pop-up
    var href = a.getAttribute("href");
    if (!href || /^(https?:|mailto:)/.test(href)) return;
    if (a.closest(".vp-back")) return;
    mark();
    closeRail();
  }, true);

  /* ---------- open in a full window ---------- */
  var full = document.querySelector(".vp-full");
  if (full) {
    full.addEventListener("click", function () { full.href = location.href; });
    if (window.top === window.self) full.style.display = "none";
  }

  /* ---------- contents drawer on small screens ---------- */
  var menu = document.querySelector(".vp-menu");
  function closeRail() { document.body.classList.remove("vp-railopen"); if (menu) menu.setAttribute("aria-expanded", "false"); }
  if (menu) menu.addEventListener("click", function () {
    var open = document.body.classList.toggle("vp-railopen");
    menu.setAttribute("aria-expanded", open ? "true" : "false");
    if (open) { var cur = document.querySelector(".rail .cur"); if (cur) cur.scrollIntoView({ block: "center" }); }
  });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape") { closeRail(); hidePop(); hideResults(); } });
  document.addEventListener("click", function (e) {
    if (document.body.classList.contains("vp-railopen") && !e.target.closest(".rail, .vp-menu")) closeRail();
  });

  /* ---------- glossary pop-ups ---------- */
  var G = window.VP_GLOSS || {}, pop = null, popFor = null, hideT = null, touch = false;
  function gid(a) { var m = (a.getAttribute("href") || "").match(/glossary\.html#(g-[\w-]+)$|^#(g-[\w-]+)$/); return m ? (m[1] || m[2]) : null; }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function hidePop() { if (pop) { pop.remove(); pop = null; popFor = null; } }
  function showPop(a) {
    var id = gid(a), g = G[id]; if (!g) return false;
    hidePop(); clearTimeout(hideT);
    pop = document.createElement("div"); pop.className = "vp-pop"; pop.setAttribute("role", "tooltip");
    pop.innerHTML = "<b>" + esc(g[0]) + "</b>" + esc(g[1]) + (page === "glossary.html" ? "" : '<br><a href="glossary.html#' + id + '">Open in the glossary →</a>');
    document.body.appendChild(pop); popFor = a;
    var r = a.getBoundingClientRect(), w = pop.offsetWidth, h = pop.offsetHeight;
    var left = Math.max(8, Math.min(window.scrollX + r.left, window.scrollX + document.documentElement.clientWidth - w - 8));
    var top = window.scrollY + r.bottom + 6;
    if (r.bottom + h + 10 > window.innerHeight && r.top - h - 6 > bar()) top = window.scrollY + r.top - h - 6;
    pop.style.left = left + "px"; pop.style.top = top + "px";
    pop.addEventListener("mouseenter", function () { clearTimeout(hideT); });
    pop.addEventListener("mouseleave", function () { hideT = setTimeout(hidePop, 250); });
    return true;
  }
  document.querySelectorAll("a[href]").forEach(function (a) {
    if (!gid(a) || !G[gid(a)]) return;
    a.classList.add("vp-g");
    a.addEventListener("mouseenter", function () { if (!touch) showPop(a); });
    a.addEventListener("mouseleave", function () { hideT = setTimeout(hidePop, 300); });
    a.addEventListener("focus", function () { if (!touch) showPop(a); });
    a.addEventListener("blur", function () { hideT = setTimeout(hidePop, 300); });
  });
  document.addEventListener("pointerdown", function (e) { touch = e.pointerType === "touch"; }, true);
  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest("a.vp-g");
    if (a && touch && popFor !== a) { e.preventDefault(); e.stopImmediatePropagation(); showPop(a); return; }
    if (pop && !e.target.closest(".vp-pop")) hidePop();
  }, true);
  window.addEventListener("resize", hidePop);

  /* ---------- search ---------- */
  var IDX = window.VP_INDEX || [], q = document.getElementById("vp-q"), res = document.getElementById("vp-results"), sel = -1;
  function hideResults() { if (res) { res.hidden = true; sel = -1; } }
  function run() {
    var v = q.value.toLowerCase().trim();
    if (v.length < 2) return hideResults();
    var words = v.split(/\s+/), out = [];
    for (var i = 0; i < IDX.length && out.length < 14; i++) {
      var t = IDX[i][0].toLowerCase(), ok = true;
      for (var j = 0; j < words.length; j++) if (t.indexOf(words[j]) < 0) { ok = false; break; }
      if (ok) out.push(IDX[i]);
    }
    out.sort(function (a, b) { return (a[0].toLowerCase().indexOf(words[0]) === 0 ? 0 : 1) - (b[0].toLowerCase().indexOf(words[0]) === 0 ? 0 : 1); });
    res.innerHTML = out.length ? out.map(function (r) { return '<a role="option" href="' + esc(r[1]) + '">' + esc(r[0]) + "<small>" + esc(r[2]) + "</small></a>"; }).join("")
      : '<div class="none">No headings, terms or map areas match. Try a shorter word.</div>';
    res.hidden = false; sel = -1;
  }
  if (q && res) {
    q.addEventListener("input", run);
    q.addEventListener("focus", run);
    q.addEventListener("keydown", function (e) {
      var items = res.querySelectorAll("a");
      if (e.key === "ArrowDown" || e.key === "ArrowUp") {
        e.preventDefault(); if (!items.length) return;
        sel = (sel + (e.key === "ArrowDown" ? 1 : -1) + items.length) % items.length;
        items.forEach(function (it, k) { it.setAttribute("aria-selected", k === sel ? "true" : "false"); });
        items[sel].scrollIntoView({ block: "nearest" });
      } else if (e.key === "Enter" && items.length) {
        e.preventDefault(); var go = items[sel >= 0 ? sel : 0]; mark(); location.href = go.getAttribute("href");
        if (go.getAttribute("href").split("#")[0] === page || go.getAttribute("href").indexOf("#") === 0) { hideResults(); q.blur(); }
      }
    });
    res.addEventListener("click", function (e) { if (e.target.closest("a")) mark(); hideResults(); });
    document.addEventListener("click", function (e) { if (!e.target.closest(".vp-search")) hideResults(); });
  }
})();
