/**
 * Спільне для сторінок адміністрування: перевірка входу та ролі,
 * поточний розділ у навігації, ім'я адміністратора й кнопка «Вийти».
 *
 * Сторінки чекають на adminReady перед завантаженням даних:
 *   • не увійшов — перехід на admin/login.html (з поверненням назад);
 *   • увійшов, але не адміністратор — повідомлення без даних.
 */

import { api } from "../api.js";
import { clearToken, getToken, loginUrl } from "../session.js";
import { escapeHtml } from "../ui.js";

const page = document.body.dataset.page;
document.querySelector(`.admin-nav [data-nav="${page}"]`)?.setAttribute("aria-current", "page");

async function logout() {
  try { await api.post("/auth/logout"); } catch { /* сесія вже недійсна */ }
  clearToken();
  window.location.href = "login.html";
}

function renderAdmin(user) {
  const box = document.createElement("div");
  box.className = "admin-nav__user";
  box.innerHTML = `
    <span>${escapeHtml(user.full_name.split(" (")[0])}</span>
    <button type="button" class="admin-nav__logout">Вийти</button>`;
  box.querySelector("button").addEventListener("click", logout);
  document.querySelector(".admin-nav__site").before(box);
}

function denyAccess() {
  document.getElementById("main").innerHTML = `
    <div class="empty">
      <p>Цей акаунт не має доступу до адміністрування. Увійдіть як адміністратор.</p>
      <a class="btn" href="login.html">Увійти іншим акаунтом</a>
    </div>`;
}

async function guard() {
  if (!getToken()) {
    window.location.replace(loginUrl("login.html"));
    return new Promise(() => {}); // сторінка йде на вхід — дані не вантажимо
  }
  let user;
  try {
    user = await api.get("/auth/me");
  } catch {
    window.location.replace(loginUrl("login.html"));
    return new Promise(() => {});
  }
  if (user.role !== "admin") {
    denyAccess();
    return new Promise(() => {});
  }
  renderAdmin(user);
  return user;
}

export const adminReady = guard();

// сесія завершилась під час роботи — повертаємо на вхід
document.addEventListener("auth:expired", () => window.location.replace(loginUrl("login.html")));
