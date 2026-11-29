/**
 * Особистий кабінет гостя: картка лояльності, історія бронювань із діями
 * (скасувати / продовжити — лише якщо їх дозволяє статус, поле allowed_actions)
 * рух бонусів (журнал нарахувань і списань) та сповіщення, які надіслав сервер.
 */

import { api } from "./api.js";
import { loginUrl } from "./session.js";
import { state } from "./state.js";
import {
  ROOM_TYPE_LABELS, addDays, escapeHtml, formatDate, formatMoney, formatNumber, plural, toast,
} from "./ui.js";

const TIER_LABELS = { standard: "Standard", silver: "Silver", gold: "Gold", platinum: "Platinum" };

const STATUS = {
  created: { label: "Очікує підтвердження", group: "active" },
  confirmed: { label: "Підтверджено", group: "active" },
  checked_in: { label: "Ви проживаєте", group: "active" },
  checked_out: { label: "Завершено", group: "done" },
  cancelled: { label: "Скасовано", group: "cancelled" },
};

let bookings = [];
let filter = "active";
const els = {};

export function initCabinet() {
  els.loyalty = document.getElementById("loyalty-card");
  els.tabs = document.getElementById("history-tabs");
  els.list = document.getElementById("history-list");
  els.notifications = document.getElementById("notifications-list");
  els.ledger = document.getElementById("bonus-history");

  els.tabs.addEventListener("click", (e) => {
    const button = e.target.closest("button[data-filter]");
    if (!button) return;
    filter = button.dataset.filter;
    for (const b of els.tabs.querySelectorAll("button")) b.setAttribute("aria-pressed", String(b === button));
    renderHistory();
  });

  els.list.addEventListener("click", onHistoryClick);
  els.list.addEventListener("submit", onExtendSubmit);

  document.addEventListener("user:ready", loadCabinet);
  document.addEventListener("booking:created", loadCabinet);
}

async function loadCabinet() {
  if (!state.user) {
    window.location.replace(loginUrl());
    return;
  }
  try {
    const [user, loyalty, history, notifications, ledger] = await Promise.all([
      api.get("/users/me"),
      api.get("/users/me/loyalty"),
      api.get("/bookings/my"),
      api.get("/users/me/notifications?limit=50"),
      api.get("/users/me/bonus-history?limit=50"),
    ]);
    Object.assign(state.user, user);
    bookings = history.sort((a, b) => b.check_in_date.localeCompare(a.check_in_date));
    renderLoyalty(loyalty);
    renderHistory();
    renderNotifications(notifications);
    renderLedger(ledger);
  } catch (e) {
    els.list.innerHTML = `<p class="empty">Не вдалося завантажити кабінет: ${escapeHtml(e.message)}</p>`;
  }
}

function renderLoyalty(l) {
  let progress = "У вас найвищий рівень програми.";
  if (l.next_tier && l.stays_to_next_tier > 0) {
    progress = `Ще ${l.stays_to_next_tier} ${plural(l.stays_to_next_tier, "проживання", "проживання", "проживань")} до рівня ${TIER_LABELS[l.next_tier]}.`;
  } else if (l.next_tier) {
    progress = `Рівень ${TIER_LABELS[l.next_tier]} буде присвоєно після наступного виселення.`;
  }
  els.loyalty.innerHTML = `
    <p class="loyalty__name">${escapeHtml(state.user.full_name)}</p>
    <p class="loyalty__tier">Картка ${TIER_LABELS[l.loyalty_tier] || l.loyalty_tier}</p>
    <p class="loyalty__points"><strong>${formatNumber(l.bonus_points)}</strong> бонусів</p>
    <dl class="loyalty__facts">
      <div><dt>Знижка на проживання</dt><dd>${l.discount_percent}%</dd></div>
      <div><dt>Кешбек бонусами</dt><dd>${l.cashback_percent}%</dd></div>
      <div><dt>Завершених проживань</dt><dd>${l.completed_stays}</dd></div>
    </dl>
    <p class="loyalty__progress">${progress} 1 бонус = 1 грн при оплаті бронювання.</p>`;
}

