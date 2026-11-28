/**
 * Спільне для всіх сторінок клієнтського сайту: шапка (активний пункт меню,
 * мобільне меню) і стан входу — «Увійти» або ім'я користувача з кнопкою «Вийти».
 */

import { api } from "./api.js";
import { clearToken, getToken, loginUrl } from "./session.js";
import { state } from "./state.js";
import { escapeHtml } from "./ui.js";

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

// На вузькому екрані «Адмінка» переїжджає в мобільне меню, бо в шапці для неї немає місця
function renderMobileAdminLink(isAdmin) {
  const nav = document.getElementById("mobile-nav");
  nav.querySelector("[data-admin-link]")?.remove();
  if (isAdmin) nav.insertAdjacentHTML("beforeend", `<a href="admin/" data-admin-link>Адмінка</a>`);
}

function renderAccount() {
  const box = document.getElementById("account");
  renderMobileAdminLink(state.user?.role === "admin");
  if (!state.user) {
    box.innerHTML = `
      <a class="account__link" href="${loginUrl()}">Увійти</a>
      <a class="btn btn--small" href="register.html">Зареєструватися</a>`;
    return;
  }
  const firstName = state.user.full_name.split(" ")[0];
  box.innerHTML = `
    ${state.user.role === "admin" ? `<a class="account__link account__admin" href="admin/">Адмінка</a>` : ""}
    <a class="account__link account__name" href="cabinet.html" title="${escapeHtml(state.user.email)}">${escapeHtml(firstName)}</a>
    <button class="btn btn--small" type="button" id="logout">Вийти</button>`;
  document.getElementById("logout").addEventListener("click", logout);
}

async function logout() {
  try { await api.post("/auth/logout"); } catch { /* токен уже недійсний — нічого страшного */ }
  clearToken();
  window.location.href = "./";
}

async function loadUser() {
  if (!getToken()) return null;
  try {
    return await api.get("/users/me");
  } catch {
    return null; // недійсний токен api.js уже прибрав
  }
}

/**
 * Ініціалізує шапку й завантажує користувача. Сторінка спершу підписується на події,
 * потім викликає initLayout() — після цього прийде подія user:ready.
 */
export async function initLayout() {
  markActiveNav();
  initMobileNav();
  state.user = await loadUser();
  renderAccount();

  document.addEventListener("auth:expired", () => {
    state.user = null;
    renderAccount();
  });
  document.dispatchEvent(new CustomEvent("user:ready", { detail: state.user }));
}
