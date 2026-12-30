(() => {
  "use strict";

  const data = window.SITE;
  const DIR = "assets/room";
  const IMAGE_TYPES = ["jpg", "png", "webp", "jpeg"];
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  const $ = (id) => document.getElementById(id);
  const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
  const smooth = (t) => t * t * (3 - 2 * t);
  const make = (tag, className, text) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  };

  /* ================= Pictures ================= */

  // A picture may be saved as .jpg, .png or .webp: try each in turn.
  function find(name) {
    return new Promise((resolve) => {
      const attempt = (n) => {
        if (n >= IMAGE_TYPES.length) return resolve(null);
        const img = new Image();
        img.onload = () => resolve(img);
        img.onerror = () => attempt(n + 1);
        img.src = `${DIR}/${name}.${IMAGE_TYPES[n]}`;
      };
      attempt(0);
    });
  }

  // Show a picture as an element's background. Until the file exists, the
  // element says which file it is waiting for.
  function picture(el, name) {
    el.classList.add("pic");
    find(name).then((img) => {
      if (img) {
        el.style.backgroundImage = `url("${img.src}")`;
      } else {
        el.classList.add("is-empty");
        el.dataset.file = `${name}.jpg`;
      }
    });
  }

  // Pictures further down the page rise into view once, when they are reached.
  const seen = "IntersectionObserver" in window && !reducedMotion
    ? new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        entry.target.classList.add("is-in");
        seen.unobserve(entry.target);
      });
    }, { threshold: 0.2 })
    : null;

  // A picture inside a frame. The frame stays where it is and is what the
  // page watches for; the picture inside it rises into view.
  function framed(name, className) {
    const frame = make("div", className ? `unveil ${className}` : "unveil");
    const pic = make("div");
    picture(pic, name);
    frame.append(pic);
    if (seen) seen.observe(frame);
    else frame.classList.add("is-in");
    return frame;
  }

  /* ================= Words from config.js ================= */

  document.title = data.title;
  $("fSizeLabel").textContent = data.visit.sizeLabel;

  $("aboutTitle").textContent = data.about.title;
  $("aboutText").textContent = data.about.text;
  $("aboutPic").replaceWith(framed(data.about.picture, "about-pic"));
  data.about.sheet.forEach(([label, value]) => {
    const row = make("div");
    row.append(make("dt", "", label), make("dd", "", value));
    $("sheet").append(row);
  });

  $("bandTitle").textContent = data.band.title;
  $("bandText").textContent = data.band.text;

  $("materialsTitle").textContent = data.materialsTitle;
  data.materials.forEach((m) => {
    const li = make("li");
    li.append(framed(m.file), make("h3", "", m.name), make("p", "", m.text));
    $("materialsList").append(li);
  });

  $("stepsTitle").textContent = data.stepsTitle;
  data.steps.forEach((s, i) => {
    const li = make("li");
    li.append(make("span", "step-num", String(i + 1)), make("h3", "", s.title), make("p", "step-time", s.time), make("p", "", s.text));
    $("stepsList").append(li);
  });

  $("workTitle").textContent = data.workTitle;
  // Recent work is optional: the section (and its link in the header)
  // only appears once at least one of its pictures is in the folder.
  data.work.forEach((w, i) => {
    find(w.file).then((img) => {
      if (!img) return;
      const li = make("li");
      li.style.order = i;
      li.append(framed(w.file), make("h3", "", w.name), make("p", "", w.text));
      $("workList").append(li);
      $("work").hidden = false;
    });
  });

  /* ----- Service lists: hover, focus or click a name and its picture slides in ----- */
  const hovers = window.matchMedia("(hover: hover) and (pointer: fine)").matches;
  ["residential", "commercial"].forEach((key) => {
    const list = $(`${key}List`);
    const stage = $(`${key}Stage`);
    const rows = data[key].map((s, i) => {
      const li = make("li");
      const button = make("button", "", s.name);
      button.type = "button";
      const body = make("div", "svc-body");
      const inner = make("div");
      const small = make("img");
      small.src = `${DIR}/${s.picture}.jpg`;
      small.alt = "";
      small.loading = "lazy";
      inner.append(small, make("p", "", s.text));
      body.append(inner);
      li.append(button, body);
      list.append(li);
      const big = make("img");
      big.src = `${DIR}/${s.picture}.jpg`;
      big.alt = s.name;
      stage.append(big);
      return { li, button, big };
    });
    let on = -1;
    let order = 1;
    function pick(i) {
      if (i === on) return;
      on = i;
      rows.forEach((r, k) => {
        r.li.classList.toggle("is-on", k === i);
        r.button.setAttribute("aria-expanded", String(k === i));
      });
      const big = rows[i].big;
      big.classList.remove("is-on");
      void big.offsetWidth;
      order += 1;
      big.style.zIndex = order;
      big.classList.add("is-on");
    }
    rows.forEach((r, i) => {
      r.button.addEventListener("click", () => pick(i));
      r.button.addEventListener("focus", () => pick(i));
      if (hovers) r.button.addEventListener("pointerenter", () => pick(i));
    });
    pick(0);
  });

  data.venues.forEach((v) => {
    const li = make("li");
    li.append(framed(v.picture), make("h3", "", v.name), make("p", "", v.text));
    $("venueList").append(li);
  });

  [["Residential", data.residential], ["Commercial", data.commercial], ["Also", [{ name: "Modern shutters" }]]].forEach(([label, items]) => {
    const group = make("optgroup");
    group.label = label;
    items.forEach((s) => group.append(make("option", "", s.name)));
    $("fSize").append(group);
  });

  $("visitTitle").textContent = data.visit.title;
  $("visitText").textContent = data.visit.text;
  [["visitPhone", data.phone, "tel:", "Your phone number"], ["visitEmail", data.email, "mailto:", "Your email address"]].forEach(([id, value, scheme, empty]) => {
    $(id).textContent = value || empty;
    $(id).hidden = !value;
    if (value) $(id).href = scheme + value.replace(/ /g, "");
  });

  /* ================= The opening: the room coming together ================= */

  const stages = data.stages;
  const LAST = stages.length - 1;
  const STRETCH = 1;     // screens of scrolling per stage; matches .build in styles.css
  const HOLD = 0.18;     // share of each stretch, at both ends, where the picture rests
  const GLIDE_MS = 130;  // how quickly the picture catches up with the scroll position

  const build = $("top");
  const bar = $("bar");
  const canvas = $("film");
  const ctx = canvas.getContext("2d");
  // The next stage is drawn here first, then laid over the current one.
  const layer = document.createElement("canvas");
  const layerCtx = layer.getContext("2d");
  build.style.setProperty("--n", stages.length);

  // Colours shown in place of pictures that are not in the folder yet.
  const TINTS = data.tints || ["#8d8a84", "#6f6a62", "#57524b", "#45403a", "#35312c", "#272420"];
  const frames = stages.map(() => null);
  let ready = 0;
  stages.forEach((stage, i) => {
    find(stage.file).then((img) => {
      frames[i] = img;
      ready += 1;
      drawn = -1;
      requestFrame();
    });
  });

  function paint(c, i, W, H) {
    const img = frames[i];
    if (img) {
      cover(c, img, W, H);
      return;
    }
    c.fillStyle = TINTS[i % TINTS.length];
    c.fillRect(0, 0, W, H);
    if (ready < stages.length) return; // still looking for the files
    c.fillStyle = "rgba(255, 255, 255, 0.78)";
    c.textAlign = "center";
    c.font = `${Math.round(Math.max(W / 46, 15))}px system-ui, sans-serif`;
    c.fillText(`Add ${stages[i].file}.jpg to ${DIR}`, W / 2, H * 0.3);
  }

  /* ----- The build film (optional) ----- */

  // If assets/film/manifest.json exists, the opening plays those frames as
  // you scroll: a film of the room being built. Without it, the
  // stage pictures are used instead, each rising over the one before.
  const FILM = "assets/film/";
  let film = null; // array of frames (empty slots until each has loaded)

  function startFilm(count) {
    film = new Array(count);
    // Fetch a thin spread of frames first so every part of the film has
    // something to show, then fill in the rest.
    const order = [];
    for (const stride of [16, 8, 4, 2, 1]) {
      for (let i = 0; i < count; i += stride) if (!order.includes(i)) order.push(i);
    }
    let next = 0;
    const pump = () => {
      if (next >= order.length) return;
      const i = order[next++];
      const img = new Image();
      img.onload = () => {
        film[i] = img;
        drawn = -1;
        requestFrame();
        pump();
      };
      img.onerror = pump;
      img.src = `${FILM}f-${String(i + 1).padStart(4, "0")}.jpg`;
    };
    for (let k = 0; k < 6; k++) pump();
  }

  fetch(`${FILM}manifest.json`)
    .then((res) => (res.ok ? res.json() : null))
    .then((manifest) => {
      if (manifest && manifest.count > 1) startFilm(manifest.count);
    })
    .catch(() => {});

  // How far through the film a scroll position is. Each stage says which frame
  // it rests on ("rest" in config.js). The film rests briefly on each stage,
  // then runs evenly to the next.
  function filmFraction(position) {
    const from = Math.min(Math.floor(position), LAST - 1);
    const at = (i) => (stages[i].rest ? (stages[i].rest - 1) / (film.length - 1) : i / LAST);
    const a = at(from);
    const b = at(from + 1);
    const rest = 0.1;
    return a + (b - a) * clamp((position - from - rest) / (1 - 2 * rest), 0, 1);
  }

  // The loaded frame closest to index `want` (the film may still be arriving).
  function nearestFrame(want) {
    for (let d = 0; d < film.length; d++) {
      if (film[want - d]) return film[want - d];
      if (film[want + d]) return film[want + d];
    }
    return null;
  }

  function cover(c, img, W, H) {
    const scale = Math.max(W / img.naturalWidth, H / img.naturalHeight);
    const w = img.naturalWidth * scale;
    const h = img.naturalHeight * scale;
    c.drawImage(img, (W - w) / 2, (H - h) / 2, w, h);
  }

  // Scroll positions usually fall between two frames. Blending the two makes
  // slow scrolling smooth. Returns false if no frame has loaded yet.
  function drawFilmFrames(position, W, H) {
    const exact = filmFraction(position) * (film.length - 1);
    const index = Math.floor(exact);
    const base = nearestFrame(index);
    if (!base) return false;
    cover(ctx, base, W, H);
    const next = film[index] === base ? film[index + 1] : null;
    if (next && !reducedMotion) {
      ctx.globalAlpha = exact - index;
      cover(ctx, next, W, H);
      ctx.globalAlpha = 1;
    }
    return true;
  }

  // position: 0 = first stage, LAST = last. With the film, the frames play.
  // Without it, the next stage rises from the floor to the ceiling with a
  // soft edge.
  function drawFilm(position) {
    const W = canvas.width;
    const H = canvas.height;
    if (!W || !H) return;
    if (film && drawFilmFrames(position, W, H)) return;
    // Only the first and last stage pictures are needed. Any in between are
    // used if they are in the folder; the rise runs between whichever exist.
    const keys = stages.map((_, i) => i).filter((i) => i === 0 || i === LAST || frames[i]);
    let k = 0;
    while (k < keys.length - 2 && position >= keys[k + 1]) k += 1;
    const from = keys[k];
    const to = keys[k + 1];
    const t = clamp((position - from) / (to - from), 0, 1);
    paint(ctx, from, W, H);
    const risen = smooth(clamp((t - HOLD) / (1 - 2 * HOLD), 0, 1));
    if (risen <= 0) return;

    const feather = H * 0.24;
    const edge = H - risen * (H + feather); // above this line the next stage is not there yet
    layerCtx.globalCompositeOperation = "source-over";
    layerCtx.clearRect(0, 0, W, H);
    paint(layerCtx, to, W, H);
    const fade = layerCtx.createLinearGradient(0, edge, 0, edge + feather);
    fade.addColorStop(0, "rgba(0, 0, 0, 0)");
    fade.addColorStop(1, "rgba(0, 0, 0, 1)");
    layerCtx.globalCompositeOperation = "destination-in";
    layerCtx.fillStyle = fade;
    layerCtx.fillRect(0, 0, W, H);
    ctx.drawImage(layer, 0, 0);
  }

  // Captions: one per stage, stacked in the same place; only the current one shows.
  const captions = stages.map((stage, i) => {
    const box = make("div", "caption");
    box.append(
      make("p", "caption-week", `${stage.week}: ${stage.name}`),
      make(i === 0 ? "h1" : "h2", "", stage.title),
      make("p", "caption-text", stage.text),
    );
    if (stage.note) box.append(make("p", "caption-text caption-note", stage.note));
    if (stage.button) {
      const link = make("a", "btn btn-film", stage.button);
      link.href = "#contact";
      // Reached by keyboard while another stage is showing: bring its stage up.
      link.addEventListener("focus", () => { if (current !== i) goTo(i); });
      box.append(link);
    }
    $("captions").append(box);
    return box;
  });

  // The rail: the weeks of the build. Each one jumps to its stage.
  const railItems = stages.map((stage, i) => {
    const li = make("li");
    const button = make("button");
    button.type = "button";
    button.append(make("span", "rail-week", stage.week), make("span", "rail-name", stage.name));
    button.addEventListener("click", () => goTo(i));
    li.append(button);
    $("rail").append(li);
    return li;
  });

  function goTo(i) {
    const top = build.getBoundingClientRect().top + window.scrollY + i * STRETCH * window.innerHeight;
    window.scrollTo({ top, behavior: reducedMotion ? "auto" : "smooth" });
  }

  let current = -1;
  function setStage(i) {
    if (i === current) return;
    current = i;
    captions.forEach((box, k) => {
      // The caption being replaced leaves upwards; the rest wait below.
      box.classList.toggle("was-on", k !== i && box.classList.contains("is-on"));
      box.classList.toggle("is-on", k === i);
    });
    railItems.forEach((li, k) => {
      li.classList.toggle("is-done", k <= i);
      if (k === i) li.setAttribute("aria-current", "step");
      else li.removeAttribute("aria-current");
    });
  }

  // Which stage the words should show, and how far the progress bar has got.
  // With the film both follow the frame on screen; without it, the scroll.
  function progress(position) {
    if (!film) return { stage: Math.round(position), done: position / LAST };
    const exact = filmFraction(position) * (film.length - 1);
    const number = Math.floor(exact + 0.001) + 1; // frames count from 1
    const end = filmFraction(LAST) * (film.length - 1);
    let stage = 0;
    stages.forEach((s, i) => { if (number >= s.from) stage = i; });
    return { stage, done: clamp(exact / end, 0, 1) };
  }

  /* ================= Scroll ================= */

  // The picture is never tied straight to the scroll position, because a
  // mouse wheel moves the page in steps. It has a place it should be (target)
  // and glides towards it a little every frame (shown).
  let target = 0;
  let shown = 0;
  let drawn = -1;
  let raf = 0;
  let lastFrame = 0;

  function measure() {
    if (build.offsetParent === null) { bar.classList.add("on-page"); return; }
    const box = build.getBoundingClientRect();
    target = clamp(-box.top / (STRETCH * window.innerHeight), 0, LAST);
    // The header is light over the opening and dark over the rest of the page.
    bar.classList.toggle("on-page", build.offsetParent === null || box.bottom < 70);
  }

  function frame(now) {
    const elapsed = reducedMotion ? Infinity : lastFrame ? Math.min(now - lastFrame, 50) : 16;
    lastFrame = now;
    const next = shown + (target - shown) * (1 - Math.exp(-elapsed / GLIDE_MS));
    shown = Math.abs(target - next) < 0.0008 ? target : next;
    if (shown !== drawn) {
      drawn = shown;
      drawFilm(shown);
      const { stage, done } = progress(shown);
      $("buildBar").style.transform = `scaleX(${done.toFixed(4)})`;
      setStage(stage);
    }
    if (shown === target) {
      raf = 0;
      lastFrame = 0;
    } else {
      raf = requestAnimationFrame(frame);
    }
  }

  function requestFrame() {
    if (!raf) raf = requestAnimationFrame(frame);
  }

  function onScroll() {
    measure();
    requestFrame();
  }

  function onResize() {
    // Sharp on high-density screens, but never bigger than the pictures themselves.
    const ratio = Math.min(window.devicePixelRatio || 1, 2);
    const shrink = Math.min(1, 1920 / (canvas.clientWidth * ratio));
    canvas.width = layer.width = Math.round(canvas.clientWidth * ratio * shrink);
    canvas.height = layer.height = Math.round(canvas.clientHeight * ratio * shrink);
    measure();
    shown = target;
    drawn = -1;
    lastFrame = 0;
    requestFrame();
  }

  window.addEventListener("scroll", onScroll, { passive: true });
  window.addEventListener("resize", onResize);
  window.addEventListener("load", onResize);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(onResize);
  onResize();

  /* ================= Visit form ================= */

  const form = $("visitForm");
  const status = $("formStatus");
  const required = [
    { input: $("fName"), error: $("fNameErr"), check: (v) => (v ? "" : "Enter your name.") },
    { input: $("fPhone"), error: $("fPhoneErr"), check: (v) => (!v ? "Enter your phone number." : v.replace(/\D/g, "").length >= 8 ? "" : "Enter a phone number with at least 8 digits.") },
  ];

  required.forEach(({ input, error, check }) => {
    input.addEventListener("input", () => {
      if (check(input.value.trim())) return;
      input.setAttribute("aria-invalid", "false");
      error.textContent = "";
    });
  });

  // There is no server behind this page: the request opens the visitor's own
  // email app with the message written out.
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    status.textContent = "";
    let firstInvalid = null;
    required.forEach(({ input, error, check }) => {
      const problem = check(input.value.trim());
      input.setAttribute("aria-invalid", String(Boolean(problem)));
      error.textContent = problem;
      if (problem && !firstInvalid) firstInvalid = input;
    });
    if (firstInvalid) {
      firstInvalid.focus();
      return;
    }
    const fields = new FormData(form);
    const lines = [
      `Name: ${fields.get("name").trim()}`,
      `Phone: ${fields.get("phone").trim()}`,
      `Service: ${fields.get("size") || "Not sure"}`,
    ];
    if (fields.get("note").trim()) lines.push("", fields.get("note").trim());
    if (!data.email) {
      status.textContent = `This form is not connected yet, so nothing was sent. Please call ${data.phone}.`;
      return;
    }
    status.textContent = "Your email app should now open with the request written out. Press send there to finish.";
    window.location.href = `mailto:${data.email}?subject=${encodeURIComponent("Free visit request")}&body=${encodeURIComponent(lines.join("\n"))}`;
  });
  /* ================= Five pages, joined by sliding glass panes ================= */

  const PAGES = ["home", "residential", "commercial", "about", "contact"];
  const panes = $("panes");
  const menuButton = $("menu");
  const nav = $("nav");
  const wait = (ms) => new Promise((done) => setTimeout(done, ms));
  const wanted = () => (PAGES.includes(location.hash.slice(1)) ? location.hash.slice(1) : "home");
  let page = "";
  let moving = false;

  function menu(open) {
    nav.classList.toggle("open", open);
    menuButton.setAttribute("aria-expanded", String(open));
    menuButton.textContent = open ? "Close" : "Menu";
  }

  function show(name) {
    page = name;
    document.querySelectorAll("[data-view]").forEach((el) => { el.hidden = el.dataset.view !== name; });
    nav.querySelectorAll("a").forEach((a) => {
      if (a.hash === `#${name}`) a.setAttribute("aria-current", "page");
      else a.removeAttribute("aria-current");
    });
    window.scrollTo(0, 0);
    onResize();
  }

  async function route() {
    menu(false);
    if (moving || wanted() === page) return;
    moving = true;
    if (reducedMotion) {
      show(wanted());
    } else {
      panes.className = "on";
      await wait(820);
      show(wanted());
      panes.className = "off";
      await wait(800);
      panes.className = "reset";
      void panes.offsetWidth;
      panes.className = "";
    }
    moving = false;
    if (wanted() !== page) route();
  }

  window.addEventListener("hashchange", route);
  menuButton.addEventListener("click", () => menu(!nav.classList.contains("open")));
  window.addEventListener("keydown", (e) => { if (e.key === "Escape") menu(false); });
  document.addEventListener("click", (e) => {
    const link = e.target.closest('a[href^="#"]');
    if (!link || link.hash !== `#${page}`) return;
    menu(false);
    window.scrollTo({ top: 0, behavior: reducedMotion ? "auto" : "smooth" });
  });
  /* The shutter lifts as it scrolls up the screen. The button holds it open or closed. */
  const shutter = $("shutter");
  const toggle = $("shutterBtn");
  let held = null;
  function lift() {
    if (shutter.offsetParent === null) return;
    const box = shutter.getBoundingClientRect();
    const travelled = clamp((window.innerHeight - box.top - box.height * 0.6) / (window.innerHeight * 0.45), 0, 1);
    const open = held === null ? travelled : Number(held);
    shutter.style.setProperty("--open", open.toFixed(3));
    toggle.textContent = open > 0.5 ? "Close the shutter" : "Open the shutter";
  }
  toggle.addEventListener("click", () => { held = toggle.textContent.startsWith("Open"); lift(); });
  window.addEventListener("scroll", lift, { passive: true });
  window.addEventListener("hashchange", () => { held = null; setTimeout(lift, 900); });

  show(wanted());
  lift();
})();

