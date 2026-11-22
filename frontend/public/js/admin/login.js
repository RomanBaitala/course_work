/**
 * Вхід в адміністрування. Пускає лише акаунти з роллю «admin»:
 * якщо увійшов клієнт, щойно створена сесія одразу закривається.
 */

import { api } from "../api.js";
import { setToken } from "../session.js";
import { nextUrl, showError } from "../pages/auth-common.js";

const form = document.getElementById("login-form");

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const email = form.elements.email.value.trim();
  const password = form.elements.password.value;
  if (!email || !password) return showError("Вкажіть пошту й пароль.");

  const button = form.querySelector("[type=submit]");
  button.disabled = true;
  showError("");
  try {
    const { token, user } = await api.post("/auth/login", { email, password });
    if (user.role !== "admin") {
      // закриваємо щойно створену сесію клієнта, не чіпаючи його вхід на сайті
      await fetch("/api/v1/auth/logout", { method: "POST", headers: { Authorization: `Bearer ${token}` } });
      showError("Цей акаунт не має доступу до адміністрування.");
      button.disabled = false;
      return;
    }
    setToken(token);
    window.location.href = nextUrl("./");
  } catch (err) {
    showError(err.message);
    button.disabled = false;
  }
});
