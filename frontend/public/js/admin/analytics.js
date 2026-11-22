/**
 * Адміністрування: аналітичні звіти за обраний період —
 * завантаженість (GET /admin/reports/occupancy), виручка (/financial)
 * та рейтинг постійних клієнтів (/clients).
 */

import { api } from "../api.js";
import { adminReady } from "./nav.js";
import { ROOM_TYPE_LABELS, escapeHtml, formatDate, formatMoney, formatNumber } from "../ui.js";
import { barList, columnChart } from "./charts.js";

// Палітра категорій (перевірена на розрізнення для людей з порушеннями кольорового зору)
const CATEGORY_COLORS = { economy: "#1f8a66", standard: "#b67a1c", deluxe: "#4d6fb3" };
const OCCUPANCY_COLOR = "#1e3b34";
const TIER_LABELS = { standard: "Standard", silver: "Silver", gold: "Gold", platinum: "Platinum" };

const form = document.getElementById("period-form");
const monthFmt = new Intl.DateTimeFormat("uk-UA", { month: "short" });
const monthLongFmt = new Intl.DateTimeFormat("uk-UA", { month: "long", year: "numeric" });

const monthLabel = (ym) => monthFmt.format(new Date(`${ym}-01T00:00:00`)).replace(".", "");
const monthLong = (ym) => monthLongFmt.format(new Date(`${ym}-01T00:00:00`));
const percent = (v) => `${formatNumber(Math.round(v))}%`;
const shortMoney = (v) => (v >= 1000 ? `${formatNumber(v / 1000)} тис.` : formatNumber(v));