/* ================= Pointer: a dot with a ring that follows, for mouse users only ================= */
(() => {
  "use strict";
  if (!window.matchMedia("(hover: hover) and (pointer: fine)").matches) return;
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

  const dot = document.createElement("div");
  const ring = document.createElement("div");
  dot.className = "cursor-dot";
  ring.className = "cursor-ring";
  dot.setAttribute("aria-hidden", "true");
  ring.setAttribute("aria-hidden", "true");
  document.body.append(ring, dot);

  let x = 0, y = 0, rx = 0, ry = 0, raf = 0, started = false;
  const root = document.documentElement;

  function follow() {
    rx += (x - rx) * 0.18;
    ry += (y - ry) * 0.18;
    ring.style.translate = `${rx}px ${ry}px`;
    raf = Math.abs(x - rx) + Math.abs(y - ry) > 0.2 ? requestAnimationFrame(follow) : 0;
  }

  // What is under the pointer decides how the ring looks.
  function look(target) {
    if (!target || !target.closest) return;
    root.classList.toggle("over-field", Boolean(target.closest("input, select, textarea")));
    root.classList.toggle("over-link", Boolean(target.closest("a, button")));
    root.classList.toggle("over-picture", Boolean(target.closest(".pic, .shutter, .svc-stage, .door-card")));
  }

  window.addEventListener("pointermove", (e) => {
    if (e.pointerType !== "mouse") return;
    x = e.clientX;
    y = e.clientY;
    if (!started) { started = true; rx = x; ry = y; }
    root.classList.add("has-cursor");
    dot.style.translate = `${x}px ${y}px`;
    look(e.target);
    if (!raf) raf = requestAnimationFrame(follow);
  }, { passive: true });

  window.addEventListener("scroll", () => { if (started) look(document.elementFromPoint(x, y)); }, { passive: true });
  window.addEventListener("pointerdown", () => root.classList.add("is-pressing"));
  window.addEventListener("pointerup", () => root.classList.remove("is-pressing"));
  root.addEventListener("pointerleave", () => root.classList.remove("has-cursor"));
})();
