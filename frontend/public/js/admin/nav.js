/** Позначає поточний розділ у боковій навігації адміністрування. */
const page = document.body.dataset.page;
document.querySelector(`.admin-nav [data-nav="${page}"]`)?.setAttribute("aria-current", "page");
