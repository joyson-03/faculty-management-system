import axios from "axios";

const ACCESS = "fms_access";
const REFRESH = "fms_refresh";

export const tokens = {
  get access() { return localStorage.getItem(ACCESS); },
  get refresh() { return localStorage.getItem(REFRESH); },
  set({ access, refresh }) {
    if (access) localStorage.setItem(ACCESS, access);
    if (refresh) localStorage.setItem(REFRESH, refresh);
  },
  clear() {
    localStorage.removeItem(ACCESS);
    localStorage.removeItem(REFRESH);
  },
};

const api = axios.create({ baseURL: "/api" });

api.interceptors.request.use((config) => {
  if (tokens.access) config.headers.Authorization = `Bearer ${tokens.access}`;
  return config;
});

// One shared refresh request, even if several calls fail with 401 at the same moment.
let refreshing = null;

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;
    const isAuthCall = original?.url?.startsWith("/auth/");
    if (error.response?.status === 401 && !original._retry && tokens.refresh && !isAuthCall) {
      original._retry = true;
      try {
        refreshing = refreshing || axios.post("/api/auth/refresh/", { refresh: tokens.refresh }).finally(() => { refreshing = null; });
        const { data } = await refreshing;
        tokens.set(data);
        original.headers.Authorization = `Bearer ${data.access}`;
        return api(original);
      } catch {
        tokens.clear();
        window.dispatchEvent(new Event("fms:logout"));
      }
    }
    return Promise.reject(error);
  }
);

/** Turn a DRF error response into one readable sentence. */
export function errorMessage(error) {
  const data = error.response?.data;
  if (!data) return error.message || "Something went wrong. Check your connection and try again.";
  if (typeof data === "string") return "The server returned an unexpected response.";
  if (data.detail) return data.detail;
  const first = Object.values(data)[0];
  return Array.isArray(first) ? first[0] : String(first);
}

/** Field-level errors from DRF as { field: "message" }. */
export function fieldErrors(error) {
  const data = error.response?.data;
  if (!data || typeof data !== "object" || data.detail) return {};
  const out = {};
  for (const [key, value] of Object.entries(data)) out[key] = Array.isArray(value) ? value[0] : String(value);
  return out;
}

/** Download a protected file: the request carries the JWT, so access is checked by the API. */
export async function downloadFile(url, fallbackName = "download") {
  const { data } = await api.get(url, { responseType: "blob" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(data);
  link.download = fallbackName;
  link.click();
  URL.revokeObjectURL(link.href);
}

export default api;
