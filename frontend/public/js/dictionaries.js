/**
 * Назви категорій номерів і зручностей з довідників БД (room_types, amenities).
 * Модуль завантажує їх один раз під час імпорту (top-level await), тож будь-який код,
 * що імпортує ui.js, уже бачить актуальні назви. Якщо сервер недоступний,
 * лишаються вбудовані назви нижче, і сторінка все одно показує зрозумілий текст.
 */

export const ROOM_TYPE_LABELS = { economy: "Економ", standard: "Стандарт", deluxe: "Люкс" };

export const AMENITY_LABELS = {
  wi_fi: "Wi-Fi",
  smart_tv: "Smart TV",
  air_conditioning: "Кондиціонер",
  balcony: "Балкон",
  mini_bar: "Мінібар",
  jacuzzi: "Джакузі",
  safe: "Сейф",
  work_desk: "Робочий стіл",
  mountain_view: "Вид на гори",
  city_view: "Вид на місто",
};

/** Переписує об'єкт у порядку довідника, щоб фільтри показували зручності так, як задано в БД. */
function refill(target, items) {
  if (!Array.isArray(items) || !items.length) return;
  for (const key of Object.keys(target)) delete target[key];
  for (const { code, name } of items) target[code] = name;
}

try {
  const response = await fetch("/api/v1/rooms/dictionaries");
  if (response.ok) {
    const { room_types: roomTypes, amenities } = await response.json();
    refill(ROOM_TYPE_LABELS, roomTypes);
    refill(AMENITY_LABELS, amenities);
  }
} catch {
  // мережа недоступна — працюємо з вбудованими назвами
}
