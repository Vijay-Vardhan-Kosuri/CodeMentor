import { create } from "zustand";
import { api, clearTokens, getAccessToken, getRefreshToken, setTokens } from "../services/api";
import type { AuthUser } from "../types";

interface AuthState {
  user: AuthUser | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  theme: "dark" | "light";
  initialize: () => Promise<void>;
  setAuth: (user: AuthUser, access: string, refresh: string) => void;
  setUser: (user: AuthUser) => void;
  logout: () => Promise<void>;
  hasPermission: (code: string) => boolean;
  toggleTheme: () => void;
}

function applyTheme(theme: "dark" | "light") {
  document.documentElement.setAttribute("data-theme", theme);
  localStorage.setItem("cm_theme", theme);
}

const initialTheme = (localStorage.getItem("cm_theme") as "dark" | "light") || "dark";
applyTheme(initialTheme);

export const useAuthStore = create<AuthState>((set, get) => ({
  user: null,
  isAuthenticated: Boolean(getAccessToken()),
  isLoading: true,
  theme: initialTheme,

  initialize: async () => {
    const token = getAccessToken();
    if (!token) {
      set({ user: null, isAuthenticated: false, isLoading: false });
      return;
    }
    try {
      const res = await api.get<AuthUser>("/auth/me/");
      const t = res.data.preferred_theme || get().theme;
      applyTheme(t);
      set({ user: res.data, isAuthenticated: true, isLoading: false, theme: t });
    } catch {
      clearTokens();
      set({ user: null, isAuthenticated: false, isLoading: false });
    }
  },

  setAuth: (user, access, refresh) => {
    setTokens(access, refresh);
    const t = user.preferred_theme || get().theme;
    applyTheme(t);
    set({ user, isAuthenticated: true, isLoading: false, theme: t });
  },

  setUser: (user) => {
    set({ user });
  },

  logout: async () => {
    const refresh = getRefreshToken();
    try {
      if (refresh) {
        await api.post("/auth/logout/", { refresh });
      }
    } catch {
      // Ignore network errors during logout
    } finally {
      clearTokens();
      set({ user: null, isAuthenticated: false, isLoading: false });
    }
  },

  hasPermission: (code: string) => {
    const user = get().user;
    if (!user) return false;
    if (user.role === "super_admin") return true;
    return user.permissions?.includes(code) ?? false;
  },

  toggleTheme: () => {
    const next = get().theme === "dark" ? "light" : "dark";
    applyTheme(next);
    set({ theme: next });
    if (get().isAuthenticated) {
      api.patch("/accounts/profile/", { preferred_theme: next }).catch(() => {});
    }
  },
}));
