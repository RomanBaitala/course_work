/**
 * Форма бронювання у модальному вікні.
 * Вартість рахує сервер (POST /bookings/quote): послуги, тариф, бонуси — сторінка лише
 * показує чек. Бронювання створюється тим самим тілом запиту (POST /bookings).
 */

import { api } from "./api.js";
import { loginUrl } from "./session.js";
import { state } from "./state.js";
import {
  ROOM_TYPE_LABELS, addDays, escapeHtml, formatDate, formatMoney, formatNumber, isoDate, plural, toast,
} from "./ui.js";

const PER_NIGHT_TYPES = new Set(["meal"]);

let dialog, form, room;
let services = [];
let packages = [];
let quoteTimer;
let quoteId = 0;

export async function initBooking() {
  dialog = document.getElementById("booking-dialog");
  form = document.getElementById("booking-form");

  form.addEventListener("input", scheduleQuote);
  form.addEventListener("change", (e) => {
    if (e.target.name === "mode") syncMode();
    if (e.target.name === "check_in") syncCheckOutMin();
    scheduleQuote();
  });
  form.addEventListener("submit", submitBooking);
  dialog.querySelector("[data-close]").addEventListener("click", () => dialog.close());
  dialog.addEventListener("click", (e) => { if (e.target === dialog) dialog.close(); });

  try {
    [services, packages] = await Promise.all([api.get("/services"), api.get("/packages")]);
  } catch (e) {
    toast(`Не вдалося завантажити послуги: ${e.message}`, "error");
  }
}

/** Відкриває форму для номера з каталогу з датами з форми пошуку. */
export function openBooking(selectedRoom) {
  if (!state.user) {
    // після входу користувача повернуть на цю ж сторінку з тими самими датами
    window.location.href = loginUrl();
    return;
  }
  room = selectedRoom;

  document.getElementById("booking-title").textContent =
    `${ROOM_TYPE_LABELS[room.room_type] || room.room_type}, номер ${room.room_number}`;
  document.getElementById("booking-subtitle").textContent =
    `${formatMoney(room.base_price_per_night)} за ніч, до ${room.capacity} ${plural(room.capacity, "гостя", "гостей", "гостей")}`;

  const today = isoDate(new Date());
  form.reset();
  form.elements.check_in.min = today;
  form.elements.check_in.value = state.search.check_in;
  form.elements.check_out.value = state.search.check_out;
  syncCheckOutMin();

  renderServices();
  renderPackages();
  renderBonus();
  preselectPackage();
  syncMode();

  dialog.showModal();
  requestQuote();
}

function syncCheckOutMin() {
  const { check_in, check_out } = form.elements;
  check_out.min = addDays(check_in.value, 1);
  if (check_out.value <= check_in.value) check_out.value = addDays(check_in.value, 1);
}

function syncMode() {
  const isPackage = form.elements.mode.value === "package";
  document.getElementById("booking-services").hidden = isPackage;
  document.getElementById("booking-packages").hidden = !isPackage;
}

function renderServices() {
  document.getElementById("booking-services").innerHTML = services.map((s) => `
    <label class="option">
      <input type="checkbox" name="service_ids" value="${escapeHtml(s.id)}">
      <span class="option__text">
        <span class="option__name">${escapeHtml(s.name)}</span>
        <span class="option__hint">${escapeHtml(s.description || "")}</span>
      </span>
      <span class="option__price">${formatMoney(s.price)} ${PER_NIGHT_TYPES.has(s.service_type) ? "за ніч" : "разово"}</span>
    </label>`).join("");
}

/** Пакет, обраний у секції «Пакети», підставляється, якщо він доступний для цього номера. */
function preselectPackage() {
  const radio = state.preferredPackage &&
    form.querySelector(`input[name="package_code"][value="${state.preferredPackage}"]`);
  if (!radio) return;
  radio.checked = true;
  form.querySelector('input[name="mode"][value="package"]').checked = true;
}

