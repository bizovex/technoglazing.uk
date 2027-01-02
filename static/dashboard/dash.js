(() => {
  "use strict";
  const body = document.body;

  // Sidebar: slides over on small screens, collapses (and is remembered) on large ones.
  const toggle = document.getElementById("sideToggle");
  const small = window.matchMedia("(max-width: 900px)");
  if (localStorage.getItem("dash-collapsed") === "1") body.classList.add("is-collapsed");
  if (toggle) {
    toggle.addEventListener("click", () => {
      if (small.matches) body.classList.toggle("is-open");
      else localStorage.setItem("dash-collapsed", body.classList.toggle("is-collapsed") ? "1" : "0");
    });
    window.addEventListener("keydown", (e) => { if (e.key === "Escape") body.classList.remove("is-open"); });
  }

  // A click on the dimmed page closes the menu on small screens.
  document.querySelector(".dash-main")?.addEventListener("click", (e) => {
    if (e.target === e.currentTarget) body.classList.remove("is-open");
  });

  // On phones each table row is shown as a card, so every cell needs its column name.
  document.querySelectorAll(".dash-table").forEach((table) => {
    const heads = [...table.querySelectorAll("thead th")].map((th) => th.textContent.trim());
    if (!heads.length) return;
    table.classList.add("is-stack");
    table.parentElement.classList.add("has-stack");
    table.querySelectorAll("tbody tr").forEach((tr) => [...tr.cells].forEach((td, i) => { td.dataset.label = heads[i] || ""; }));
  });

  // Show that a form is on its way. The button stays enabled so its name is still sent.
  document.addEventListener("submit", (e) => {
    if (!e.defaultPrevented) e.submitter?.classList.add("is-busy");
  });
  window.addEventListener("pageshow", () => {
    document.querySelectorAll(".is-busy").forEach((el) => el.classList.remove("is-busy"));
  });

  // Preview of the picture chosen from the library.
  document.querySelectorAll("select[data-asset]").forEach((select) => {
    const img = document.createElement("img");
    img.className = "dash-thumb";
    img.alt = "";
    select.after(img);
    const update = () => {
      const src = select.selectedOptions[0]?.dataset.thumb;
      img.hidden = !src;
      if (src) img.src = src;
    };
    select.addEventListener("change", update);
    update();
  });

  // Preview of files about to be uploaded.
  document.querySelectorAll('input[type="file"]').forEach((input) => {
    const box = document.createElement("div");
    box.className = "dash-previews";
    input.after(box);
    input.addEventListener("change", () => {
      box.replaceChildren(...[...input.files].filter((f) => f.type.startsWith("image/")).map((f) => {
        const img = document.createElement("img");
        img.src = URL.createObjectURL(f);
        img.alt = f.name;
        return img;
      }));
    });
  });

  // Gallery order: drag, or use the arrow buttons. The order is stored on Save.
  document.querySelectorAll("[data-sortable]").forEach((list) => {
    const renumber = () => [...list.children].forEach((li, i) => { li.querySelector("[data-order]").value = i; });
    let dragged = null;
    list.addEventListener("dragstart", (e) => { dragged = e.target.closest("li"); dragged?.classList.add("is-dragging"); });
    list.addEventListener("dragend", () => { dragged?.classList.remove("is-dragging"); dragged = null; renumber(); });
    list.addEventListener("dragover", (e) => {
      e.preventDefault();
      const over = e.target.closest("li");
      if (!dragged || !over || over === dragged) return;
      const items = [...list.children];
      list.insertBefore(dragged, items.indexOf(over) > items.indexOf(dragged) ? over.nextSibling : over);
    });
    list.addEventListener("click", (e) => {
      const button = e.target.closest("[data-move]");
      if (!button) return;
      const li = button.closest("li");
      const other = button.dataset.move === "-1" ? li.previousElementSibling : li.nextElementSibling;
      if (!other) return;
      if (button.dataset.move === "-1") other.before(li);
      else other.after(li);
      renumber();
    });
  });

  // Warn before leaving a form with unsaved changes.
  document.querySelectorAll("form[data-guard]").forEach((form) => {
    let dirty = false;
    form.addEventListener("input", () => { dirty = true; });
    form.addEventListener("submit", () => { dirty = false; });
    window.addEventListener("beforeunload", (e) => { if (dirty) e.preventDefault(); });
  });
})();
