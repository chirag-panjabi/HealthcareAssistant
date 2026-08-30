// Thin fetch wrapper for the HealthcareAssistant Django REST API.
// Matches the routes defined in config/urls.py, users/urls.py, medical_documents/urls.py

const BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api";

const ACCESS_KEY = "ha_access_token";
const REFRESH_KEY = "ha_refresh_token";

export function getAccessToken() {
  return localStorage.getItem(ACCESS_KEY);
}

export function getRefreshToken() {
  return localStorage.getItem(REFRESH_KEY);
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

let isRefreshing = false;
let refreshSubscribers = [];

function subscribeTokenRefresh(cb) {
  refreshSubscribers.push(cb);
}

function onRefreshed(token) {
  refreshSubscribers.forEach((cb) => cb(token));
  refreshSubscribers = [];
}

async function request(path, { method = "GET", body, isForm = false, auth = true } = {}) {
  const headers = {};
  if (!isForm) headers["Content-Type"] = "application/json";

  if (auth) {
    const token = getAccessToken();
    if (token) headers["Authorization"] = `Bearer ${token}`;
  }

  let res = await fetch(`${BASE_URL}${path}`, {
    method,
    headers,
    body: body ? (isForm ? body : JSON.stringify(body)) : undefined,
  });

  // Handle 401 Unauthorized by attempting a token refresh
  if (res.status === 401 && auth && getRefreshToken()) {
    if (!isRefreshing) {
      isRefreshing = true;
      try {
        const refreshRes = await fetch(`${BASE_URL}/token/refresh/`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ refresh: getRefreshToken() }),
        });

        if (refreshRes.ok) {
          const tokenData = await refreshRes.json();
          setTokens({ access: tokenData.access });
          isRefreshing = false;
          onRefreshed(tokenData.access);
        } else {
          clearTokens();
          isRefreshing = false;
          window.location.href = "/login";
        }
      } catch {
        clearTokens();
        isRefreshing = false;
      }
    }

    // Retry original request with new token
    const newToken = await new Promise((resolve) => subscribeTokenRefresh(resolve));
    if (newToken) {
      headers["Authorization"] = `Bearer ${newToken}`;
      res = await fetch(`${BASE_URL}${path}`, {
        method,
        headers,
        body: body ? (isForm ? body : JSON.stringify(body)) : undefined,
      });
    }
  }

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

  getDocuments: () => request("/documents/"),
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

  // Health Assistant & Symptom Checker
  askHealthAssistant: ({
    query,
    language,
    include_prescriptions = true,
    selected_document_ids = [],
  }) =>
    request("/documents/assistant/query/", {
      method: "POST",
      body: {
        query,
        language,
        include_prescriptions,
        selected_document_ids,
      },
    }),
  getHealthAssistantHistory: () => request("/documents/assistant/history/"),
  clearHealthAssistantHistory: () =>
    request("/documents/assistant/clear/", { method: "POST" }),

  // Medication Management & Daily Reminders
  getTodayMedications: () => request("/documents/medications/today/"),
  logDoseStatus: ({ schedule_id, date, slot, status, notes }) =>
    request("/documents/medications/log/", {
      method: "POST",
      body: { schedule_id, date, slot, status, notes },
    }),
  getMedicationSchedules: () => request("/documents/medications/schedules/"),
  createMedicationSchedule: (data) =>
    request("/documents/medications/schedules/", {
      method: "POST",
      body: data,
    }),
  deleteMedicationSchedule: (id) =>
    request(`/documents/medications/schedules/${id}/`, { method: "DELETE" }),
  syncMedicationsFromDocument: (docId) =>
    request(`/documents/medications/sync/${docId}/`, { method: "POST" }),

  // Emergency Assistance & Nearby Facility Locator
  getEmergencyHotlines: () => request("/documents/emergency/hotlines/", { auth: false }),
  getFirstAidProtocols: () => request("/documents/emergency/first-aid/", { auth: false }),
  getNearbyFacilities: (params = {}) => {
    const query = new URLSearchParams();
    if (params.lat != null) query.set("lat", params.lat);
    if (params.lng != null) query.set("lng", params.lng);
    if (params.district) query.set("district", params.district);
    if (params.state) query.set("state", params.state);
    if (params.type) query.set("type", params.type);
    if (params.search) query.set("search", params.search);
    const qs = query.toString();
    return request(`/documents/emergency/facilities/${qs ? `?${qs}` : ""}`, { auth: false });
  },

  // Preventive Health Education & Maternal/Child Care
  getEducationGuides: () => request("/documents/education/guides/", { auth: false }),
  getImmunizationSchedule: (params = {}) => {
    const query = new URLSearchParams();
    if (params.dob) query.set("dob", params.dob);
    if (params.child_id) query.set("child_id", params.child_id);
    const qs = query.toString();
    return request(`/documents/education/immunization/${qs ? `?${qs}` : ""}`, { auth: false });
  },
  getChildrenProfiles: () => request("/documents/education/children/"),
  createChildProfile: (data) =>
    request("/documents/education/children/", {
      method: "POST",
      body: data,
    }),
  deleteChildProfile: (id) =>
    request(`/documents/education/children/${id}/`, { method: "DELETE" }),
  toggleVaccineDose: (childId, code, data = {}) =>
    request(`/documents/education/children/${childId}/doses/${code}/`, {
      method: "POST",
      body: data,
    }),
};

export { ApiError };
