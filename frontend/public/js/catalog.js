/**
 * Каталог номерів: категорії, фільтри та пошук вільних номерів на дати з форми пошуку.
 * Фільтрація виконується на сервері (GET /rooms), сторінка лише формує параметри.
 */

import { api } from "./api.js";
import { openBooking } from "./booking.js";
import { state } from "./state.js";
import {
  AMENITY_LABELS, ROOM_TYPE_LABELS, escapeHtml, formatDate, formatMoney, nightsBetween, plural,
} from "./ui.js";

const filters = {
  room_type: "",
  max_price: "",
  amenities: new Set(),
};

const els = {};
let shownRooms = new Map();

export function initCatalog() {
  els.tabs = document.getElementById("room-type-tabs");
  els.maxPrice = document.getElementById("filter-max-price");
  els.amenities = document.getElementById("filter-amenities");
  els.summary = document.getElementById("catalog-summary");
  els.list = document.getElementById("room-list");

  els.amenities.innerHTML = Object.entries(AMENITY_LABELS)
    .map(([value, label]) => `
      <label class="chip">
        <input type="checkbox" value="${value}">
        <span>${label}</span>
      </label>`)
    .join("");

  els.tabs.addEventListener("click", (e) => {
    const button = e.target.closest("button[data-type]");
    if (!button) return;
    filters.room_type = button.dataset.type;
    for (const b of els.tabs.querySelectorAll("button")) {
      b.setAttribute("aria-pressed", String(b === button));
    }
    loadRooms();
  });

  let priceTimer;
  els.maxPrice.addEventListener("input", () => {
    clearTimeout(priceTimer);
    priceTimer = setTimeout(() => { filters.max_price = els.maxPrice.value; loadRooms(); }, 350);
  });

  els.amenities.addEventListener("change", (e) => {
    if (e.target.checked) filters.amenities.add(e.target.value);
    else filters.amenities.delete(e.target.value);
    loadRooms();
  });

  els.list.addEventListener("click", (e) => {
    if (e.target.closest("[data-reset-filters]")) resetFilters();
    const bookButton = e.target.closest("[data-book]");
    if (bookButton) openBooking(shownRooms.get(bookButton.dataset.book));
  });

  document.addEventListener("search:changed", loadRooms);
  document.addEventListener("booking:created", loadRooms);
  loadRooms();
}

/** Встановлює категорію з інших секцій (напр. з пакетів) і перезавантажує каталог. */
export function setRoomType(type) {
  filters.room_type = type;
  for (const b of els.tabs.querySelectorAll("button")) b.setAttribute("aria-pressed", String(b.dataset.type === type));
  loadRooms();
}

function resetFilters() {
  filters.room_type = "";
  filters.max_price = "";
  filters.amenities.clear();
  els.maxPrice.value = "";
  for (const input of els.amenities.querySelectorAll("input")) input.checked = false;
  for (const b of els.tabs.querySelectorAll("button")) b.setAttribute("aria-pressed", String(b.dataset.type === ""));
  loadRooms();
}

function buildQuery() {
  const { check_in, check_out, guests } = state.search;
  const params = new URLSearchParams();
  if (filters.room_type) params.set("room_type", filters.room_type);
  if (filters.max_price) params.set("max_price", filters.max_price);
  if (guests) params.set("capacity", guests);
  for (const a of filters.amenities) params.append("amenity", a);
  if (check_in && check_out) {
    params.set("check_in", check_in);
    params.set("check_out", check_out);
  }
  return params;
}

let requestId = 0;

async function loadRooms() {
  const current = ++requestId;
  els.list.setAttribute("aria-busy", "true");
  try {
    // кілька amenity → повторювані параметри, тому рядок запиту формуємо вручну
    const rooms = await api.get(`/rooms?${buildQuery()}`);
    if (current !== requestId) return; // відповідь на застарілий запит
    render(rooms);
  } catch (e) {
    els.summary.textContent = "";
    els.list.innerHTML = `<p class="empty">Не вдалося завантажити номери: ${escapeHtml(e.message)}</p>`;
  } finally {
    els.list.removeAttribute("aria-busy");
  }
}

function render(rooms) {
  const { check_in, check_out, guests } = state.search;
  const nights = nightsBetween(check_in, check_out);

  els.summary.textContent =
    `${formatDate(check_in)} – ${formatDate(check_out)}, ${nights} ${plural(nights, "ніч", "ночі", "ночей")}, ` +
    `для ${guests} ${plural(guests, "гостя", "гостей", "гостей")}. ` +
    `Вільних номерів: ${rooms.length}.`;

  if (!rooms.length) {
    els.list.innerHTML = `
      <div class="empty">
        <p>На ці дати немає вільних номерів із такими умовами.
        Змініть дати пошуку або приберіть частину фільтрів.</p>
        <button class="btn" type="button" data-reset-filters>Скинути фільтри</button>
      </div>`;
    return;
  }

  shownRooms = new Map(rooms.map((r) => [r.id, r]));
  els.list.innerHTML = rooms.map((room) => roomCard(room, nights)).join("");
}

function roomCard(room, nights) {
  const photo = room.photo_urls[0];
  const amenities = room.amenities.map((a) => AMENITY_LABELS[a] || a).join(", ");
  return `
    <article class="room-card" data-room-id="${escapeHtml(room.id)}">
      <div class="room-card__photo" ${photo ? `style="background-image:url('${escapeHtml(photo)}')"` : ""}></div>
      <div class="room-card__body">
        <h3 class="room-card__title">${ROOM_TYPE_LABELS[room.room_type] || room.room_type}, номер ${escapeHtml(room.room_number)}</h3>
        <p class="room-card__meta">До ${room.capacity} ${plural(room.capacity, "гостя", "гостей", "гостей")}</p>
        <p class="room-card__desc">${escapeHtml(room.description)}</p>
        <p class="room-card__amenities">${escapeHtml(amenities)}</p>
      </div>
      <div class="room-card__price">
        <p><strong>${formatMoney(room.base_price_per_night)}</strong> за ніч</p>
        <p class="room-card__total">${formatMoney(room.base_price_per_night * nights)} за ${nights} ${plural(nights, "ніч", "ночі", "ночей")}, без послуг і знижок</p>
        <button class="btn btn--primary room-card__book" type="button" data-book="${escapeHtml(room.id)}">Забронювати</button>
      </div>
    </article>`;
}
