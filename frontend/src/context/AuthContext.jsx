import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api, clearTokens, getAccessToken, setTokens } from "../api/client";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [status, setStatus] = useState("checking"); // checking | authed | anon

  const loadProfile = useCallback(async () => {
    try {
      const profile = await api.getProfile();
      setUser(profile);
      setStatus("authed");
    } catch {
      clearTokens();
      setUser(null);
      setStatus("anon");
    }
  }, []);

  useEffect(() => {
    if (getAccessToken()) {
      loadProfile();
    } else {
      setStatus("anon");
    }
  }, [loadProfile]);

  const login = useCallback(
    async (username, password) => {
      const tokens = await api.login(username, password);
      setTokens(tokens);
      await loadProfile();
    },
    [loadProfile]
  );

  const register = useCallback(async (payload) => {
    await api.register(payload);
  }, []);

  const logout = useCallback(() => {
    clearTokens();
    setUser(null);
    setStatus("anon");
  }, []);

  const refreshProfile = useCallback(() => loadProfile(), [loadProfile]);

  return (
    <AuthContext.Provider value={{ user, status, login, register, logout, refreshProfile }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
