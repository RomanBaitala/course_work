/**
 * Секція «Пакети проживання»: готові набори послуг (GET /packages).
 * «Обрати номер» переводить до каталогу з потрібною категорією і запам'ятовує пакет,
 * щоб форма бронювання відкрилась уже з ним.
 */

import { api } from "./api.js";
import { setRoomType } from "./catalog.js";
import { state } from "./state.js";
import { ROOM_TYPE_LABELS, addDays, escapeHtml, formatMoney, nightsBetween, plural, toast } from "./ui.js";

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

function choosePackage(p) {
  state.preferredPackage = p.code;

  // Якщо в пошуку замало ночей для пакета — подовжуємо дату виїзду
  const form = document.getElementById("search-form");
  const { check_in, check_out } = state.search;
  if (nightsBetween(check_in, check_out) < p.min_nights) {
    form.elements.check_out.value = addDays(check_in, p.min_nights);
    state.search.check_out = form.elements.check_out.value;
  }

  // Одна дозволена категорія — показуємо лише її, кілька — усі
  setRoomType(p.room_types.length === 1 ? p.room_types[0] : "");
  document.getElementById("rooms").scrollIntoView({ behavior: "smooth" });
  toast(`Оберіть номер: пакет «${p.title}» буде вже вибраний у формі бронювання.`);
}
