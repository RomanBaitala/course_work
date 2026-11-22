/**
 * Параметри пошуку (дати й кількість гостей) спільні для сторінок:
 * передаються в адресі (rooms.html?check_in=…&check_out=…&guests=…)
 * і запам'ятовуються на час сесії браузера.
 */

import { state } from "./state.js";
import { addDays, isoDate } from "./ui.js";

const SEARCH_KEY = "brama.search";

function defaults() {
  const tomorrow = addDays(isoDate(new Date()), 1);
  return { check_in: tomorrow, check_out: addDays(tomorrow, 2), guests: 2 };
}

/** Читає пошук з адреси сторінки, інакше — з пам'яті сесії, інакше — завтра на 2 ночі. */
export function loadSearch() {
  const params = new URLSearchParams(window.location.search);
  let saved = {};
  try { saved = JSON.parse(sessionStorage.getItem(SEARCH_KEY)) || {}; } catch { /* недоступно */ }

  const today = isoDate(new Date());
  const search = { ...defaults(), ...saved };
  if (params.get("check_in")) search.check_in = params.get("check_in");
  if (params.get("check_out")) search.check_out = params.get("check_out");
  if (params.get("guests")) search.guests = Number(params.get("guests"));

  // застарілі або некоректні дати замінюємо типовими
  if (search.check_in < today) Object.assign(search, defaults(), { guests: search.guests });
  if (search.check_out <= search.check_in) search.check_out = addDays(search.check_in, 1);

  state.search = search;
  saveSearch();
  return search;
}

export function saveSearch() {
  try { sessionStorage.setItem(SEARCH_KEY, JSON.stringify(state.search)); } catch { /* недоступно */ }
}

/** Заповнює форму пошуку і тримає дату виїзду пізнішою за заїзд. */
export function bindSearchForm(form) {
  const { check_in: checkIn, check_out: checkOut, guests } = form.elements;
  checkIn.min = isoDate(new Date());
  checkIn.value = state.search.check_in;
  checkOut.value = state.search.check_out;
  checkOut.min = addDays(checkIn.value, 1);
  guests.value = String(state.search.guests);

  checkIn.addEventListener("change", () => {
    checkOut.min = addDays(checkIn.value, 1);
    if (checkOut.value <= checkIn.value) checkOut.value = addDays(checkIn.value, 1);
  });

  return () => {
    state.search = { check_in: checkIn.value, check_out: checkOut.value, guests: Number(guests.value) };
    saveSearch();
    return state.search;
  };
}

/** Посилання на сторінку номерів з поточним пошуком і додатковими параметрами. */
export function roomsUrl(extra = {}) {
  const params = new URLSearchParams({ ...state.search, ...extra });
  return `rooms.html?${params}`;
}
