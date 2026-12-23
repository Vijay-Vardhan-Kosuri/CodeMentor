import React from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bell, CheckCheck } from "lucide-react";
import { api } from "../services/api";
import { StatusBadge } from "../components/StatusBadge";
import type { NotificationItem, PaginatedResponse } from "../types";

export const NotificationsPage: React.FC = () => {
  const qc = useQueryClient();
  const { data, isLoading } = useQuery({
    queryKey: ["notifications-list"],
    queryFn: async () =>
      (await api.get<PaginatedResponse<NotificationItem>>("/notifications/")).data,
  });

  const markReadMut = useMutation({
    mutationFn: (id: string) => api.post(`/notifications/${id}/mark-read/`),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["notifications-list"] });
      qc.invalidateQueries({ queryKey: ["unread-notifications-count"] });
    },
  });

  const markAllMut = useMutation({
    mutationFn: () => api.post("/notifications/mark-all-read/"),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["notifications-list"] });
      qc.invalidateQueries({ queryKey: ["unread-notifications-count"] });
    },
  });

  const items = data?.results ?? [];

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-ink">Notifications</h1>
          <p className="text-sm text-muted">Real-time analysis, security, team, and review alerts.</p>
        </div>
        <button
          type="button"
          onClick={() => markAllMut.mutate()}
          className="inline-flex items-center gap-1.5 rounded-md border border-border bg-surface px-3.5 py-2 text-sm font-medium text-ink hover:bg-elevated"
        >
          <CheckCheck className="h-4 w-4" /> Mark All Read
        </button>
      </div>

      <div className="rounded-lg border border-border bg-surface divide-y divide-border">
        {isLoading ? (
          <div className="p-8 text-center text-xs text-muted">Loading notifications...</div>
        ) : items.length === 0 ? (
          <div className="p-8 text-center text-xs text-muted">No notifications yet.</div>
        ) : (
          items.map((n) => (
            <div
              key={n.id}
              className={`flex items-start justify-between gap-4 p-4 ${
                n.is_read ? "opacity-70" : "bg-accent/5"
              }`}
            >
              <div className="flex items-start gap-3">
                <Bell className="mt-0.5 h-4 w-4 text-accent" />
                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-semibold text-ink">{n.title}</span>
                    <StatusBadge value={n.category} />
                  </div>
                  <p className="mt-1 text-xs text-muted">{n.message}</p>
                </div>
              </div>
              {!n.is_read && (
                <button
                  type="button"
                  onClick={() => markReadMut.mutate(n.id)}
                  className="shrink-0 rounded bg-elevated px-2.5 py-1 text-xs text-ink hover:bg-border/40"
                >
                  Mark read
                </button>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  );
};
