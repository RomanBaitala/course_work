/**
 * Адміністрування: номерний фонд і додаткові послуги.
 * Новий номер створює фабрика на сервері (POST /admin/rooms): незаповнені поля
 * — ціна, місткість, опис, зручності, фото — беруться з правил категорії.
 */

import { api } from "../api.js";
import { adminReady } from "./nav.js";
import { AMENITY_LABELS, ROOM_TYPE_LABELS, escapeHtml, formatMoney, toast } from "../ui.js";

const STATUS_LABELS = {
  available: "Вільний",
  booked: "Заброньований",
  occupied: "Зайнятий",
  maintenance: "На обслуговуванні",
};
const SERVICE_UNITS = { meal: "за ніч" };
const SERVICE_TYPES = {
  meal: "Харчування",
  transfer: "Трансфер",
  spa: "SPA",
  cleaning: "Прибирання",
  excursion: "Екскурсія",
};

const roomsBody = document.getElementById("rooms-body");
const servicesBody = document.getElementById("services-body");
const dialog = document.getElementById("room-dialog");
const form = document.getElementById("room-form");
const formError = document.getElementById("room-form-error");
const deleteButton = document.getElementById("delete-room");

let rooms = [];
let editing = null; // номер, що редагується; null — новий

document.getElementById("room-amenities").innerHTML = Object.entries(AMENITY_LABELS)
  .map(([value, label]) => `<label class="chip"><input type="checkbox" name="amenities" value="${value}"><span>${label}</span></label>`)
  .join("");

// ------------------------------------------------------------------ номери

async function loadRooms() {
  try {
    rooms = (await api.get("/rooms")).sort((a, b) => a.room_number.localeCompare(b.room_number, "uk", { numeric: true }));
  } catch (e) {
    roomsBody.innerHTML = `<tr><td colspan="7"><p class="empty">Не вдалося завантажити номери: ${escapeHtml(e.message)}</p></td></tr>`;
    return;
  }
  roomsBody.innerHTML = rooms.map((r) => `
    <tr>
      <td><span class="cell-main">${escapeHtml(r.room_number)}</span></td>
      <td>${ROOM_TYPE_LABELS[r.room_type] || r.room_type}</td>
      <td class="num">${formatMoney(r.base_price_per_night)}</td>
      <td class="num">${r.capacity}</td>
      <td><span class="cell-sub">${escapeHtml(r.amenities.map((a) => AMENITY_LABELS[a] || a).join(", "))}</span></td>
      <td><span class="room-state room-state--${r.status}">${STATUS_LABELS[r.status] || r.status}</span></td>
      <td class="actions"><div class="actions__row">
        <button class="btn btn--small" type="button" data-edit="${escapeHtml(r.id)}">Змінити</button>
      </div></td>
    </tr>`).join("");
}

function openDialog(room = null) {
  editing = room;
  form.reset();
  formError.hidden = true;
  deleteButton.hidden = !room;
  resetDeleteButton();

  document.getElementById("room-dialog-title").textContent = room ? `Номер ${room.room_number}` : "Новий номер";
  document.getElementById("room-dialog-hint").textContent = room
    ? "Зміни ціни діють для нових бронювань."
    : "Достатньо номера кімнати та категорії — решту заповнить система за правилами категорії.";
  document.getElementById("save-room").textContent = room ? "Зберегти зміни" : "Додати номер";
  document.getElementById("amenities-hint").hidden = Boolean(room);

  if (room) {
    form.elements.room_number.value = room.room_number;
    form.elements.room_type.value = room.room_type;
    form.elements.base_price_per_night.value = room.base_price_per_night;
    form.elements.capacity.value = room.capacity;
    form.elements.status.value = room.status === "booked" ? "available" : room.status;
    form.elements.description.value = room.description;
    form.elements.photo_url.value = room.photo_urls[0] || "";
    for (const input of form.querySelectorAll('input[name="amenities"]')) {
      input.checked = room.amenities.includes(input.value);
    }
  }
  dialog.showModal();
  form.elements.room_number.focus();
}

