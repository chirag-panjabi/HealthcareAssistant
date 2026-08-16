// Thin fetch wrapper for the HealthcareAssistant Django REST API.
// Matches the routes defined in config/urls.py, users/urls.py, medical_documents/urls.py

const BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api";

const ACCESS_KEY = "ha_access_token";
const REFRESH_KEY = "ha_refresh_token";

export function getAccessToken() {
  return localStorage.getItem(ACCESS_KEY);
}

export function setTokens({ access, refresh }) {
  if (access) localStorage.setItem(ACCESS_KEY, access);
  if (refresh) localStorage.setItem(REFRESH_KEY, refresh);
}

export function clearTokens() {
  localStorage.removeItem(ACCESS_KEY);
  localStorage.removeItem(REFRESH_KEY);
}

export function getFileUrl(fileUrl) {
  if (!fileUrl) return "";
  if (fileUrl.startsWith("http://") || fileUrl.startsWith("https://")) {
    return fileUrl;
  }
  const backendBase = import.meta.env.VITE_BACKEND_URL || "http://localhost:8000";
  return `${backendBase}${fileUrl.startsWith("/") ? "" : "/"}${fileUrl}`;
}

class ApiError extends Error {
  constructor(message, status, data) {
    super(message);
    this.status = status;
    this.data = data;
  }
}

async function request(path, { method = "GET", body, isForm = false, auth = true } = {}) {
  const headers = {};
  if (!isForm) headers["Content-Type"] = "application/json";

  if (auth) {
    const token = getAccessToken();
    if (token) headers["Authorization"] = `Bearer ${token}`;
  }

  const res = await fetch(`${BASE_URL}${path}`, {
    method,
    headers,
    body: body ? (isForm ? body : JSON.stringify(body)) : undefined,
  });

  let data = null;
  const text = await res.text();
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = text;
    }
  }

  if (!res.ok) {
    const message =
      (data && (data.detail || data.message)) ||
      (data && typeof data === "object" && Object.values(data)[0]) ||
      "Something went wrong. Please try again.";
    throw new ApiError(Array.isArray(message) ? message[0] : message, res.status, data);
  }

  return data;
}

export const api = {
  register: (payload) => request("/register/", { method: "POST", body: payload, auth: false }),
  login: (username, password) =>
    request("/login/", { method: "POST", body: { username, password }, auth: false }),
  getProfile: () => request("/profile/"),
  updateProfile: (payload) => request("/profile/", { method: "PATCH", body: payload }),
  deactivateAccount: () => request("/deactivate/", { method: "POST" }),

  listDocuments: () => request("/documents/"),
  getDocument: (id) => request(`/documents/${id}/`),
  uploadDocument: (file) => {
    const form = new FormData();
    form.append("file", file);
    return request("/documents/upload/", { method: "POST", body: form, isForm: true });
  },
  deleteDocument: (id) => request(`/documents/${id}/delete/`, { method: "DELETE" }),
  processDocument: (id, targetLanguage) =>
    request(`/documents/${id}/process/`, {
      method: "POST",
      body: { target_language: targetLanguage },
    }),
  translateDocument: (id, targetLanguage) =>
    request(`/documents/${id}/translate/`, {
      method: "POST",
      body: { target_language: targetLanguage },
    }),
};

export { ApiError };
