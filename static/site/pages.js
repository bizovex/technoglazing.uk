// Pictures in sections the dashboard adds, and the menu on pages that do not load app.js.
(() => {
  "use strict";
  const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const show = (frame) => {
    const pic = frame.querySelector("[data-bg]");
    if (pic) pic.style.backgroundImage = `url("${encodeURI(decodeURI(pic.dataset.bg))}")`;
    frame.classList.add("is-in");
  };
  const frames = [...document.querySelectorAll(".unveil")].filter((f) => f.querySelector("[data-bg]"));
  if ("IntersectionObserver" in window && !still) {
    const seen = new IntersectionObserver((entries) => entries.forEach((e) => {
      if (!e.isIntersecting) return;
      show(e.target);
      seen.unobserve(e.target);
    }), { rootMargin: "0px 0px -10% 0px" });
    frames.forEach((f) => seen.observe(f));
  } else frames.forEach(show);

  if (document.getElementById("visitForm")) return; // app.js runs the menu on the main pages
  const button = document.getElementById("menu");
  const nav = document.getElementById("nav");
  const menu = (open) => {
    nav.classList.toggle("open", open);
    button.setAttribute("aria-expanded", String(open));
    button.textContent = open ? "Close" : "Menu";
  };
  button.addEventListener("click", () => menu(!nav.classList.contains("open")));
  window.addEventListener("keydown", (e) => { if (e.key === "Escape") menu(false); });
})();
