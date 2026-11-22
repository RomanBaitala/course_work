/**
 * Адміністрування: усі бронювання готелю та зміна їх статусів.
 * Кнопки дій беруться з allowed_actions (їх визначає State на сервері), тому
 * недопустимі переходи — напр. заселити скасоване бронювання — у таблиці не з'являються.
 */

import { api } from "../api.js";
import { adminReady } from "./nav.js";
import {
  ROOM_TYPE_LABELS, escapeHtml, formatDate, formatMoney, formatNumber, isoDate, plural, toast,
} from "../ui.js";

const PAGE_SIZE = 40;

const STATUS_LABELS = {
  created: "Очікує підтвердження",
  confirmed: "Підтверджено",
  checked_in: "Проживає",
  checked_out: "Завершено",
  cancelled: "Скасовано",
};

// дія State-машини → цільовий статус для PATCH /admin/bookings/{id}/status
const ACTIONS = {
  confirm: { label: "Підтвердити", status: "confirmed", done: "Бронювання підтверджено" },
  check_in: { label: "Заселити", status: "checked_in", done: "Гостя заселено" },
  check_out: { label: "Виселити", status: "checked_out", done: "Гостя виселено" },
  cancel: { label: "Скасувати", status: "cancelled", done: "Бронювання скасовано", danger: true },
};

const ACTIVE = new Set(["created", "confirmed", "checked_in"]);

let all = [];
let statusFilter = "active";
let quickFilter = null;
let query = "";
let limit = PAGE_SIZE;
const today = isoDate(new Date());

const body = document.getElementById("bookings-body");
const tabs = document.getElementById("status-tabs");

document.getElementById("today-label").textContent =
  `Сьогодні ${new Intl.DateTimeFormat("uk-UA", { weekday: "long", day: "numeric", month: "long" }).format(new Date())}`;

tabs.addEventListener("click", (e) => {
  const button = e.target.closest("button[data-status]");
  if (!button) return;
  setStatus(button.dataset.status);
});

document.querySelector(".today").addEventListener("click", (e) => {
  const button = e.target.closest("[data-quick]");
  if (!button) return;
  const quick = button.dataset.quick;
  if (quick === "arrivals" || quick === "departures") {
    setStatus("all");
    quickFilter = quick;
  } else {
    setStatus(quick);
  }
  render();
});

let searchTimer;
document.getElementById("search").addEventListener("input", (e) => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => { query = e.target.value.trim().toLowerCase(); limit = PAGE_SIZE; render(); }, 200);
});

document.getElementById("show-more").addEventListener("click", () => { limit += PAGE_SIZE; render(); });

body.addEventListener("click", onAction);

function setStatus(status) {
  statusFilter = status;
  quickFilter = null;
  limit = PAGE_SIZE;
  for (const b of tabs.querySelectorAll("button")) b.setAttribute("aria-pressed", String(b.dataset.status === status));
  render();
}

async function load() {
  try {
    all = await api.get("/admin/bookings");
  } catch (e) {
    body.innerHTML = `<tr><td colspan="6" class="empty">Не вдалося завантажити бронювання: ${escapeHtml(e.message)}</td></tr>`;
    return;
  }
  renderKpi();
  render();
}

function renderKpi() {
  const count = (fn) => formatNumber(all.filter(fn).length);
  document.getElementById("kpi-created").textContent = count((b) => b.status === "created");
  document.getElementById("kpi-arrivals").textContent = count(isArrival);
  document.getElementById("kpi-departures").textContent = count(isDeparture);
  document.getElementById("kpi-inhouse").textContent = count((b) => b.status === "checked_in");
}

const isArrival = (b) => b.check_in_date === today && (b.status === "created" || b.status === "confirmed");
const isDeparture = (b) => b.check_out_date === today && b.status === "checked_in";

