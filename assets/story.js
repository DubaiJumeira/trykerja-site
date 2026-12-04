/* Kerja website: Welcome's map story (the rework's A3). GSAP 3.15.1 and its ScrollTrigger, our own copies in
   assets/vendor/, loaded by Welcome alone (EN and ID). Each of the story's lines drives its part of the map as
   it scrolls through a band of the screen: the part follows the scroll both ways (scrub) and never moves on
   its own. Only transform and opacity change. The map is held still by CSS (position: sticky), never pinned by
   the script, so nothing here moves the layout. With reduced motion nothing runs (gsap.matchMedia), and
   without this file every part simply shows, as the page has it. No words live here: the page holds them. */
(function () {
  "use strict";
  var gsap = window.gsap;
  var ScrollTrigger = window.ScrollTrigger;
  var story = document.querySelector(".story");
  if (!story || !gsap || !ScrollTrigger || !window.matchMedia) return;

  var steps = story.querySelectorAll(".story-step");
  var pins = story.querySelectorAll(".pin");
  var card = story.querySelector(".story-card");
  var fill = story.querySelector(".sc-fill");
  var chat = story.querySelector(".story-chat");
  var sent = story.querySelector(".cs-sent");
  var delivered = story.querySelector(".cs-delivered");
  if (steps.length < 4 || !pins.length || !card || !fill || !chat || !sent || !delivered) return;

  gsap.registerPlugin(ScrollTrigger);
  // A phone's address bar showing or hiding doesn't re-measure the page.
  ScrollTrigger.config({ ignoreMobileResize: true });

  var mm = gsap.matchMedia();
  mm.add({
    computer: "(min-width: 1024px) and (prefers-reduced-motion: no-preference)",
    phone: "(max-width: 1023px) and (prefers-reduced-motion: no-preference)"
  }, function (context) {
    var on = context.conditions;
    if (!on.computer && !on.phone) return;
    // The band a line crosses: around the screen's middle on a computer; on a phone, the lower part of the
    // screen, under the held map, where the lines are read.
    var band = function (step) {
      return on.computer
        ? { trigger: step, start: "top 72%", end: "top 46%", scrub: 0.5 }
        : { trigger: step, start: "top 96%", end: "top 70%", scrub: 0.5 };
    };

    // 1. Each morning, people check in at a café: the pins grow from their tips, one after another.
    gsap.fromTo(pins,
      { autoAlpha: 0, y: 10, scale: 0.94 },
      { autoAlpha: 1, y: 0, scale: 1, ease: "none", stagger: 0.2, scrollTrigger: band(steps[0]) });

    // 2. Host a session: the card comes up.
    gsap.fromTo(card,
      { autoAlpha: 0, y: 24 },
      { autoAlpha: 1, y: 0, ease: "none", scrollTrigger: band(steps[1]) });

    // 3. Quiet time first, then a break at 10:30: the lagoon track fills from 9:00 towards 12:00.
    gsap.fromTo(fill, { scaleX: 0 }, { scaleX: 1, ease: "none", scrollTrigger: band(steps[2]) });

    // 4. Say hi: the chat comes in, "Sent", then "Delivered". Never "Read", never typing dots.
    gsap.timeline({ scrollTrigger: band(steps[3]) })
      .fromTo(chat, { autoAlpha: 0, x: 24 }, { autoAlpha: 1, x: 0, ease: "none", duration: 1 })
      .fromTo(sent, { opacity: 1 }, { opacity: 0, ease: "none", duration: 0.4 }, "+=0.3")
      .fromTo(delivered, { opacity: 0 }, { opacity: 1, ease: "none", duration: 0.4 }, "<");
  });
})();

/* Direction A (site-bold-a, a proposal): the lemon band's run of session kinds follows the scroll (scrub) and
   never moves on its own; with reduced motion it stands still. Transform only. */
(function () {
  "use strict";
  var gsap = window.gsap;
  var ScrollTrigger = window.ScrollTrigger;
  var band = document.querySelector(".band");
  var track = band && band.querySelector(".band-track");
  if (!track || !gsap || !ScrollTrigger || !window.matchMedia) return;
  gsap.registerPlugin(ScrollTrigger);
  gsap.matchMedia().add("(prefers-reduced-motion: no-preference)", function () {
    gsap.fromTo(track, { xPercent: 0 }, { xPercent: -50, ease: "none",
      scrollTrigger: { trigger: band, start: "top bottom", end: "bottom top", scrub: 0.5 } });
  });
})();
