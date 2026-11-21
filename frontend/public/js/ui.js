/** Дрібні спільні утиліти інтерфейсу. */

const money = new Intl.NumberFormat("uk-UA", { maximumFractionDigits: 0 });
const dateFmt = new Intl.DateTimeFormat("uk-UA", { day: "numeric", month: "long" });

export const formatMoney = (value) => `${money.format(value)} грн`;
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
