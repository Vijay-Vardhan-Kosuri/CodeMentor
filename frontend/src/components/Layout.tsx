import React, { useEffect, useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  Bell,
  BookOpen,
  Bug,
  CheckCircle2,
  Cpu,
  CreditCard,
  FileCode2,
  FolderGit2,
  GitPullRequest,
  HelpCircle,
  LayoutDashboard,
  Lock,
  LogOut,
  Menu,
  Moon,
  ScrollText,
  Settings,
  Shield,
  ShieldAlert,
  Sparkles,
  Sun,
  Terminal,
  Users,
  X,
  Zap,
} from "lucide-react";
import { api } from "../services/api";
import { useAuthStore } from "../store/authStore";
import { useToastStore } from "../store/toastStore";

interface NavItem {
  to: string;
  label: string;
  icon: React.FC<{ className?: string }>;
  permission?: string;
}

const PRIMARY_NAV: NavItem[] = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/projects", label: "Projects", icon: FileCode2, permission: "projects.view" },
  { to: "/analysis", label: "Code Analysis", icon: Activity, permission: "analysis.view" },
  { to: "/explain", label: "Code Explanation", icon: BookOpen, permission: "analysis.view" },
  { to: "/debug", label: "AI Debugger", icon: Bug, permission: "analysis.view" },
  { to: "/optimize", label: "Optimization", icon: Zap, permission: "analysis.view" },
  { to: "/unit-tests", label: "Unit Tests", icon: Terminal, permission: "analysis.view" },
  { to: "/github", label: "GitHub Repos", icon: FolderGit2, permission: "github.connect" },
  { to: "/code-review", label: "Code Review", icon: GitPullRequest, permission: "reviews.view" },
  { to: "/security", label: "Security Scan", icon: ShieldAlert, permission: "security.view" },
  { to: "/teams", label: "Teams", icon: Users, permission: "teams.view" },
];

const SECONDARY_NAV: NavItem[] = [
  { to: "/notifications", label: "Notifications", icon: Bell },
  { to: "/subscriptions", label: "Plan & Usage", icon: CreditCard, permission: "subscriptions.view" },
  { to: "/support", label: "Support", icon: HelpCircle },
  { to: "/settings", label: "Settings", icon: Settings },
];

const ADMIN_NAV: NavItem[] = [
  { to: "/admin/users", label: "Users", icon: Users, permission: "users.view" },
  { to: "/admin/roles", label: "Roles & RBAC", icon: Lock, permission: "roles.view" },
  { to: "/admin/ai-providers", label: "AI Providers", icon: Cpu, permission: "ai_providers.view" },
  { to: "/admin/audit-logs", label: "Audit Logs", icon: ScrollText, permission: "audit_logs.view" },
];

