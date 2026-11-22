/** Сторінка реєстрації клієнта. Після реєстрації користувач одразу входить. */

import { api } from "../api.js";
import { initLayout } from "../layout.js";
import { setToken } from "../session.js";
import { keepNext, nextUrl, showError } from "./auth-common.js";

const form = document.getElementById("register-form");
keepNext("login-link");

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const f = form.elements;
  if (!f.full_name.value.trim() || !f.email.value.trim()) return showError("Вкажіть ім'я та пошту.");
  if (f.password.value.length < 8) return showError("Пароль має містити щонайменше 8 символів.");
  if (f.password.value !== f.password_repeat.value) return showError("Паролі не збігаються.");

  const button = form.querySelector("[type=submit]");
  button.disabled = true;
  showError("");
  try {
    const { token } = await api.post("/auth/register", {
      full_name: f.full_name.value.trim(),
      email: f.email.value.trim(),
      phone: f.phone.value.trim(),
      password: f.password.value,
    });
    setToken(token);
    window.location.href = nextUrl("cabinet.html");
  } catch (err) {
    showError(err.message);
    button.disabled = false;
  }
});

initLayout();
