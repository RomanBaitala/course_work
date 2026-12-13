/**
 * Галерея фото номера: слайдер у картці (гортання стрілками, крапками або свайпом)
 * і перегляд на весь екран у <dialog> (стрілки ←/→, Esc, свайп).
 */

import { escapeHtml } from "./ui.js";

/** Розмітка слайдера для картки номера. */
export function galleryHtml(urls, label) {
  if (!urls.length) return `<div class="gallery gallery--empty"></div>`;
  const many = urls.length > 1;
  const slides = urls.map((url, i) => `
      <button class="gallery__slide" type="button" data-index="${i}"
        aria-label="${escapeHtml(label)}: відкрити фото ${i + 1} з ${urls.length} на весь екран">
        <img src="${escapeHtml(url)}" alt="" loading="lazy" draggable="false">
      </button>`).join("");
  return `
    <div class="gallery" data-gallery data-label="${escapeHtml(label)}"
      data-photos="${escapeHtml(JSON.stringify(urls))}">
      <div class="gallery__track">${slides}</div>
      ${many ? `
      <button class="gallery__nav gallery__nav--prev" type="button" data-step="-1" aria-label="Попереднє фото" disabled>‹</button>
      <button class="gallery__nav gallery__nav--next" type="button" data-step="1" aria-label="Наступне фото">›</button>
      <div class="gallery__dots" aria-hidden="true">
        ${urls.map((_, i) => `<span class="gallery__dot"${i === 0 ? " data-active" : ""}></span>`).join("")}
      </div>` : ""}
    </div>`;
}

/** Підключає всі галереї всередині контейнера (делегування подій, викликати один раз). */
export function initGalleries(container) {
  container.addEventListener("click", (e) => {
    const gallery = e.target.closest("[data-gallery]");
    if (!gallery) return;
    const nav = e.target.closest("[data-step]");
    if (nav) {
      goTo(gallery, currentIndex(gallery) + Number(nav.dataset.step));
      return;
    }
    const slide = e.target.closest(".gallery__slide");
    if (slide) {
      lightbox.open(JSON.parse(gallery.dataset.photos), Number(slide.dataset.index), gallery.dataset.label);
    }
  });

  // scroll не спливає, тому слухаємо на етапі перехоплення
  container.addEventListener("scroll", (e) => {
    if (e.target.classList?.contains("gallery__track")) syncControls(e.target.parentElement);
  }, true);
}

function currentIndex(gallery) {
  const track = gallery.querySelector(".gallery__track");
  return Math.round(track.scrollLeft / track.clientWidth);
}

function goTo(gallery, index) {
  const track = gallery.querySelector(".gallery__track");
  const count = track.children.length;
  const i = Math.max(0, Math.min(count - 1, index));
  track.scrollTo({ left: i * track.clientWidth, behavior: reducedMotion() ? "auto" : "smooth" });
}

function syncControls(gallery) {
  const i = currentIndex(gallery);
  const dots = gallery.querySelectorAll(".gallery__dot");
  dots.forEach((dot, n) => dot.toggleAttribute("data-active", n === i));
  const prev = gallery.querySelector(".gallery__nav--prev");
  const next = gallery.querySelector(".gallery__nav--next");
  if (prev) prev.disabled = i === 0;
  if (next) next.disabled = i === dots.length - 1;
}

function reducedMotion() {
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

/* ------------------------------------------------ перегляд на весь екран */

const lightbox = (() => {
  let dialog;
  let photos = [];
  let index = 0;

  function build() {
    dialog = document.createElement("dialog");
    dialog.className = "lightbox";
    dialog.innerHTML = `
      <div class="lightbox__bar">
        <p class="lightbox__caption"></p>
        <p class="lightbox__counter" aria-live="polite"></p>
        <button class="lightbox__close" type="button" aria-label="Закрити перегляд">✕</button>
      </div>
      <div class="lightbox__stage">
        <img class="lightbox__img" alt="" draggable="false">
        <button class="lightbox__nav lightbox__nav--prev" type="button" aria-label="Попереднє фото">‹</button>
        <button class="lightbox__nav lightbox__nav--next" type="button" aria-label="Наступне фото">›</button>
      </div>`;
    document.body.append(dialog);

    dialog.querySelector(".lightbox__close").addEventListener("click", () => dialog.close());
    dialog.querySelector(".lightbox__nav--prev").addEventListener("click", () => show(index - 1));
    dialog.querySelector(".lightbox__nav--next").addEventListener("click", () => show(index + 1));
    // клік по темному тлу поза фото закриває перегляд
    dialog.addEventListener("click", (e) => {
      if (e.target === dialog || e.target.classList.contains("lightbox__stage")) dialog.close();
    });
    dialog.addEventListener("keydown", (e) => {
      if (e.key === "ArrowLeft") show(index - 1);
      if (e.key === "ArrowRight") show(index + 1);
    });

    // свайп пальцем
    let startX = null;
    const stage = dialog.querySelector(".lightbox__stage");
    stage.addEventListener("pointerdown", (e) => { startX = e.clientX; });
    stage.addEventListener("pointerup", (e) => {
      if (startX === null) return;
      const dx = e.clientX - startX;
      startX = null;
      if (Math.abs(dx) > 50) show(index + (dx < 0 ? 1 : -1));
    });
  }

  function show(i) {
    if (i < 0 || i >= photos.length) return;
    index = i;
    const img = dialog.querySelector(".lightbox__img");
    img.src = fullSize(photos[i]);
    img.alt = `${dialog.dataset.label}, фото ${i + 1} з ${photos.length}`;
    dialog.querySelector(".lightbox__counter").textContent =
      photos.length > 1 ? `${i + 1} з ${photos.length}` : "";
    dialog.querySelector(".lightbox__nav--prev").disabled = i === 0;
    dialog.querySelector(".lightbox__nav--next").disabled = i === photos.length - 1;
  }

  return {
    open(urls, start, label) {
      if (!dialog) build();
      photos = urls;
      dialog.dataset.label = label;
      dialog.querySelector(".lightbox__caption").textContent = label;
      dialog.toggleAttribute("data-single", urls.length < 2);
      show(start);
      dialog.showModal();
    },
  };
})();

/** Для фото з Unsplash просимо більшу версію, решту адрес лишаємо як є. */
function fullSize(url) {
  try {
    const u = new URL(url, location.href);
    if (u.hostname === "images.unsplash.com") {
      u.searchParams.set("w", "1600");
      return u.toString();
    }
  } catch { /* некоректна адреса: показуємо як є */ }
  return url;
}
