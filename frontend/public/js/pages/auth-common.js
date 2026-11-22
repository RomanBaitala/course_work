/** Спільне для сторінок входу й реєстрації: безпечна адреса повернення та показ помилок. */

/** Повертає лише відносну адресу цього ж сайту — щоб посилання ?next= не вело на чужий сайт. */
export function nextUrl(fallback = "cabinet.html") {
  const next = new URLSearchParams(window.location.search).get("next");
  if (!next || next.includes("//") || next.includes(":") || next.startsWith("/")) return fallback;
  return next;
}

export function showError(message) {
  const el = document.getElementById("form-error");
  el.textContent = message;
  el.hidden = !message;
}

/** Переносить ?next= на посилання між входом і реєстрацією. */
export function keepNext(linkId) {
  const next = new URLSearchParams(window.location.search).get("next");
  if (next) document.getElementById(linkId).href += `?next=${encodeURIComponent(next)}`;
}
