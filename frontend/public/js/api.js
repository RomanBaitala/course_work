/**
 * Тонка обгортка над REST API готелю.
 * Сторінку роздає той самий сервер FastAPI, тож запити йдуть на той самий origin.
 * Якщо користувач увійшов, до запиту додається токен сесії.
 */

import { clearToken, getToken } from "./session.js";

const API_BASE = "/api/v1";

export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

async function request(path, { method = "GET", body, query } = {}) {
  const url = new URL(API_BASE + path, window.location.origin);
  if (query) {
    for (const [key, value] of Object.entries(query)) {
      if (value !== undefined && value !== null && value !== "") url.searchParams.set(key, value);
    }
  }

  const headers = {};
  if (body) headers["Content-Type"] = "application/json";
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;

  const response = await fetch(url, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
  });

  if (response.status === 401 && token) {
    // сесія завершилась (вихід на іншій вкладці, термін дії) — забуваємо токен
    clearToken();
    document.dispatchEvent(new CustomEvent("auth:expired"));
  }

  const data = response.status === 204 ? null : await response.json().catch(() => null);
  if (!response.ok) {
    // FastAPI повертає {"detail": "..."} або список помилок валідації
    const detail = Array.isArray(data?.detail)
      ? data.detail.map((d) => d.msg).join("; ")
      : data?.detail || `Помилка сервера (${response.status})`;
    throw new ApiError(response.status, detail);
  }
  return data;
}

export const api = {
  get: (path, query) => request(path, { query }),
  post: (path, body) => request(path, { method: "POST", body }),
  put: (path, body) => request(path, { method: "PUT", body }),
  patch: (path, body, query) => request(path, { method: "PATCH", body, query }),
  delete: (path) => request(path, { method: "DELETE" }),
};
