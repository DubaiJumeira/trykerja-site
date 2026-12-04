/* Kerja website: Welcome's script, from YH Digital's design (December 2026) with the fixes. Plain JavaScript,
   no library (lighter than GSAP for what it does). Four parts:
   1. the map: a sample session's morning plays as classes on the scene (a seat fills, quiet time, the table is
      full, the coffee break, check out and the note), only while the map is on screen, with a pause control,
      and never with reduced motion (the page then shows the morning's end, as it does without this file);
   2. the run of who Kerja is for: it moves with the scroll, never on its own;
   3. a morning on Kerja: the scroll sets the clock, the words, the plan and the app screen (8:40 to 12:00);
   4. the "No …" list: each line is struck as it comes into view.
   Only classes, text and transforms change; no words live here (the page holds them, in data-* attributes and
   in the elements themselves). */
(function () {
  "use strict";
  var motion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: no-preference)").matches;

  // 1. The map.
  var scene = document.getElementById("scene");
  var ctl = document.querySelector(".scene-ctl");
  if (scene && ctl && motion && "IntersectionObserver" in window) {
    var chipT = scene.querySelector(".chip-t"), chipL = scene.querySelector(".chip-l");
    var plan = scene.querySelectorAll(".sess-plan span");
    var startT = chipT.textContent, startL = chipL.textContent;
    var arrive = scene.querySelector(".clock-chip").getAttribute("data-arrive");
    var label = function (i) { return plan[i] ? plan[i].lastChild.textContent : ""; };
    var time = function (i) { return plan[i] ? plan[i].firstChild.textContent : ""; };
    // The steps: the classes each adds, the clock's time and words (the app's own labels, from the page).
    var steps = [
      { add: [], t: "8:55", l: arrive, wait: 1600 },
      { add: ["s1"], t: "8:58", l: null, wait: 1700 },
      { add: ["s2"], t: time(0), l: label(0), wait: 2200 },
      { add: ["s3"], t: "9:04", l: null, wait: 1900 },
      { add: ["s4"], t: time(1), l: label(1), wait: 2600 },
      { add: ["s5"], t: time(2), l: label(2), wait: 4600 }
    ];
    var i = 0, timer = 0, paused = false, onScreen = false;
    var setChip = function (s) {
      chipT.textContent = s.t;
      if (s.l) chipL.textContent = s.l;
    };
    var reset = function () {
      scene.classList.remove("s1", "s2", "s3", "s4", "s5");
    };
    var run = function () {
      var s = steps[i];
      if (i === 0) reset();
      s.add.forEach(function (c) { scene.classList.add(c); });
      setChip(s);
      i = (i + 1) % steps.length;
      timer = window.setTimeout(run, s.wait);
    };
    var stop = function () { window.clearTimeout(timer); timer = 0; };
    var start = function () { stop(); if (!paused && onScreen) { i = 0; timer = window.setTimeout(run, 400); } };
    // The end state (as without this file) whenever it isn't playing.
    var rest = function () {
      stop();
      scene.classList.add("s1", "s2", "s3", "s4", "s5");
      chipT.textContent = startT; chipL.textContent = startL;
    };
    scene.classList.add("play");
    scene.parentNode.classList.add("can-play");
    reset();
    setChip(steps[0]);
    new IntersectionObserver(function (entries) {
      onScreen = entries[0].isIntersecting;
      if (onScreen) start(); else stop();
    }).observe(scene);
    var words = ctl.querySelector("span");
    ctl.addEventListener("click", function () {
      paused = !paused;
      ctl.setAttribute("aria-pressed", paused ? "true" : "false");
      words.textContent = ctl.getAttribute(paused ? "data-play" : "data-pause");
      ctl.classList.toggle("is-paused", paused);
      if (paused) rest(); else start();
    });
  }

  // 2. The run: its band moves with the scroll (a quarter of the distance scrolled), never on its own.
  var track = document.querySelector(".run-track");
  if (track && motion) {
    var band = track.parentNode, ticking = false;
    var move = function () {
      ticking = false;
      var r = band.getBoundingClientRect();
      if (r.bottom < -200 || r.top > window.innerHeight + 200) return;
      var x = (window.innerHeight - r.top) * -0.35;
      track.style.transform = "translate3d(" + x.toFixed(1) + "px, 0, 0)";
    };
    window.addEventListener("scroll", function () { if (!ticking) { ticking = true; window.requestAnimationFrame(move); } }, { passive: true });
    move();
  }

  // 3. A morning on Kerja: the section is a tall stage; the scroll's place in it picks the moment.
  var morning = document.getElementById("morning");
  if (morning) {
    var texts = morning.querySelectorAll(".m-text");
    var rail = morning.querySelectorAll(".m-rail a");
    var planItems = morning.querySelectorAll(".m-plan li");
    var mTime = morning.querySelector(".m-time"), mLabel = morning.querySelector(".m-label");
    var shot = morning.querySelector(".m-shot");
    var n = texts.length, cur = -1, busy = false;
    morning.classList.add("live");
    var setStep = function (k) {
      if (k === cur) return;
      cur = k;
      mTime.textContent = texts[k].getAttribute("data-time");
      mLabel.textContent = texts[k].getAttribute("data-label");
      for (var j = 0; j < n; j++) {
        texts[j].classList.toggle("on", j === k);
        if (planItems[j]) planItems[j].classList.toggle("on", j === k);
        if (j === k) rail[j].setAttribute("aria-current", "step");
        else rail[j].removeAttribute("aria-current");
      }
      // The real app screens: the table chat at the coffee break, the chat with Nico at check out.
      morning.classList.toggle("with-phone", k >= 3);
      shot.classList.toggle("hi", k >= 4);
    };
    var update = function () {
      busy = false;
      var r = morning.getBoundingClientRect();
      var total = morning.offsetHeight - window.innerHeight;
      var p = total > 0 ? Math.min(1, Math.max(0, -r.top / total)) : 0;
      for (var j = 0; j < n; j++) rail[j].style.setProperty("--f", Math.min(1, Math.max(0, p * n - j)).toFixed(3));
      setStep(Math.min(n - 1, Math.floor(p * n)));
    };
    window.addEventListener("scroll", function () { if (!busy) { busy = true; window.requestAnimationFrame(update); } }, { passive: true });
    window.addEventListener("resize", update);
    update();
  }

  // 4. The "No …" list: struck as each line comes into view (with reduced motion, struck from the start).
  var manifesto = document.querySelector(".manifesto");
  if (manifesto && motion && "IntersectionObserver" in window) {
    manifesto.classList.add("live");
    var lines = manifesto.querySelectorAll(".nolist li");
    var seen = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (!e.isIntersecting) return;
        e.target.classList.add("in");
        seen.unobserve(e.target);
      });
    }, { rootMargin: "0px 0px -25% 0px", threshold: 1 });
    Array.prototype.forEach.call(lines, function (li) { seen.observe(li); });
  }
})();
