/**
 * Секція «Пакети проживання»: готові набори послуг (GET /packages).
 * «Обрати номер» відкриває сторінку номерів з потрібною категорією і пакетом
 * у параметрах адреси, тож форма бронювання відкриється вже з ним.
 */

import { api } from "./api.js";
import { roomsUrl } from "./search.js";
import { state } from "./state.js";
import { ROOM_TYPE_LABELS, addDays, escapeHtml, formatMoney, nightsBetween, plural } from "./ui.js";

const PER_NIGHT_TYPES = new Set(["meal"]);

export async function initPackages() {
  const list = document.getElementById("package-list");
  let packages;
  try {
    packages = await api.get("/packages");
  } catch (e) {
    list.innerHTML = `<p class="empty">Не вдалося завантажити пакети: ${escapeHtml(e.message)}</p>`;
    return;
  }

  list.innerHTML = packages.map(packageCard).join("");
  list.addEventListener("click", (e) => {
    const button = e.target.closest("[data-package]");
    if (button) choosePackage(packages.find((p) => p.code === button.dataset.package));
  });
}

function packageCard(p) {
  const rooms = Object.keys(ROOM_TYPE_LABELS)
    .filter((t) => p.room_types.includes(t))
    .map((t) => ROOM_TYPE_LABELS[t])
    .join(", ");
  const services = p.services.map((s) => `
    <li><span>${escapeHtml(s.name)}</span>
      <span>${formatMoney(s.price)} ${PER_NIGHT_TYPES.has(s.service_type) ? "за ніч" : "разово"}</span></li>`).join("");
  return `
    <article class="package">
      <h3 class="package__title">${escapeHtml(p.title)}</h3>
      <p class="package__desc">${escapeHtml(p.description)}</p>
      <ul class="package__services">${services}</ul>
      <p class="muted">Номери: ${rooms}. ${p.min_nights > 1 ? `Від ${p.min_nights} ночей.` : "Від 1 ночі."}</p>
      <p class="package__price">Послуги пакета за ${p.min_nights} ${plural(p.min_nights, "ніч", "ночі", "ночей")}:
        <strong>${formatMoney(p.services_price)}</strong></p>
      <button class="btn btn--primary" type="button" data-package="${escapeHtml(p.code)}">Обрати номер</button>
    </article>`;
}

/** Переходить до номерів: потрібна категорія, достатньо ночей, пакет — у параметрах адреси. */
function choosePackage(p) {
  const { check_in, check_out } = state.search;
  const extra = { package: p.code };
  if (nightsBetween(check_in, check_out) < p.min_nights) extra.check_out = addDays(check_in, p.min_nights);
  // одна дозволена категорія — показуємо лише її, кілька — усі
  if (p.room_types.length === 1) extra.room_type = p.room_types[0];
  window.location.href = roomsUrl(extra);
}
