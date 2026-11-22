/** Сторінка входу. Після входу — повернення на сторінку, з якої прийшов користувач. */

import { api } from "../api.js";
import { initLayout } from "../layout.js";
import { setToken } from "../session.js";
import { keepNext, nextUrl, showError } from "./auth-common.js";

const form = document.getElementById("login-form");
keepNext("register-link");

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
    setToken(token);
    window.location.href = nextUrl(user.role === "admin" ? "admin/" : "cabinet.html");
  } catch (err) {
    showError(err.message);
    button.disabled = false;
  }
});

initLayout();