function ym(date) {
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}`;
}

function setMonths(count) {
  const now = new Date();
  form.elements.to.value = ym(now);
  form.elements.from.value = ym(new Date(now.getFullYear(), now.getMonth() - count + 1, 1));
  for (const b of form.querySelectorAll("[data-months]")) b.setAttribute("aria-pressed", String(Number(b.dataset.months) === count));
}

function periodQuery() {
  const [y, m] = form.elements.to.value.split("-").map(Number);
  const end = new Date(y, m, 1); // перше число місяця після «по»
  return { date_from: `${form.elements.from.value}-01`, date_to: `${ym(end)}-01` };
}

form.addEventListener("click", (e) => {
  const button = e.target.closest("[data-months]");
  if (!button) return;
  setMonths(Number(button.dataset.months));
  load();
});
form.addEventListener("change", () => {
  for (const b of form.querySelectorAll("[data-months]")) b.setAttribute("aria-pressed", "false");
});
form.addEventListener("submit", (e) => { e.preventDefault(); load(); });

async function load() {
  const error = document.getElementById("report-error");
  error.hidden = true;
  const query = periodQuery();
  try {
    const [revenue, occupancy, clients] = await Promise.all([
      api.get("/admin/reports/financial", query),
      api.get("/admin/reports/occupancy", query),
      api.get("/admin/reports/clients", { min_visits: 5 }),
    ]);
    renderKpis(revenue, occupancy);
    renderOccupancy(occupancy);
    renderRevenue(revenue);
    renderCategories(revenue, occupancy);
    renderRooms(occupancy);
    renderClients(clients);
  } catch (e) {
    error.textContent = `Не вдалося побудувати звіт: ${e.message}`;
    error.hidden = false;
  }
}

function renderKpis(revenue, occupancy) {
  document.getElementById("kpi-revenue").textContent = formatMoney(revenue.total_revenue);
  document.getElementById("kpi-bookings").textContent = formatNumber(revenue.total_bookings);
  document.getElementById("kpi-avg").textContent = formatMoney(revenue.avg_booking_value);
  document.getElementById("kpi-occupancy").textContent = percent(occupancy.period_occupancy_rate);
}

function renderOccupancy(o) {
  const months = o.by_month;
  columnChart(document.getElementById("occupancy-chart"), {
    labels: months.map((m) => monthLabel(m.month)),
    series: [{ name: "Завантаженість", color: OCCUPANCY_COLOR, values: months.map((m) => m.occupancy_rate) }],
    max: 100,
    format: percent,
    tooltip: (i) => `<strong>${monthLong(months[i].month)}</strong><br>
      ${percent(months[i].occupancy_rate)}: ${formatNumber(months[i].booked_nights)} з ${formatNumber(months[i].capacity_nights)} ночей`,
  });
}

function renderRevenue(r) {
  const months = r.monthly_revenue;
  const types = Object.keys(ROOM_TYPE_LABELS);
  document.getElementById("revenue-legend").innerHTML = types.map((t) =>
    `<span class="legend__item"><i style="background:${CATEGORY_COLORS[t]}"></i>${ROOM_TYPE_LABELS[t]}</span>`).join("");

  columnChart(document.getElementById("revenue-chart"), {
    labels: months.map((m) => monthLabel(m.month)),
    series: types.map((t) => ({
      name: ROOM_TYPE_LABELS[t], color: CATEGORY_COLORS[t], values: months.map((m) => m.by_category[t] || 0),
    })),
    format: shortMoney,
    tooltip: (i) => `<strong>${monthLong(months[i].month)}: ${formatMoney(months[i].revenue)}</strong><br>` +
      [...types].reverse().map((t) =>
        `<i class="tip-swatch" style="background:${CATEGORY_COLORS[t]}"></i>${ROOM_TYPE_LABELS[t]}: ${formatMoney(months[i].by_category[t] || 0)}`).join("<br>"),
  });

  document.getElementById("revenue-table").innerHTML = `
    <thead><tr><th scope="col">Місяць</th>${types.map((t) => `<th scope="col" class="num">${ROOM_TYPE_LABELS[t]}</th>`).join("")}<th scope="col" class="num">Разом</th></tr></thead>
    <tbody>${months.map((m) => `<tr><td>${monthLong(m.month)}</td>${types.map((t) =>
      `<td class="num">${formatMoney(m.by_category[t] || 0)}</td>`).join("")}<td class="num">${formatMoney(m.revenue)}</td></tr>`).join("")}</tbody>`;
}

function renderCategories(r, o) {
  const occ = Object.fromEntries(o.by_category.map((c) => [c.room_type, c]));
  const rows = r.revenue_by_category.map((c) => ({
    label: `<i class="tip-swatch" style="background:${CATEGORY_COLORS[c.room_type]}"></i>${ROOM_TYPE_LABELS[c.room_type]}`,
    value: c.revenue,
    note: `${formatNumber(c.share)}% виручки, ${c.bookings_count} бронювань, завантаженість ${percent(occ[c.room_type]?.occupancy_rate || 0)}`,
  }));
  barList(document.getElementById("category-bars"), rows, { color: "#8a9a93", format: formatMoney });
}

function renderRooms(o) {
  const rows = o.by_room.map((r) => ({
    label: `${escapeHtml(r.room_number)} <span class="muted">${ROOM_TYPE_LABELS[r.room_type]}</span>`,
    value: r.occupancy_rate,
    note: `${formatNumber(r.booked_nights)} ночей`,
  }));
  barList(document.getElementById("room-bars"), rows, { color: OCCUPANCY_COLOR, format: percent, max: 100 });
}

function renderClients(c) {
  document.getElementById("clients-note").textContent =
    `За всю історію: ${c.clients_total} гостей, з них постійних (від ${c.min_visits} візитів) — ${c.regular_clients}.`;
  document.getElementById("clients-body").innerHTML = c.clients.map((x) => `
    <tr class="${x.is_regular ? "" : "row-muted"}">
      <td class="num">${x.rank}</td>
      <td><span class="cell-main">${escapeHtml(x.full_name)}</span><span class="cell-sub">${escapeHtml(x.email)}</span></td>
      <td>${TIER_LABELS[x.loyalty_tier] || x.loyalty_tier}</td>
      <td class="num">${x.visits}</td>
      <td class="num">${x.nights}</td>
      <td class="num">${formatMoney(x.total_spent)}</td>
      <td class="num">${formatMoney(x.avg_check)}</td>
      <td>${formatDate(x.last_visit)}</td>
    </tr>`).join("");
}

setMonths(6);
adminReady.then(load);