function payload() {
  const f = form.elements;
  const amenities = [...form.querySelectorAll('input[name="amenities"]:checked')].map((i) => i.value);
  const number = (v) => (v === "" ? null : Number(v));
  return {
    room_number: f.room_number.value.trim(),
    room_type: f.room_type.value,
    base_price_per_night: number(f.base_price_per_night.value),
    capacity: number(f.capacity.value),
    description: f.description.value.trim(),
    // для нового номера порожній вибір = типовий набір категорії
    amenities: !editing && !amenities.length ? null : amenities,
    status: f.status.value,
    photo_urls: f.photo_url.value.trim() ? [f.photo_url.value.trim()] : [],
  };
}

function showError(message) {
  formError.textContent = message;
  formError.hidden = false;
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const data = payload();
  if (!data.room_number) return showError("Вкажіть номер кімнати.");
  const save = document.getElementById("save-room");
  save.disabled = true;
  try {
    const room = editing
      ? await api.put(`/admin/rooms/${editing.id}`, data)
      : await api.post("/admin/rooms", data);
    dialog.close();
    toast(editing ? `Номер ${room.room_number} збережено.` :
      `Номер ${room.room_number} додано: ${formatMoney(room.base_price_per_night)} за ніч, ${room.capacity} місць.`, "success");
    await loadRooms();
  } catch (err) {
    showError(err.message);
  } finally {
    save.disabled = false;
  }
});

function resetDeleteButton() {
  deleteButton.dataset.confirm = "";
  deleteButton.textContent = "Видалити номер";
  deleteButton.disabled = false;
}

deleteButton.addEventListener("click", async () => {
  if (deleteButton.dataset.confirm !== "1") {
    deleteButton.dataset.confirm = "1";
    deleteButton.textContent = "Так, видалити";
    return;
  }
  deleteButton.disabled = true;
  try {
    await api.delete(`/admin/rooms/${editing.id}`);
    dialog.close();
    toast(`Номер ${editing.room_number} видалено.`, "success");
    await loadRooms();
  } catch (err) {
    showError(err.message);
    resetDeleteButton();
  }
});

document.getElementById("add-room").addEventListener("click", () => openDialog());
roomsBody.addEventListener("click", (e) => {
  const button = e.target.closest("[data-edit]");
  if (button) openDialog(rooms.find((r) => r.id === button.dataset.edit));
});
for (const el of dialog.querySelectorAll("[data-close]")) el.addEventListener("click", () => dialog.close());

// ----------------------------------------------------------------- послуги

const serviceDialog = document.getElementById("service-dialog");
const serviceForm = document.getElementById("service-form");
const serviceError = document.getElementById("service-form-error");
const deleteServiceButton = document.getElementById("delete-service");
let services = [];
let editingService = null; // послуга, що редагується; null — нова

document.getElementById("service-type").innerHTML = Object.entries(SERVICE_TYPES)
  .map(([value, label]) => `<option value="${value}">${label}</option>`).join("");

async function loadServices() {
  try {
    services = await api.get("/services");
  } catch (e) {
    servicesBody.innerHTML = `<tr><td colspan="5"><p class="empty">Не вдалося завантажити послуги: ${escapeHtml(e.message)}</p></td></tr>`;
    return;
  }
  servicesBody.innerHTML = services.map((s) => `
    <tr>
      <td><span class="cell-main">${escapeHtml(s.name)}</span><span class="cell-sub">${escapeHtml(s.description || "")}</span></td>
      <td>${SERVICE_TYPES[s.service_type] || escapeHtml(s.service_type)}</td>
      <td>${SERVICE_UNITS[s.service_type] || "разово"}</td>
      <td class="num">
        <input class="price-input" type="number" min="0" step="10" value="${s.price}"
          data-service="${escapeHtml(s.id)}" data-initial="${s.price}" aria-label="Ціна: ${escapeHtml(s.name)}">
      </td>
      <td class="actions"><div class="actions__row">
        <button class="btn btn--small" type="button" data-save-service="${escapeHtml(s.id)}" disabled>Зберегти ціну</button>
        <button class="btn btn--small" type="button" data-edit-service="${escapeHtml(s.id)}">Змінити</button>
      </div></td>
    </tr>`).join("");
}

