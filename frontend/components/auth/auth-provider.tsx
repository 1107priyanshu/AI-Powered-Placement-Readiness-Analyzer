"use client";

import { api, TOKEN_STORAGE_KEY } from "@/lib/api-client";
import type { AuthResponse, UserPublic } from "@/types/api";
import { useRouter } from "next/navigation";
import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";

type AuthContextValue = {
  user: UserPublic | null;
  token: string | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<UserPublic>;
  register: (payload: { full_name: string; email: string; password: string; university?: string }) => Promise<UserPublic>;
  logout: () => void;
  refreshUser: () => Promise<void>;
  setUser: (user: UserPublic | null) => void;
};

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const router = useRouter();
  const [user, setUser] = useState<UserPublic | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshUser = useCallback(async () => {
    const saved = typeof window !== "undefined" ? window.localStorage.getItem(TOKEN_STORAGE_KEY) : null;
    if (!saved) {
      setToken(null);
      setUser(null);
      setLoading(false);
      return;
    }
    setToken(saved);
    try {
      const res = await api.get<UserPublic>("/api/v1/auth/me");
      setUser(res.data);
    } catch {
      window.localStorage.removeItem(TOKEN_STORAGE_KEY);
      setToken(null);
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refreshUser();
  }, [refreshUser]);

  const login = useCallback(async (email: string, password: string) => {
    const res = await api.post<AuthResponse>("/api/v1/auth/login", { email, password });
    window.localStorage.setItem(TOKEN_STORAGE_KEY, res.data.access_token);
    setToken(res.data.access_token);
    setUser(res.data.user);
    return res.data.user;
  }, []);

  const register = useCallback(
    async (payload: { full_name: string; email: string; password: string; university?: string }) => {
      const res = await api.post<AuthResponse>("/api/v1/auth/register", payload);
      window.localStorage.setItem(TOKEN_STORAGE_KEY, res.data.access_token);
      setToken(res.data.access_token);
      setUser(res.data.user);
      return res.data.user;
    },
    [],
  );

  const logout = useCallback(() => {
    if (typeof window !== "undefined") {
      window.localStorage.removeItem(TOKEN_STORAGE_KEY);
    }
    setToken(null);
    setUser(null);
    router.push("/login");
  }, [router]);

  return (
    <AuthContext.Provider value={{ user, token, loading, login, register, logout, refreshUser, setUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
