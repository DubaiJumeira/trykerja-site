/* Kerja website: the statistics opt-out marker, the statistics tracker's loader, the link counter and
   Our promise's visitor opt-out, the mobile menu and How it works' chapter chips. Welcome's map story has its
   own script, story.js (GSAP, Welcome only).
   Get Kerja's form has its own script, apply.js; the statistics tracker is umami.js, which only
   this file adds to a page. */
(function () {
  "use strict";
  var self = document.currentScript; // this file's own tag: the tracker sits beside it in assets/

  // Website statistics (README.md, "Website statistics"; decision 5404): a page opened with #kerja-me
  // tells this browser's Umami tracker never to send anything from this site, by the localStorage flag
  // the tracker itself reads before every send ("umami.disabled"); #kerja-me-off takes the flag away.
  // It runs before the loader below, so the visit that carries the marker doesn't even load the
  // tracker. The marker then leaves the address bar.
  var optOut = function () {
    var mark = location.hash;
    if (mark !== "#kerja-me" && mark !== "#kerja-me-off") return;
    try {
      if (mark === "#kerja-me") localStorage.setItem("umami.disabled", "1");
      else localStorage.removeItem("umami.disabled");
    } catch (e) { /* storage blocked in this browser: nothing to keep */ }
    if (history.replaceState) history.replaceState(null, "", location.pathname + location.search);
  };
  optOut();
  window.addEventListener("hashchange", optOut);

  // The tracker's tag, in this one place (decisions 5402, 5405, 5421, 5431): no page carries it; the
  // loader below adds it. tools/stamp.py keeps the ?v= stamp current; tools/csp_check.py checks the
  // path, the website ID and the six attributes against its pins.
  var TRACKER = {
    src: "umami.js?v=654f12c7",
    attrs: {
      "data-website-id": "b33e8625-5183-4fd3-973d-9e1feb90f868",
      "data-host-url": "https://gateway.umami.is",
      "data-do-not-track": "true",
      "data-domains": "trykerja.com",
      "data-exclude-search": "true",
      "data-exclude-hash": "true"
    }
  };

  // [tracker-loader] Fail closed (decision 5431, the auditor's fix B): Umami is loaded only where the
  // visitor's choice can be kept. The tracker is added only if this browser's localStorage can be
  // written, read back and cleared (a test key, removed at once), and the visitor hasn't opted out
  // (umami.disabled not set; the #kerja-me marker is handled above, first). If any step throws or
  // reads back wrong, nothing is loaded and nothing is counted; without JavaScript, or if this file
  // fails, nothing is loaded either. tools/csp_check.py pins this block's SHA-256: change it on
  // purpose only, test it, then update LOADER_SHA256 there.
  var FLAG = "umami.disabled";
  var writableStorage = function () {
    try {
      var s = window.localStorage, probe = "kerja.storage-check";
      s.setItem(probe, "1");
      var back = s.getItem(probe);
      s.removeItem(probe);
      return back === "1" && s.getItem(probe) === null ? s : null;
    } catch (e) { return null; }
  };
  (function () {
    var s = writableStorage(), counted = false;
    try { counted = !!s && s.getItem(FLAG) === null; } catch (e) { counted = false; }
    if (!counted || !self || !self.src) return;
    try {
      var tag = document.createElement("script");
      tag.src = new URL(TRACKER.src, self.src).href;
      tag.defer = true;
      // Own keys only: nothing added to Object.prototype can reach the tag (decision 5440).
      Object.keys(TRACKER.attrs).forEach(function (k) { tag.setAttribute(k, TRACKER.attrs[k]); });
      document.head.appendChild(tag);
    } catch (e) { /* not loaded: nothing is counted */ }
  })();
  // [/tracker-loader]

  // Counting a tap on a link (decisions 5403, 5409): a link with data-count="<event>" (and data-count-at,
  // data-count-lang) is counted with umami.track(), which starts its request at once, with fetch's
  // keepalive, so it can finish after the page has gone (Umami 3.4.1, src/tracker/index.ts:384-399).
  // This never calls preventDefault and waits for nothing: the link opens at once, and a count that
  // doesn't make it is lost rather than the tap delayed. Links never carry Umami's own data-umami-event,
  // which holds a link until Umami has answered (index.ts:349-365); the menu button keeps it, as Umami
  // doesn't hold a button (index.ts:370). Without the tracker (blocked, Do Not Track, #kerja-me), nothing.
  document.addEventListener("click", function (e) {
    var el = e.target && e.target.closest ? e.target.closest("[data-count]") : null;
    var umami = window.umami;
    if (!el || !umami || typeof umami.track !== "function") return;
    var data = {}, any = false;
    for (var i = 0; i < el.attributes.length; i++) {
      var a = el.attributes[i];
      if (a.name.indexOf("data-count-") === 0) { data[a.name.slice(11)] = a.value; any = true; }
    }
    try {
      var sent = any ? umami.track(el.getAttribute("data-count"), data) : umami.track(el.getAttribute("data-count"));
      if (sent && typeof sent.then === "function") sent.then(null, function () {});
    } catch (err) { /* a count never stops a tap */ }
  }, true);

  // The visitors' own opt-out, on Our promise (decision 5412; the auditor's words are in
  // kerja-artifacts/promise-text.md). "Don’t count my visits" sets the same flag as #kerja-me
  // (localStorage "umami.disabled", read by the tracker before every send); "Count them again" removes
  // it, as #kerja-me-off does. The line swaps only once the flag has been saved and read back, and the
  // page opens on the line that matches the flag. Where storage can't be written and read (the same
  // test as the loader's, so nothing is counted there either), the buttons stay hidden and the first
  // sentence shows alone, as without JavaScript: a tap couldn't keep the choice. The
  // buttons, and every element around them, carry no data-count or data-umami-event (csp_check.py
  // fails if one does), so a tap sends nothing; it writes nothing but the flag.
  var line = document.querySelector("[data-optout-line]");
  var stopBtn = line && line.querySelector('[data-optout="stop"]');
  var countBtn = line && line.querySelector('[data-optout="count"]');
  if (stopBtn && countBtn) {
    var onText = document.getElementById(stopBtn.getAttribute("aria-describedby"));
    var offText = document.getElementById(countBtn.getAttribute("aria-describedby"));
    var show = function (off, focus) {
      onText.hidden = stopBtn.hidden = off;
      offText.hidden = countBtn.hidden = !off;
      if (focus) (off ? countBtn : stopBtn).focus();
    };
    var render = function () {
      var s = writableStorage();
      if (s) show(!!s.getItem(FLAG), false);
    };
    var choose = function (off) {
      var s = writableStorage(), saved = false;
      try {
        if (s) {
          if (off) s.setItem(FLAG, "1");
          else s.removeItem(FLAG);
          saved = off ? s.getItem(FLAG) === "1" : s.getItem(FLAG) === null;
        }
      } catch (e) { saved = false; }
      if (saved) { show(off, true); return; }
      // Not saved: no button can work here, so none stays; the first sentence shows alone.
      stopBtn.hidden = countBtn.hidden = offText.hidden = true;
      onText.hidden = false;
    };
    stopBtn.addEventListener("click", function () { choose(true); });
    countBtn.addEventListener("click", function () { choose(false); });
    render();
    window.addEventListener("hashchange", render);
  }

  // Menu: <button class="menu-btn" aria-controls="menu" aria-expanded="false"> opens <dialog id="menu">.
  var btn = document.querySelector(".menu-btn");
  var menu = document.getElementById("menu");
  if (btn && menu && typeof menu.showModal === "function") {
    btn.addEventListener("click", function () {
      menu.showModal();
      btn.setAttribute("aria-expanded", "true");
    });
    menu.addEventListener("close", function () {
      btn.setAttribute("aria-expanded", "false");
      btn.focus();
    });
    var close = menu.querySelector(".menu-close");
    if (close) close.addEventListener("click", function () { menu.close(); });
    // A tap on the scrim (outside the sheet) closes it too.
    menu.addEventListener("click", function (e) { if (e.target === menu) menu.close(); });
    // From 1080 px the menu and its button are hidden (site.css). A menu left open as the window grows (a
    // tablet turned) would keep the page inert with nothing to close it, so it closes itself.
    var wide = window.matchMedia ? window.matchMedia("(min-width: 1080px)") : null;
    var shut = function () { if (wide && wide.matches && menu.open) menu.close(); };
    if (wide && wide.addEventListener) wide.addEventListener("change", shut);
    else if (wide && wide.addListener) wide.addListener(shut);
  }

  // The header's clock (YH Digital's design): the time in Canggu now, Bali time (Asia/Makassar, UTC+8). It shows
  // only once the script has set it, so a page never shows a wrong time; its room is kept from the start, so
  // nothing in the bar moves when it appears. No dot, no "live" sign.
  var clocks = document.querySelectorAll(".bali-t");
  if (clocks.length && window.Intl && Intl.DateTimeFormat) {
    var fmt;
    try { fmt = new Intl.DateTimeFormat("en-GB", { timeZone: "Asia/Makassar", hour: "numeric", minute: "2-digit", hourCycle: "h23" }); } catch (e) { fmt = null; }
    var tick = function () {
      var t = fmt.format(new Date());
      Array.prototype.forEach.call(clocks, function (c) { c.textContent = t; c.parentNode.classList.add("is-set"); });
    };
    if (fmt) { tick(); window.setInterval(tick, 20000); }
  }

  // How it works: the chip of the chapter in view gets the heavier ink outline (never lemon: the chips are
  // links, decision 5201 item 5), as a tapped chip does. A class on the chip, aria-current="location" for
  // screen readers; no scroll handler (IntersectionObserver). Without it, the CSS's own :target rule shows
  // the tapped chapter, as before.
  var chips = document.querySelectorAll(".chips a[href^='#']");
  if (chips.length && "IntersectionObserver" in window) {
    var byId = {};
    var chapters = [];
    Array.prototype.forEach.call(chips, function (chip) {
      var id = chip.getAttribute("href").slice(1);
      var chapter = document.getElementById(id);
      if (chapter) { byId[id] = chip; chapters.push(chapter); }
    });
    var show = function (id) {
      Array.prototype.forEach.call(chips, function (chip) {
        var here = byId[id] === chip;
        chip.classList.toggle("is-here", here);
        if (here) chip.setAttribute("aria-current", "location");
        else chip.removeAttribute("aria-current");
      });
    };
    document.documentElement.classList.add("chips-live");
    var seen = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) { if (e.isIntersecting) show(e.target.id); });
    }, { rootMargin: "-30% 0px -60% 0px" });
    chapters.forEach(function (c) { seen.observe(c); });
    if (chapters.length) show(chapters[0].id);
  }
})();
