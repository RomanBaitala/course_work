/** Дрібні спільні утиліти інтерфейсу. */

const money = new Intl.NumberFormat("uk-UA", { maximumFractionDigits: 0 });
const dateFmt = new Intl.DateTimeFormat("uk-UA", { day: "numeric", month: "long" });

export const formatMoney = (value) => `${money.format(value)} грн`;
export const formatNumber = (value) => money.format(value);
export const formatDate = (iso) => dateFmt.format(new Date(iso + "T00:00:00"));

/** Дата у форматі YYYY-MM-DD за місцевим часом. */
export function isoDate(date) {
  const local = new Date(date.getTime() - date.getTimezoneOffset() * 60000);
  return local.toISOString().slice(0, 10);
}

export function addDays(iso, days) {
  const d = new Date(iso + "T00:00:00");
  d.setDate(d.getDate() + days);
  return isoDate(d);
}

/** Безпечне екранування тексту для вставки в HTML-шаблони. */
export function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (ch) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[ch]);
}

let toastTimer;
export function toast(message, kind = "info") {
  const el = document.getElementById("toast");
  el.textContent = message;
  el.dataset.kind = kind;
  el.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { el.hidden = true; }, 4000);
}

// Назви категорій і зручностей беруться з довідників БД (див. dictionaries.js)
export { AMENITY_LABELS, ROOM_TYPE_LABELS } from "./dictionaries.js";

export function nightsBetween(checkIn, checkOut) {
  return Math.round((new Date(checkOut) - new Date(checkIn)) / 86400000);
}

export function plural(n, one, few, many) {
  const mod10 = n % 10, mod100 = n % 100;
  if (mod10 === 1 && mod100 !== 11) return one;
  if (mod10 >= 2 && mod10 <= 4 && (mod100 < 10 || mod100 >= 20)) return few;
  return many;
}
