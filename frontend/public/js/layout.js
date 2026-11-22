/**
 * Спільне для всіх сторінок клієнтського сайту: шапка (активний пункт меню,
 * мобільне меню) і вибір гостя. Авторизації в проєкті немає — для демонстрації
 * гість обирається зі списку, вибір зберігається в браузері.
 */

import { api } from "./api.js";
import { state } from "./state.js";
import { escapeHtml, toast } from "./ui.js";

const USER_KEY = "brama.currentUser";

function readStoredUser() {
  try { return localStorage.getItem(USER_KEY); } catch { return null; }
}

function storeUser(id) {
  try { localStorage.setItem(USER_KEY, id); } catch { /* приватний режим браузера */ }
}

function markActiveNav() {
  const page = document.body.dataset.page;
  for (const link of document.querySelectorAll(`[data-nav="${page}"]`)) link.setAttribute("aria-current", "page");
}

function initMobileNav() {
  const toggle = document.querySelector(".nav-toggle");
  const nav = document.getElementById("mobile-nav");
  toggle.addEventListener("click", () => {
    const open = toggle.getAttribute("aria-expanded") === "true";
    toggle.setAttribute("aria-expanded", String(!open));
    nav.hidden = open;
  });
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

/**
 * Ініціалізує шапку та гостя. Сторінка спершу підписується на події,
 * потім викликає initLayout() — після завантаження гостя прийде подія user:ready.
 */
export async function initLayout() {
  markActiveNav();
  initMobileNav();
  await initUserSwitch();
  document.dispatchEvent(new CustomEvent("user:ready", { detail: state.user }));
}
