/**
 * Сесія входу в браузері: токен зберігається в localStorage і додається
 * до кожного запиту до API в заголовку Authorization: Bearer <token>.
 */

const TOKEN_KEY = "brama.token";

export function getToken() {
  try { return localStorage.getItem(TOKEN_KEY); } catch { return null; }
}

export function setToken(token) {
  try { localStorage.setItem(TOKEN_KEY, token); } catch { /* приватний режим браузера */ }
}

export function clearToken() {
  try { localStorage.removeItem(TOKEN_KEY); } catch { /* приватний режим браузера */ }
}

/** Адреса сторінки входу, після якого користувача повернуть на поточну сторінку. */
export function loginUrl(base = "login.html") {
  const next = window.location.pathname.split("/").pop() + window.location.search;
  return `${base}?next=${encodeURIComponent(next || "./")}`;
}