servicesBody.addEventListener("input", (e) => {
  const input = e.target.closest("[data-service]");
  if (!input) return;
  const button = servicesBody.querySelector(`[data-save-service="${input.dataset.service}"]`);
  button.disabled = input.value === "" || Number(input.value) === Number(input.dataset.initial);
});

servicesBody.addEventListener("click", async (e) => {
  const edit = e.target.closest("[data-edit-service]");
  if (edit) return openServiceDialog(services.find((s) => s.id === edit.dataset.editService));

  const button = e.target.closest("[data-save-service]");
  if (!button) return;
  const input = servicesBody.querySelector(`[data-service="${button.dataset.saveService}"]`);
  button.disabled = true;
  try {
    const s = await api.put(`/admin/services/${button.dataset.saveService}`, { price: Number(input.value) });
    input.dataset.initial = s.price;
    toast(`Нова ціна: ${s.name}, ${formatMoney(s.price)}.`, "success");
  } catch (err) {
    toast(err.message, "error");
    button.disabled = false;
  }
});

function openServiceDialog(service = null) {
  editingService = service;
  serviceForm.reset();
  serviceError.hidden = true;
  deleteServiceButton.hidden = !service;
  resetDeleteServiceButton();
  document.getElementById("service-dialog-title").textContent = service ? service.name : "Нова послуга";
  document.getElementById("save-service").textContent = service ? "Зберегти зміни" : "Додати послугу";
  if (service) {
    serviceForm.elements.name.value = service.name;
    serviceForm.elements.service_type.value = service.service_type;
    serviceForm.elements.price.value = service.price;
    serviceForm.elements.description.value = service.description || "";
  }
  serviceDialog.showModal();
  serviceForm.elements.name.focus();
}

function showServiceError(message) {
  serviceError.textContent = message;
  serviceError.hidden = false;
}

serviceForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const f = serviceForm.elements;
  const data = {
    name: f.name.value.trim(),
    service_type: f.service_type.value,
    price: f.price.value === "" ? null : Number(f.price.value),
    description: f.description.value.trim(),
  };
  if (data.name.length < 2) return showServiceError("Вкажіть назву послуги.");
  if (data.price === null || data.price < 0) return showServiceError("Вкажіть ціну (0 або більше).");
  const save = document.getElementById("save-service");
  save.disabled = true;
  try {
    const s = editingService
      ? await api.put(`/admin/services/${editingService.id}`, data)
      : await api.post("/admin/services", data);
    serviceDialog.close();
    toast(editingService ? `Послугу «${s.name}» збережено.` : `Послугу «${s.name}» додано: ${formatMoney(s.price)}.`, "success");
    await loadServices();
  } catch (err) {
    showServiceError(err.message);
  } finally {
    save.disabled = false;
  }
});

function resetDeleteServiceButton() {
  deleteServiceButton.dataset.confirm = "";
  deleteServiceButton.textContent = "Видалити послугу";
  deleteServiceButton.disabled = false;
}

deleteServiceButton.addEventListener("click", async () => {
  if (deleteServiceButton.dataset.confirm !== "1") {
    deleteServiceButton.dataset.confirm = "1";
    deleteServiceButton.textContent = "Так, видалити";
    return;
  }
  deleteServiceButton.disabled = true;
  try {
    await api.delete(`/admin/services/${editingService.id}`);
    serviceDialog.close();
    toast(`Послугу «${editingService.name}» видалено.`, "success");
    await loadServices();
  } catch (err) {
    showServiceError(err.message);
    resetDeleteServiceButton();
  }
});

document.getElementById("add-service").addEventListener("click", () => openServiceDialog());
for (const el of serviceDialog.querySelectorAll("[data-close]")) el.addEventListener("click", () => serviceDialog.close());

adminReady.then(() => {
  loadRooms();
  loadServices();
});