function renderHistory() {
  const visible = bookings.filter((b) => filter === "all" || STATUS[b.status]?.group === filter);
  const counts = { active: 0, done: 0, cancelled: 0, all: bookings.length };
  for (const b of bookings) counts[STATUS[b.status]?.group] += 1;
  for (const button of els.tabs.querySelectorAll("button")) {
    button.querySelector("span").textContent = counts[button.dataset.filter];
  }

  if (!visible.length) {
    els.list.innerHTML = filter === "active"
      ? `<div class="empty"><p>Активних бронювань немає.</p><a class="btn" href="rooms.html">Обрати номер</a></div>`
      : `<p class="empty">Тут поки порожньо.</p>`;
    return;
  }
  els.list.innerHTML = visible.map(historyItem).join("");
}

function historyItem(b) {
  const status = STATUS[b.status] || { label: b.status };
  const services = b.services.map((s) => s.name).join(", ");
  const actions = [];
  if (b.allowed_actions.includes("extend")) {
    actions.push(`<button class="btn" type="button" data-extend="${b.id}">Продовжити</button>`);
  }
  if (b.allowed_actions.includes("cancel")) {
    actions.push(`<button class="btn btn--danger" type="button" data-cancel="${b.id}">Скасувати</button>`);
  }

  return `
    <article class="stay" data-id="${escapeHtml(b.id)}">
      <div class="stay__main">
        <p class="stay__dates">${formatDate(b.check_in_date)} – ${formatDate(b.check_out_date)},
          ${b.nights_count} ${plural(b.nights_count, "ніч", "ночі", "ночей")}</p>
        <h3 class="stay__room">${ROOM_TYPE_LABELS[b.room.room_type] || b.room.room_type}, номер ${escapeHtml(b.room.room_number)}</h3>
        ${services ? `<p class="muted">${escapeHtml(services)}</p>` : ""}
      </div>
      <div class="stay__side">
        <span class="status status--${b.status}">${status.label}</span>
        <p class="stay__price">${formatMoney(b.total_price)}</p>
        ${b.used_bonus_points ? `<p class="muted">оплачено бонусами: ${formatNumber(b.used_bonus_points)}</p>` : ""}
        ${b.status === "checked_out" ? `<p class="muted">нараховано бонусів: ${formatNumber(b.earned_bonus_points)}</p>` : ""}
      </div>
      ${actions.length ? `<div class="stay__actions">${actions.join("")}</div>` : ""}
    </article>`;
}

let confirmTimer;

async function onHistoryClick(e) {
  const cancelBtn = e.target.closest("[data-cancel]");
  if (cancelBtn) {
    // Скасування — у два натискання, щоб не скасувати випадково
    if (cancelBtn.dataset.confirm !== "1") {
      cancelBtn.dataset.confirm = "1";
      cancelBtn.textContent = "Так, скасувати";
      clearTimeout(confirmTimer);
      confirmTimer = setTimeout(() => { cancelBtn.dataset.confirm = ""; cancelBtn.textContent = "Скасувати"; }, 4000);
      return;
    }
    cancelBtn.disabled = true;
    try {
      const result = await api.patch(`/bookings/${cancelBtn.dataset.cancel}/cancel`);
      toast(result.refunded_bonus_points
        ? `Бронювання скасовано. На рахунок повернено ${formatNumber(result.refunded_bonus_points)} бонусів.`
        : "Бронювання скасовано.", "success");
      document.dispatchEvent(new CustomEvent("booking:created")); // оновити каталог і кабінет
    } catch (err) {
      toast(err.message, "error");
      cancelBtn.disabled = false;
    }
    return;
  }

  const extendBtn = e.target.closest("[data-extend]");
  if (extendBtn) {
    const booking = bookings.find((b) => b.id === extendBtn.dataset.extend);
    const item = extendBtn.closest(".stay");
    if (item.querySelector(".extend-form")) return;
    item.insertAdjacentHTML("beforeend", `
      <form class="extend-form" data-id="${booking.id}">
        <label class="field">
          <span>Нова дата виїзду</span>
          <input type="date" name="new_check_out_date" required
            min="${addDays(booking.check_out_date, 1)}" value="${addDays(booking.check_out_date, 1)}">
        </label>
        <button class="btn btn--primary" type="submit">Продовжити проживання</button>
        <button class="btn" type="button" data-extend-cancel>Не треба</button>
      </form>`);
    return;
  }

  if (e.target.closest("[data-extend-cancel]")) e.target.closest(".extend-form").remove();
}