export const Layout: React.FC = () => {
  const { user, theme, toggleTheme, logout, hasPermission } = useAuthStore();
  const { toasts, removeToast } = useToastStore();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const { data: unreadData } = useQuery({
    queryKey: ["unread-notifications-count"],
    queryFn: async () => {
      const res = await api.get<{ unread_count: number }>("/notifications/unread-count/");
      return res.data;
    },
    refetchInterval: 30000,
    enabled: Boolean(user),
  });

  useEffect(() => {
    const wsBase = import.meta.env.VITE_WS_BASE_URL;
    const token = localStorage.getItem("cm_access_token");
    if (!wsBase || !token || !user) return;
    let ws: WebSocket | null = null;
    try {
      ws = new WebSocket(`${wsBase}/notifications/?token=${token}`);
      ws.onmessage = (evt) => {
        try {
          const payload = JSON.parse(evt.data);
          useToastStore.getState().addToast({
            type: "info",
            title: payload.title || "Notification",
            description: payload.message,
          });
        } catch {
          // ignore malformed WS frames
        }
      };
    } catch {
      // fallback to polling
    }
    return () => {
      ws?.close();
    };
  }, [user]);

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  const renderLinks = (items: NavItem[]) =>
    items
      .filter((item) => !item.permission || hasPermission(item.permission))
      .map((item) => {
        const Icon = item.icon;
        return (
          <NavLink
            key={item.to}
            to={item.to}
            onClick={() => setSidebarOpen(false)}
            className={({ isActive }) =>
              `flex items-center gap-2.5 rounded-md px-3 py-2 text-sm font-medium transition-colors ${
                isActive
                  ? "bg-accent text-white"
                  : "text-muted hover:bg-elevated hover:text-ink"
              }`
            }
          >
            <Icon className="h-4 w-4 shrink-0" />
            <span className="truncate">{item.label}</span>
          </NavLink>
        );
      });

  const visibleAdmin = ADMIN_NAV.filter(
    (item) => !item.permission || hasPermission(item.permission)
  );

  return (
    <div className="flex h-screen overflow-hidden bg-bg text-ink">
      {/* Mobile backdrop */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-black/50 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Fixed Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-border bg-surface transition-transform lg:static lg:translate-x-0 ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex h-14 items-center justify-between border-b border-border px-4">
          <div className="flex items-center gap-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-md bg-accent text-white">
              <Sparkles className="h-4 w-4" />
            </div>
            <div>
              <div className="text-sm font-bold tracking-tight text-ink">CodeMentor AI</div>
              <div className="text-[11px] text-muted">Developer Workspace</div>
            </div>
          </div>
          <button
            type="button"
            onClick={() => setSidebarOpen(false)}
            className="rounded p-1 text-muted hover:bg-elevated lg:hidden"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <nav className="flex-1 space-y-5 overflow-y-auto px-3 py-4">
          <div>
            <div className="mb-1.5 px-3 text-[11px] font-semibold uppercase tracking-wider text-muted">
              Workspace
            </div>
            <div className="space-y-0.5">{renderLinks(PRIMARY_NAV)}</div>
          </div>

          {visibleAdmin.length > 0 && (
            <div>
              <div className="mb-1.5 flex items-center gap-1.5 px-3 text-[11px] font-semibold uppercase tracking-wider text-muted">
                <Shield className="h-3 w-3" />
                Administration
              </div>
              <div className="space-y-0.5">{renderLinks(visibleAdmin)}</div>
            </div>
          )}

          <div>
            <div className="mb-1.5 px-3 text-[11px] font-semibold uppercase tracking-wider text-muted">
              Account
            </div>
            <div className="space-y-0.5">{renderLinks(SECONDARY_NAV)}</div>
          </div>
        </nav>

        <div className="border-t border-border p-3">
          <div className="flex items-center justify-between gap-2 rounded-md bg-elevated px-3 py-2">
            <div className="flex min-w-0 items-center gap-2.5">
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-accent/20 text-xs font-bold text-accent">
                {user?.avatar_initials || "CM"}
              </div>
              <div className="min-w-0">
                <div className="truncate text-xs font-semibold text-ink">
                  {user?.full_name || user?.username}
                </div>
                <div className="truncate text-[11px] text-muted">{user?.role_name}</div>
              </div>
            </div>
            <button
              type="button"
              onClick={handleLogout}
              title="Sign out"
              className="rounded p-1.5 text-muted hover:bg-surface hover:text-danger"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex flex-1 flex-col overflow-hidden">
        <header className="flex h-14 shrink-0 items-center justify-between border-b border-border bg-surface px-4 lg:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setSidebarOpen(true)}
              className="rounded p-1.5 text-muted hover:bg-elevated lg:hidden"
              aria-label="Open navigation"
            >
              <Menu className="h-5 w-5" />
            </button>
            <span className="text-xs font-medium text-muted">
              Signed in as <strong className="text-ink">{user?.email}</strong>
            </span>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => navigate("/notifications")}
              className="relative rounded-md border border-border bg-elevated p-2 text-muted hover:text-ink"
              aria-label="Notifications"
            >
              <Bell className="h-4 w-4" />
              {(unreadData?.unread_count ?? 0) > 0 && (
                <span className="absolute -right-1 -top-1 flex h-4 min-w-4 items-center justify-center rounded-full bg-amber px-1 text-[10px] font-bold text-white">
                  {unreadData?.unread_count}
                </span>
              )}
            </button>
            <button
              type="button"
              onClick={toggleTheme}
              className="rounded-md border border-border bg-elevated p-2 text-muted hover:text-ink"
              aria-label="Toggle theme"
              title={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
            >
              {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
          </div>
        </header>

        <main className="flex-1 overflow-y-auto p-4 lg:p-6">
          <div className="mx-auto max-w-7xl">
            <Outlet />
          </div>
        </main>
      </div>

      {/* Toast Notifications */}
      <div className="fixed bottom-4 right-4 z-50 flex w-80 flex-col gap-2">
        {toasts.map((t) => (
          <div
            key={t.id}
            className="flex items-start justify-between gap-2 rounded-lg border border-border bg-surface p-3.5 shadow-lg"
          >
            <div className="flex items-start gap-2.5">
              <CheckCircle2
                className={`mt-0.5 h-4 w-4 shrink-0 ${
                  t.type === "error"
                    ? "text-danger"
                    : t.type === "warning"
                    ? "text-amber"
                    : "text-accent"
                }`}
              />
              <div>
                <div className="text-xs font-semibold text-ink">{t.title}</div>
                {t.description && (
                  <div className="mt-0.5 text-xs text-muted">{t.description}</div>
                )}
              </div>
            </div>
            <button
              type="button"
              onClick={() => removeToast(t.id)}
              className="text-muted hover:text-ink"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
        ))}
      </div>
    </div>
  );
};
