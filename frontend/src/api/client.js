import axios from "axios";

const BASE_URL = import.meta.env.VITE_API_BASE_URL || "";

const api = axios.create({
  baseURL: BASE_URL,
  headers: { "Content-Type": "application/json" },
});

api.interceptors.request.use((config) => {
  const token = sessionStorage.getItem("access_token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      sessionStorage.removeItem("access_token");
      window.location.reload();
    }
    return Promise.reject(err);
  }
);

export default api;

export const authTelegram = (initData) =>
  api.post("/api/auth/telegram/", { init_data: initData });

// FAQAT development uchun — Telegram'siz brauzerda sinash
export const devLogin = (telegramUserId = 99999999) =>
  api.post("/api/auth/dev-login/", { telegram_user_id: telegramUserId });

export const getProfile = () => api.get("/api/auth/profile/me/");

export const searchCargo = (params) =>
  api.get("/api/cargo/search/", { params });

export const aiSearchCargo = (text) =>
  api.post("/api/cargo/ai-search/", { text, source: "web" });

export const getCargoDetail = (id) => api.get(`/api/cargo/${id}/`);

// Kaskadli filter — har biri mavjud yuklarga asoslangan variantlarni qaytaradi
export const getOriginRegions = () =>
  api.get("/api/regions/", { params: { role: "origin" } });

export const getDestinationRegions = (origin) =>
  api.get("/api/regions/", { params: { role: "destination", origin } });

export const getCargoTypes = (origin, destination) =>
  api.get("/api/cargo-types/", { params: { origin, destination } });

export const getVehicleTypes = (origin, destination, cargo_type) =>
  api.get("/api/vehicle-types/", { params: { origin, destination, cargo_type } });
