/** Головна: пошук (веде на rooms.html з датами) і категорії номерів з цінами «від». */

import { api } from "../api.js";
import { initLayout } from "../layout.js";
import { bindSearchForm, loadSearch, roomsUrl } from "../search.js";
import { ROOM_TYPE_LABELS, escapeHtml, formatMoney, plural } from "../ui.js";

loadSearch();
// форма надсилається звичайним GET-запитом на rooms.html, тут лише заповнюємо дати
const syncSearch = bindSearchForm(document.getElementById("search-form"));
document.getElementById("search-form").addEventListener("submit", syncSearch);

async function renderCategories() {
  const box = document.getElementById("category-list");
  let rooms;
  try {
    rooms = await api.get("/rooms");
  } catch (e) {
    box.innerHTML = `<p class="empty">Не вдалося завантажити номери: ${escapeHtml(e.message)}</p>`;
    return;
  }

  const photo = rooms.find((r) => r.room_type === "deluxe" && r.photo_urls.length)?.photo_urls[0];
  if (photo) document.getElementById("hero-photo").style.backgroundImage = `url("${photo}")`;

  box.innerHTML = Object.entries(ROOM_TYPE_LABELS).map(([type, label]) => {
    const group = rooms.filter((r) => r.room_type === type);
    if (!group.length) return "";
    const minPrice = Math.min(...group.map((r) => r.base_price_per_night));
    const maxGuests = Math.max(...group.map((r) => r.capacity));
    const cover = group.find((r) => r.photo_urls.length)?.photo_urls[0];
    return `
      <a class="category" href="${roomsUrl({ room_type: type })}">
        <span class="category__photo" ${cover ? `style="background-image:url('${escapeHtml(cover)}')"` : ""}></span>
        <span class="category__name">${label}</span>
        <span class="category__meta">${group.length} ${plural(group.length, "номер", "номери", "номерів")},
          до ${maxGuests} ${plural(maxGuests, "гостя", "гостей", "гостей")}</span>
        <span class="category__price">від ${formatMoney(minPrice)} за ніч</span>
      </a>`;
  }).join("");
}

renderCategories();
initLayout();
