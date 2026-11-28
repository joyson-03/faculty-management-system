import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import api, { tokens } from "./api.js";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(Boolean(tokens.access));

  const logout = useCallback(async () => {
    const refresh = tokens.refresh;
    tokens.clear();
    setUser(null);
    if (refresh) await api.post("/auth/logout/", { refresh }).catch(() => {});
  }, []);

  useEffect(() => {
    if (!tokens.access) return;
    api.get("/auth/me/").then(({ data }) => setUser(data)).catch(() => tokens.clear()).finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    const onForcedLogout = () => setUser(null);
    window.addEventListener("fms:logout", onForcedLogout);
    return () => window.removeEventListener("fms:logout", onForcedLogout);
  }, []);

  const login = useCallback(async (username, password) => {
    const { data } = await api.post("/auth/login/", { username, password });
    tokens.set(data);
    setUser(data.user);
  }, []);

  const value = useMemo(() => ({ user, loading, login, logout }), [user, loading, login, logout]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export const useAuth = () => useContext(AuthContext);