function renderPackages() {
  const available = packages.filter((p) => p.room_types.includes(room.room_type));
  const box = document.getElementById("booking-packages");
  box.innerHTML = available.length
    ? available.map((p, i) => `
      <label class="option">
        <input type="radio" name="package_code" value="${escapeHtml(p.code)}" ${i === 0 ? "checked" : ""}>
        <span class="option__text">
          <span class="option__name">${escapeHtml(p.title)}</span>
          <span class="option__hint">${escapeHtml(p.description)}
            ${p.min_nights > 1 ? `Від ${p.min_nights} ночей.` : ""}</span>
        </span>
      </label>`).join("")
    : `<p class="muted">Для цієї категорії номерів пакетів немає.</p>`;
  form.querySelector('[value="package"]').disabled = !available.length;
}

function renderBonus() {
  const balance = state.user.bonus_points;
  const input = form.elements.use_bonus_points;
  input.max = balance;
  input.disabled = balance <= 0;
  document.getElementById("bonus-balance").textContent =
    balance > 0 ? `На рахунку ${formatNumber(balance)} бонусів (1 бонус = 1 грн).` : "Бонусів на рахунку поки немає.";
}

function requestBody() {
  const fd = new FormData(form);
  const isPackage = fd.get("mode") === "package";
  return {
    room_id: room.id,
    check_in_date: fd.get("check_in"),
    check_out_date: fd.get("check_out"),
    service_ids: isPackage ? [] : fd.getAll("service_ids"),
    package_code: isPackage ? fd.get("package_code") : null,
    use_bonus_points: Number(fd.get("use_bonus_points")) || 0,
  };
}

function scheduleQuote() {
  clearTimeout(quoteTimer);
  quoteTimer = setTimeout(requestQuote, 250);
}

async function requestQuote() {
  const current = ++quoteId;
  const receipt = document.getElementById("booking-receipt");
  const submit = document.getElementById("booking-submit");
  try {
    const q = await api.post("/bookings/quote", requestBody());
    if (current !== quoteId) return;
    receipt.innerHTML = receiptHtml(q);
    submit.disabled = false;
    submit.textContent = `Забронювати за ${formatMoney(q.total)}`;
  } catch (e) {
    if (current !== quoteId) return;
    receipt.innerHTML = `<p class="form-error">${escapeHtml(e.message)}</p>`;
    submit.disabled = true;
    submit.textContent = "Забронювати";
  }
}

function receiptHtml(q) {
  const lines = q.receipt.map((l) => `
    <tr><td>${escapeHtml(l.title)}</td><td>${formatMoney(l.amount)}</td></tr>`).join("");
  const discount = Math.round((q.price_after_tariff - q.subtotal) * 100) / 100;
  return `
    <table class="receipt">
      <tbody>
        ${lines}
        <tr class="receipt__sub"><td>Разом</td><td>${formatMoney(q.subtotal)}</td></tr>
        ${discount ? `<tr><td>${escapeHtml(q.tariff)}</td><td>${discount > 0 ? "+" : "−"}${formatMoney(Math.abs(discount))}</td></tr>` : ""}
        ${q.bonus_used ? `<tr><td>Оплата бонусами</td><td>−${formatMoney(q.bonus_used)}</td></tr>` : ""}
      </tbody>
      <tfoot>
        <tr><td>До сплати</td><td>${formatMoney(q.total)}</td></tr>
      </tfoot>
    </table>
    <p class="muted">Тариф: ${escapeHtml(q.tariff)}. Після виселення нарахуємо
      ${formatNumber(q.bonus_to_earn)} бонусів.</p>`;
}

async function submitBooking(event) {
  event.preventDefault();
  const submit = document.getElementById("booking-submit");
  submit.disabled = true;
  try {
    const booking = await api.post("/bookings", requestBody());
    dialog.close();
    toast(
      `Номер ${booking.room.room_number} заброньовано на ${formatDate(booking.check_in_date)} – ` +
      `${formatDate(booking.check_out_date)}. Підтвердження надіслано на ${booking.guest.email}.`,
      "success",
    );
    Object.assign(state.user, booking.guest);
    state.preferredPackage = null;
    const url = new URL(window.location.href);
    url.searchParams.delete("package");
    history.replaceState(null, "", url);
    document.dispatchEvent(new CustomEvent("booking:created", { detail: booking }));
  } catch (e) {
    document.getElementById("booking-receipt").insertAdjacentHTML(
      "afterbegin", `<p class="form-error">${escapeHtml(e.message)}</p>`);
    submit.disabled = false;
  }
}
