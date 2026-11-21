/**
 * Клієнтський сайт готелю: спільний стан (поточний гість, дати пошуку) та макет.
 * Авторизації в проєкті немає — для демонстрації гість обирається зі списку.
 */

import { api } from "./api.js";
import { initBooking } from "./booking.js";
import { initCabinet } from "./cabinet.js";
import { initCatalog } from "./catalog.js";
import { initPackages } from "./packages.js";
import { state } from "./state.js";
import { addDays, escapeHtml, isoDate, toast } from "./ui.js";

const USER_KEY = "brama.currentUser";

function readStoredUser() {
  try { return localStorage.getItem(USER_KEY); } catch { return null; }
}

function storeUser(id) {
  try { localStorage.setItem(USER_KEY, id); } catch { /* приватний режим браузера */ }
}

async function initUserSwitch() {
  const select = document.getElementById("current-user");
  try {
    state.users = (await api.get("/users"))
      .filter((u) => u.role === "client")
      .sort((a, b) => a.id.localeCompare(b.id));
  } catch (e) {
    select.innerHTML = `<option value="">Сервер недоступний</option>`;
    toast(`Не вдалося завантажити гостей: ${e.message}`, "error");
    return;
  }

  select.innerHTML = state.users
    .map((u) => `<option value="${escapeHtml(u.id)}">${escapeHtml(u.full_name)}</option>`)
    .join("");

  const stored = readStoredUser();
  state.user = state.users.find((u) => u.id === stored) || state.users[0] || null;
  if (state.user) select.value = state.user.id;

  select.addEventListener("change", () => {
    state.user = state.users.find((u) => u.id === select.value) || null;
    if (state.user) storeUser(state.user.id);
    document.dispatchEvent(new CustomEvent("user:changed", { detail: state.user }));
  });
}

function initSearchForm() {
  const form = document.getElementById("search-form");
  const today = isoDate(new Date());
  const checkIn = form.elements.check_in;
  const checkOut = form.elements.check_out;

  checkIn.min = today;
  checkIn.value = addDays(today, 1);
  checkOut.min = addDays(checkIn.value, 1);
  checkOut.value = addDays(checkIn.value, 2);

  checkIn.addEventListener("change", () => {
    checkOut.min = addDays(checkIn.value, 1);
    if (checkOut.value <= checkIn.value) checkOut.value = addDays(checkIn.value, 1);
  });

  const sync = () => {
    state.search = {
      check_in: checkIn.value,
      check_out: checkOut.value,
      guests: Number(form.elements.guests.value),
    };
  };
  sync();

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    sync();
    document.dispatchEvent(new CustomEvent("search:changed", { detail: state.search }));
    document.getElementById("rooms").scrollIntoView({ behavior: "smooth" });
  });
}

async function initHeroPhoto() {
  try {
    const rooms = await api.get("/rooms", { room_type: "deluxe" });
    const photo = rooms.find((r) => r.photo_urls.length)?.photo_urls[0];
    if (photo) document.getElementById("hero-photo").style.backgroundImage = `url("${photo}")`;
  } catch { /* фото — декоративне, без нього сторінка працює */ }
}

function initMobileNav() {
  const toggle = document.querySelector(".nav-toggle");
  const nav = document.getElementById("mobile-nav");
  toggle.addEventListener("click", () => {
    const open = toggle.getAttribute("aria-expanded") === "true";
    toggle.setAttribute("aria-expanded", String(!open));
    nav.hidden = open;
  });
  nav.addEventListener("click", (e) => {
    if (e.target.tagName === "A") { nav.hidden = true; toggle.setAttribute("aria-expanded", "false"); }
  });
}

initMobileNav();
initSearchForm();
initHeroPhoto();
initCatalog();
initBooking();
initCabinet();
initPackages();
await initUserSwitch();
document.dispatchEvent(new CustomEvent("user:ready", { detail: state.user }));
