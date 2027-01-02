(() => {
  "use strict";

  // Only the five main pages carry the site data (written into the page by Django).
  const source = document.getElementById("site-data");
  if (!source) return;
  const data = JSON.parse(source.textContent);
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  const $ = (id) => document.getElementById(id);
  const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
  const make = (tag, className, text) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  };

  /* ================= Pictures ================= */

  // Pictures come from the media library. Each is fetched when its frame is
  // close to the screen, so pages that are not open cost nothing.
  const near = "IntersectionObserver" in window
    ? new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        near.unobserve(entry.target);
        entry.target.fill();
      });
    }, { rootMargin: "600px" })
    : null;

  // Show a picture as an element's background. `watch` is what is observed.
  function picture(el, url, watch = el) {
    el.classList.add("pic");
    if (!url) return;
    watch.fill = () => {
      const img = new Image();
      img.onload = () => { el.style.backgroundImage = `url("${img.src}")`; };
      img.src = url;
    };
    if (near) near.observe(watch);
    else watch.fill();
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
    frame.append(pic);
    picture(pic, name, frame);
    if (seen) seen.observe(frame);
    else frame.classList.add("is-in");
    return frame;
  }

  /* ================= Words from the dashboard ================= */

  document.title = data.title;
  $("fSizeLabel").textContent = data.visit.sizeLabel;
  const text = (id, value) => { if ($(id)) $(id).textContent = value; };

  $("aboutTitle").textContent = data.about.title;
  $("aboutText").textContent = data.about.text;
  $("aboutPic").replaceWith(framed(data.about.picture, "about-pic"));
  data.about.sheet.forEach(([label, value]) => {
    const row = make("div");
    row.append(make("dt", "", label), make("dd", "", value));
    $("sheet").append(row);
  });


  $("materialsTitle").textContent = data.materialsTitle;
  data.materials.forEach((m) => {
    const li = make("li");
    li.append(framed(m.picture), make("h3", "", m.name), make("p", "", m.text));
    $("materialsList").append(li);
  });

  $("stepsTitle").textContent = data.stepsTitle;
  data.steps.forEach((s, i) => {
    const li = make("li");
    li.append(make("span", "step-num", String(i + 1)), make("h3", "", s.title), make("p", "step-time", s.time), make("p", "", s.text));
    $("stepsList").append(li);
  });

  // A card that leads somewhere is wrapped in a link; one that does not is left plain.
  function card(item) {
    const li = make("li");
    const parts = [framed(item.picture), make("h3", "", item.name), make("p", "", item.text)];
    if (item.url) {
      const link = make("a", "cms-card");
      link.href = item.url;
      link.append(...parts);
      li.append(link);
    } else li.append(...parts);
    return li;
  }

  // Projects: each section only appears once a project is published for it.
  [["work", "workList", data.work], ["commercialWork", "commercialWorkList", data.commercialWork]]
    .forEach(([section, list, items]) => {
      items.forEach((item) => $(list).append(card(item)));
      $(section).hidden = !items.length;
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
      if (s.picture) {
        const small = make("img");
        small.loading = "lazy"; // set before src, or the picture is fetched at once
        small.src = s.picture;
        small.alt = "";
        inner.append(small);
      }
      inner.append(make("p", "", s.text));
      if (s.url) {
        const more = make("a", "cms-link cms-more", "Read more");
        more.href = s.url;
        inner.append(more);
      }
      body.append(inner);
      li.append(button, body);
      list.append(li);
      const big = make(s.picture ? "img" : "div");
      if (s.picture) {
        big.loading = "lazy"; // not fetched until this page is opened
        big.src = s.picture;
        big.alt = s.name;
      }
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
    if (rows.length) pick(0);
  });

  data.venues.forEach((v) => $("venueList").append(card(v)));

  data.visit.groups.forEach(([label, names]) => {
    const group = make("optgroup");
    group.label = label;
    names.forEach((name) => group.append(make("option", "", name)));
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
  const GLIDE_MS = 130;  // how quickly the picture catches up with the scroll position

  const build = $("top");
  const bar = $("bar");
  const canvas = $("film");
  const ctx = canvas.getContext("2d");
  // The first frame of the film, in the page itself: it shows until the canvas
  // has drawn, and stays if the film cannot play. No other picture is ever
  // used here.
  const poster = $("poster");
  build.style.setProperty("--n", stages.length);

  /* ----- The build film ----- */

  // The opening plays the frames in assets/film as you scroll: a film of the
  // room being built. manifest.json says how many there are, their size and
  // their version.
  //
  // The frames are 4K, and one of them decoded takes about 33 MB, so they are
  // never all decoded at once. The files are fetched a few at a time and held
  // compressed; only those around the scroll position are decoded, off the
  // main thread, cropped and sized to the canvas. Phones and tablets get a
  // 1920 x 1080 copy of the film ("small" in the manifest), which downloads
  // and decodes about four times faster.
  const FILM = `${data.assets}film/`;
  const FETCHES = 4;    // files downloading at once
  const DECODES = 1;    // more at once makes scrolling stutter
  const KEEP_EVERY = 15; // these stay decoded, so a jump always has something near
  // Which set of frames. The poster in index.html uses the same test.
  const LIGHT = window.matchMedia("(pointer: coarse), (max-width: 1024px)").matches
    || Boolean(navigator.connection && navigator.connection.saveData);
  // How much decoded picture to hold.
  const BUDGET = (LIGHT || navigator.deviceMemory <= 4 ? 96 : 256) * 1048576;
  let folder = FILM;    // where the chosen set is
  let background = false; // whether to fetch ahead of what is on screen
  let film = null;      // one slot per frame: the decoded picture, when there is one
  let files = [];       // the compressed files, once fetched
  let sizes = [];       // the canvas size each decoded picture was made for
  let filmW = 0;        // size of the files themselves (from the manifest)
  let filmH = 0;
  let version = "";     // added to frame addresses, so a new film is not read from cache
  let started = false;  // the canvas has drawn at least once
  let wantW = 0;        // size to decode for: the canvas
  let wantH = 0;
  let frameBytes = 0;   // what the last decoded picture really took
  let centre = 0;       // frame now on screen, and which way it is moving
  let heading = 1;
  let spread = [];      // every part of the film first, then the gaps
  const fetching = new Set();
  const decoding = new Set();
  const failed = new Set();

  const bytes = (i) => film[i].width * film[i].height * 4;
  const sizeKey = () => `${wantW}x${wantH}`;

  function startFilm(manifest) {
    const { count } = manifest;
    const set = LIGHT && manifest.small ? manifest.small : manifest;
    version = manifest.version;
    folder = FILM + (set.dir || "");
    filmW = set.width;
    filmH = set.height;
    film = new Array(count);
    files = new Array(count);
    sizes = new Array(count);
    spread = [];
    for (const stride of [16, 8, 4, 2, 1]) {
      for (let i = 0; i < count; i += stride) if (!spread.includes(i)) spread.push(i);
    }
    // A refresh can land part way down the page: fetch that frame first.
    measure();
    centre = Math.floor(filmFraction(target) * (count - 1));
    drawn = -1;
    // Sets the decode size and starts loading. At the top of the page, wait
    // for the poster first: it is the same file, so it is not fetched twice.
    if (centre || poster.complete) onResize();
    else ["load", "error"].forEach((type) => poster.addEventListener(type, onResize, { once: true }));
  }

  // Until the page has finished loading, or the visitor does something, only
  // the frame on screen is fetched.
  const inputs = ["wheel", "touchstart", "pointerdown", "keydown"];
  function fetchAhead() {
    if (background) return;
    background = true;
    inputs.forEach((type) => window.removeEventListener(type, fetchAhead));
    load();
  }
  inputs.forEach((type) => window.addEventListener(type, fetchAhead, { passive: true }));
  const whenIdle = () => (window.requestIdleCallback
    ? requestIdleCallback(fetchAhead, { timeout: 1500 })
    : setTimeout(fetchAhead, 300));
  if (document.readyState === "complete") whenIdle();
  else window.addEventListener("load", whenIdle, { once: true });

  // The frames worth having decoded now, most urgent first: the two on screen,
  // then outwards (twice as far ahead as behind), as many as the budget holds.
  function framesWanted() {
    const room = Math.max(4, Math.floor(BUDGET / (frameBytes || wantW * wantH * 4)));
    const list = [];
    const add = (i) => { if (i >= 0 && i < film.length && list.length < room && !list.includes(i)) list.push(i); };
    add(centre);
    add(centre + 1);
    for (let d = 2; d <= 6; d++) add(centre + heading * d);
    add(film.length - 1);
    for (let i = 0; i < film.length; i += KEEP_EVERY) if (room > 16) add(i);
    for (let d = 1; d < film.length && list.length < room; d++) {
      add(centre + heading * (d * 2 - 1));
      add(centre + heading * d * 2);
      add(centre - heading * d);
    }
    return list;
  }

  function release(i) {
    if (!film[i]) return;
    film[i].close();
    film[i] = undefined;
    sizes[i] = undefined;
  }

  // Drop the pictures furthest from the screen until the budget is met.
  function trim(keep) {
    const held = [];
    let total = 0;
    for (let i = 0; i < film.length; i++) {
      if (!film[i]) continue;
      total += bytes(i);
      held.push(i);
    }
    held.filter((i) => !keep.has(i))
      .sort((a, b) => Math.abs(b - centre) - Math.abs(a - centre))
      .forEach((i) => {
        if (total <= BUDGET) return;
        total -= bytes(i);
        release(i);
      });
  }

  function fetchNext(list) {
    if (!background) {
      if (!files[centre] && !fetching.size && !failed.has(centre)) fetchFrame(centre);
      return;
    }
    while (fetching.size < FETCHES) {
      const free = (i) => !files[i] && !fetching.has(i) && !failed.has(i);
      let i = list.find(free);
      if (i === undefined) i = spread.find(free);
      if (i === undefined) return;
      fetchFrame(i);
    }
  }

  function fetchFrame(i, again = true) {
    const url = `${folder}f-${String(i + 1).padStart(4, "0")}.webp?v=${version}`;
    fetching.add(i);
    fetch(url, { priority: i === centre ? "high" : "low" })
      .then((res) => {
        if (!res.ok) throw new Error(`${res.status} ${url}`);
        return res.blob();
      })
      .then((blob) => {
        files[i] = blob;
        fetching.delete(i);
        load();
      })
      .catch((error) => {
        fetching.delete(i);
        if (again) return fetchFrame(i, false);
        failed.add(i);
        console.warn("Film frame not loaded:", error.message);
        load();
      });
  }

  // The middle of the picture that the canvas will show (as "cover" crops it),
  // scaled down to the canvas. Never scaled up here.
  function decode(i) {
    const key = sizeKey();
    const scale = Math.max(wantW / filmW, wantH / filmH);
    const sw = Math.min(filmW, Math.round(wantW / scale));
    const sh = Math.min(filmH, Math.round(wantH / scale));
    const options = scale < 1 ? { resizeWidth: wantW, resizeHeight: wantH, resizeQuality: "medium" } : {};
    decoding.add(i);
    createImageBitmap(files[i], Math.round((filmW - sw) / 2), Math.round((filmH - sh) / 2), sw, sh, options)
      .then((bitmap) => {
        decoding.delete(i);
        // Scrolled away or resized while decoding: not wanted any more.
        if (key !== sizeKey() || !framesWanted().includes(i)) {
          bitmap.close();
        } else {
          release(i);
          film[i] = bitmap;
          frameBytes = bytes(i);
          sizes[i] = key;
          trim(new Set(framesWanted()));
          drawn = -1;
          requestFrame();
        }
        load();
      })
      .catch((error) => {
        decoding.delete(i);
        failed.add(i);
        console.warn(`Film frame ${i + 1} not decoded:`, error.message);
        load();
      });
  }

  // Start whatever downloading and decoding is due. Cheap to call often.
  function load() {
    if (!film || !wantW || !wantH) return;
    const list = framesWanted();
    fetchNext(list);
    const key = sizeKey();
    for (const i of list) {
      if (decoding.size >= DECODES) return;
      if (files[i] && sizes[i] !== key && !decoding.has(i) && !failed.has(i)) decode(i);
    }
  }

  // Called with the canvas size. A change waits a moment, so that a window
  // being dragged does not decode at every step. A hidden canvas (another
  // page is open) gives up all but the spread-out frames.
  let sizing = 0;
  function sizeFilm(W, H) {
    clearTimeout(sizing);
    if (!film) return;
    const apply = () => { wantW = W; wantH = H; frameBytes = 0; load(); };
    if (W && H) {
      // A phone's address bar sliding in or out changes the height a little.
      // The pictures already decoded still cover the canvas, so keep them.
      if (wantW && Math.abs(W - wantW) < wantW * 0.2 && Math.abs(H - wantH) < wantH * 0.2) return;
      if (wantW && wantH) sizing = setTimeout(apply, 200);
      else apply();
      return;
    }
    wantW = wantH = 0;
    for (let i = 0; i < film.length; i++) if (i % KEEP_EVERY) release(i);
  }

  // The dashboard can swap the film for a still picture or a video.
  if (data.hero.animate) fetch(`${FILM}manifest.json`, { cache: "no-cache" })
    .then((res) => (res.ok ? res.json() : null))
    .then((manifest) => {
      if (manifest && manifest.count > 1 && window.createImageBitmap) startFilm(manifest);
    })
    .catch((error) => console.warn("Film not loaded:", error.message));

  // How far through the film a scroll position is. Each stage says which frame
  // it rests on (set in the dashboard). The film rests briefly on each stage,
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
    const scale = Math.max(W / img.width, H / img.height);
    const w = img.width * scale;
    const h = img.height * scale;
    c.drawImage(img, (W - w) / 2, (H - h) / 2, w, h);
  }

  // Scroll positions usually fall between two frames. Blending the two makes
  // slow scrolling smooth. Returns false if no frame has loaded yet.
  function drawFilmFrames(position, W, H) {
    const exact = filmFraction(position) * (film.length - 1);
    const index = Math.floor(exact);
    if (index !== centre) {
      heading = index > centre ? 1 : -1;
      centre = index;
      load();
    }
    // The first thing drawn is the frame for this position, not a stand-in.
    if (!started && !film[index] && !failed.has(index)) return false;
    const base = nearestFrame(index);
    if (!base) return false;
    cover(ctx, base, W, H);
    const next = film[index] === base && sizes[index + 1] === sizes[index] ? film[index + 1] : null;
    if (next && !reducedMotion) {
      ctx.globalAlpha = exact - index;
      cover(ctx, next, W, H);
      ctx.globalAlpha = 1;
    }
    return true;
  }

  // position: 0 = first stage, LAST = last. Until the film can be drawn, the
  // canvas is left clear and the poster shows through it.
  function drawFilm(position) {
    const W = canvas.width;
    const H = canvas.height;
    if (!W || !H || !film || !drawFilmFrames(position, W, H)) return;
    started = true;
    poster.hidden = true;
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
    [[stage.button, stage.buttonUrl], [stage.button2, stage.button2Url]].forEach(([label, url]) => {
      if (!label) return;
      const link = make("a", "btn btn-film", label);
      link.href = url || "#contact";
      // Reached by keyboard while another stage is showing: bring its stage up.
      link.addEventListener("focus", () => { if (current !== i) goTo(i); });
      box.append(link, " ");
    });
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

  // One screen of scrolling. A phone's address bar changes the window's height
  // during a scroll; ignoring that keeps the picture from jumping.
  const touch = window.matchMedia("(pointer: coarse)").matches;
  let screenful = 0;
  function screenHeight() {
    const h = window.innerHeight;
    if (!touch || !screenful || Math.abs(h - screenful) > screenful * 0.2) screenful = h;
    return screenful;
  }

  function goTo(i) {
    const top = build.getBoundingClientRect().top + window.scrollY + i * STRETCH * screenHeight();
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
    target = clamp(-box.top / (STRETCH * screenHeight()), 0, LAST);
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

  let pageWidth = 0;
  function onResize() {
    // Sharp on high-density screens, up to 1920 across (beyond that decoding
    // and drawing cannot keep up with scrolling), and never taller than the
    // frames themselves.
    const ratio = Math.min(window.devicePixelRatio || 1, 2);
    const shrink = Math.min(1, 1920 / (canvas.clientWidth * ratio), (filmH || 1080) / (canvas.clientHeight * ratio));
    const W = Math.round(canvas.clientWidth * ratio * shrink) || 0;
    const H = Math.round(canvas.clientHeight * ratio * shrink) || 0;
    // Setting a canvas's size clears it, so only when it has changed.
    if (canvas.width !== W || canvas.height !== H) {
      canvas.width = W;
      canvas.height = H;
    }
    sizeFilm(canvas.width, canvas.height);
    measure();
    // Jump straight there after a real layout change, but not when only the
    // height moved (the address bar, during a scroll).
    if (window.innerWidth !== pageWidth) shown = target;
    pageWidth = window.innerWidth;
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
  if ($("fEmail")) required.push({ input: $("fEmail"), error: $("fEmailErr"), check: (v) => (!v || /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v) ? "" : "Enter a valid email address.") });

  required.forEach(({ input, error, check }) => {
    input.addEventListener("input", () => {
      if (check(input.value.trim())) return;
      input.setAttribute("aria-invalid", "false");
      error.textContent = "";
    });
  });

  // The request is saved on the server, which checks it again.
  const submit = form.querySelector('[type="submit"]');
  form.addEventListener("submit", async (event) => {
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
    submit.disabled = true;
    const call = data.phone ? ` Please call ${data.phone}.` : "";
    try {
      const response = await fetch(form.action, { method: "POST", body: new FormData(form), credentials: "same-origin" });
      const result = await response.json();
      if (result.ok) {
        form.reset();
        status.textContent = result.message;
      } else if (result.errors) {
        required.forEach(({ input, error }) => {
          const problem = result.errors[input.name] || "";
          input.setAttribute("aria-invalid", String(Boolean(problem)));
          error.textContent = problem;
        });
        status.textContent = Object.values(result.errors)[0];
      } else status.textContent = result.message;
    } catch (error) {
      status.textContent = `Your request could not be sent.${call}`;
    }
    submit.disabled = false;
  });
  /* ================= Five pages, joined by sliding glass panes ================= */

  const PAGES = ["home", "residential", "commercial", "about", "contact"];
  const panes = $("panes");
  const menuButton = $("menu");
  const nav = $("nav");
  const wait = (ms) => new Promise((done) => setTimeout(done, ms));
  // With no #section in the address, the address itself (/about/) says which page.
  const wanted = () => (PAGES.includes(location.hash.slice(1)) ? location.hash.slice(1) : location.hash ? "home" : data.start);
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
    pageWidth = 0;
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