function filtered() {
  let list = all.filter((b) =>
    statusFilter === "all" || (statusFilter === "active" ? ACTIVE.has(b.status) : b.status === statusFilter));
  if (quickFilter === "arrivals") list = list.filter(isArrival);
  if (quickFilter === "departures") list = list.filter(isDeparture);
  if (query) {
    list = list.filter((b) =>
      `${b.guest.full_name} ${b.guest.email} ${b.room.room_number}`.toLowerCase().includes(query));
  }
  // активні — найближчі заїзди першими; історія — найновіші першими
  const ascending = statusFilter === "active" || ACTIVE.has(statusFilter);
  return list.sort((a, b) => ascending
    ? a.check_in_date.localeCompare(b.check_in_date)
    : b.check_in_date.localeCompare(a.check_in_date));
}

function render() {
  const list = filtered();
  document.getElementById("result-count").textContent =
    `${list.length} ${plural(list.length, "бронювання", "бронювання", "бронювань")}`;
  document.getElementById("show-more").hidden = list.length <= limit;

  if (!list.length) {
    body.innerHTML = `<tr><td colspan="6"><p class="empty">Бронювань з такими умовами немає.</p></td></tr>`;
    return;
  }
  body.innerHTML = list.slice(0, limit).map(row).join("");
}

function row(b) {
  const actions = b.allowed_actions
    .filter((a) => ACTIONS[a])
    .map((a) => `<button class="btn btn--small ${ACTIONS[a].danger ? "btn--danger" : a === "confirm" || a === "check_in" ? "btn--primary" : ""}"
      type="button" data-action="${a}" data-id="${escapeHtml(b.id)}">${ACTIONS[a].label}</button>`)
    .join("");
  const services = b.services.length ? `${b.services.length} ${plural(b.services.length, "послуга", "послуги", "послуг")}` : "";
  return `
    <tr>
      <td>
        <span class="cell-main">${escapeHtml(b.guest.full_name)}</span>
        <span class="cell-sub">${escapeHtml(b.guest.email)}</span>
      </td>
      <td>
        <span class="cell-main">${escapeHtml(b.room.room_number)}</span>
        <span class="cell-sub">${ROOM_TYPE_LABELS[b.room.room_type] || b.room.room_type}</span>
      </td>
      <td>
        <span class="cell-main">${formatDate(b.check_in_date)} – ${formatDate(b.check_out_date)}</span>
        <span class="cell-sub">${b.nights_count} ${plural(b.nights_count, "ніч", "ночі", "ночей")}${services ? `, ${services}` : ""}</span>
      </td>
      <td class="num">${formatMoney(b.total_price)}</td>
      <td><span class="status status--${b.status}">${STATUS_LABELS[b.status] || b.status}</span></td>
      <td class="actions"><div class="actions__row">${actions}</div></td>
    </tr>`;
}

let confirmTimer;

async function onAction(e) {
  const button = e.target.closest("[data-action]");
  if (!button) return;
  const action = ACTIONS[button.dataset.action];

  // Скасування — у два натискання
  if (button.dataset.action === "cancel" && button.dataset.confirm !== "1") {
    button.dataset.confirm = "1";
    button.textContent = "Так, скасувати";
    clearTimeout(confirmTimer);
    confirmTimer = setTimeout(() => { button.dataset.confirm = ""; button.textContent = action.label; }, 4000);
    return;
  }

  button.disabled = true;
  try {
    await api.patch(`/admin/bookings/${button.dataset.id}/status`, { status: action.status });
    const booking = all.find((b) => b.id === button.dataset.id);
    const extra = button.dataset.action === "check_out" && booking
      ? ` Гостю нараховано ${formatNumber(booking.earned_bonus_points)} бонусів.`
      : " Гостю надіслано сповіщення.";
    toast(`${action.done}.${extra}`, "success");
    await load();
  } catch (err) {
    toast(err.message, "error");
    button.disabled = false;
  }
}

adminReady.then(load);
