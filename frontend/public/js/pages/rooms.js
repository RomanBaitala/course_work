/** Сторінка «Номери»: пошук за датами, каталог із фільтрами та форма бронювання. */

import { initBooking } from "../booking.js";
import { initCatalog } from "../catalog.js";
import { initLayout } from "../layout.js";
import { bindSearchForm, loadSearch } from "../search.js";
import { state } from "../state.js";

loadSearch();
const params = new URLSearchParams(window.location.search);
// пакет, обраний на сторінці «Пакети», підставиться у форму бронювання
state.preferredPackage = params.get("package");

const form = document.getElementById("search-form");
const syncSearch = bindSearchForm(form);
form.addEventListener("submit", (e) => {
  e.preventDefault();
  const search = syncSearch();
  // оновлюємо адресу, щоб сторінку з результатами можна було переслати чи оновити
  const url = new URL(window.location.href);
  for (const [k, v] of Object.entries(search)) url.searchParams.set(k, v);
  history.replaceState(null, "", url);
  document.dispatchEvent(new CustomEvent("search:changed", { detail: search }));
});

initCatalog({ roomType: params.get("room_type") || "" });
initBooking();
initLayout();