async function onExtendSubmit(e) {
  e.preventDefault();
  const form = e.target;
  const date = form.elements.new_check_out_date.value;
  form.querySelector("[type=submit]").disabled = true;
  try {
    const b = await api.patch(`/bookings/${form.dataset.id}/extend`, { new_check_out_date: date });
    toast(`Проживання продовжено до ${formatDate(b.check_out_date)}. Нова сума: ${formatMoney(b.total_price)}.`, "success");
    document.dispatchEvent(new CustomEvent("booking:created"));
  } catch (err) {
    toast(err.message, "error");
    form.querySelector("[type=submit]").disabled = false;
  }
}

const NOTES_PAGE = 5;
const CHANNEL_LABELS = { email: "лист", sms: "SMS" };
const sentAtFormat = new Intl.DateTimeFormat("uk-UA", { day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" });

function renderNotifications(list, shown = NOTES_PAGE) {
  if (!list.length) {
    els.notifications.innerHTML = `<li class="muted">Сповіщень поки немає. Вони з'являються після бронювання, підтвердження, заселення чи скасування.</li>`;
    return;
  }
  const rest = list.length - shown;
  els.notifications.innerHTML = list.slice(0, shown).map((n) => `
      <li class="note note--${escapeHtml(n.event_type)}">
        <p class="note__meta">
          <time datetime="${escapeHtml(n.sent_at)}">${sentAtFormat.format(new Date(n.sent_at))}</time>,
          ${n.channels.map((c) => CHANNEL_LABELS[c] || c).join(" і ")}
        </p>
        <p class="note__subject">${escapeHtml(n.subject)}</p>
        <p class="note__text">${escapeHtml(n.message)}</p>
      </li>`).join("")
    + (rest > 0
      ? `<li class="notes__more"><button class="link-button" type="button">Показати ще ${Math.min(rest, NOTES_PAGE)}</button></li>`
      : "");
  els.notifications.querySelector(".notes__more button")
    ?.addEventListener("click", () => renderNotifications(list, shown + NOTES_PAGE));
}

const LEDGER_PAGE = 5;
const OPERATION_LABELS = { earned: "Кешбек", spent: "Оплата бронювання", refunded: "Повернення після скасування" };
const ledgerDateFormat = new Intl.DateTimeFormat("uk-UA", { day: "numeric", month: "long", year: "numeric" });

function renderLedger(list, shown = LEDGER_PAGE) {
  if (!list.length) {
    els.ledger.innerHTML = `<li class="muted">Операцій з бонусами ще не було. Кешбек нараховується після виселення.</li>`;
    return;
  }
  const rooms = Object.fromEntries(bookings.map((b) => [b.id, b.room.room_number]));
  const rest = list.length - shown;
  els.ledger.innerHTML = list.slice(0, shown).map((t) => {
    const room = rooms[t.booking_id] ? `, номер ${escapeHtml(rooms[t.booking_id])}` : "";
    const sign = t.points > 0 ? "+" : "\u2212";
    return `
      <li class="ledger__item">
        <p class="ledger__what">${OPERATION_LABELS[t.operation] || escapeHtml(t.operation)}${room}</p>
        <p class="ledger__points ledger__points--${escapeHtml(t.operation)}">${sign}${formatNumber(Math.abs(t.points))}</p>
        <p class="ledger__meta"><time datetime="${escapeHtml(t.created_at)}">${ledgerDateFormat.format(new Date(t.created_at))}</time></p>
        <p class="ledger__meta ledger__balance">залишок ${formatNumber(t.balance_after)}</p>
      </li>`;
  }).join("")
    + (rest > 0
      ? `<li class="ledger__more"><button class="link-button" type="button">Показати ще ${Math.min(rest, LEDGER_PAGE)}</button></li>`
      : "");
  els.ledger.querySelector(".ledger__more button")
    ?.addEventListener("click", () => renderLedger(list, shown + LEDGER_PAGE));
}
