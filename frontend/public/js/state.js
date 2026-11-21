/** Спільний стан клієнтського сайту: поточний гість і параметри пошуку. */
export const state = {
  user: null,
  users: [],
  search: { check_in: null, check_out: null, guests: 2 },
};
