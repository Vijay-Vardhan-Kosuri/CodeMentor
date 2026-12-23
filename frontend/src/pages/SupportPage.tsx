import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { HelpCircle, Send } from "lucide-react";
import { api, extractErrorMessage } from "../services/api";
import { useAuthStore } from "../store/authStore";
import { useToastStore } from "../store/toastStore";
import { StatusBadge } from "../components/StatusBadge";

interface Ticket {
  id: string;
  user_email: string;
  subject: string;
  description: string;
  priority: string;
  status: string;
  resolution_notes: string;
  created_at: string;
}

export const SupportPage: React.FC = () => {
  const qc = useQueryClient();
  const hasPermission = useAuthStore((s) => s.hasPermission);
  const addToast = useToastStore((s) => s.addToast);
  const [subject, setSubject] = useState("");
  const [description, setDescription] = useState("");
  const [priority, setPriority] = useState("medium");

  const { data: tickets } = useQuery({
    queryKey: ["support-tickets"],
    queryFn: async () => (await api.get<{ results: Ticket[] }>("/support/")).data.results,
  });

  const createMut = useMutation({
    mutationFn: () => api.post("/support/", { subject, description, priority }),
    onSuccess: () => {
      setSubject("");
      setDescription("");
      qc.invalidateQueries({ queryKey: ["support-tickets"] });
      addToast({ type: "success", title: "Support ticket submitted" });
    },
    onError: (err) =>
      addToast({ type: "error", title: "Error", description: extractErrorMessage(err) }),
  });

  const resolveMut = useMutation({
    mutationFn: (id: string) =>
      api.post(`/support/${id}/resolve/`, { resolution_notes: "Resolved by administrator." }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["support-tickets"] });
      addToast({ type: "success", title: "Ticket resolved" });
    },
  });

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-ink">Support Center</h1>
        <p className="text-sm text-muted">Submit technical inquiries or track support requests.</p>
      </div>

      <div className="rounded-lg border border-border bg-surface p-5 space-y-3">
        <h2 className="text-sm font-semibold text-ink">New Support Request</h2>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-4">
          <input
            value={subject}
            onChange={(e) => setSubject(e.target.value)}
            placeholder="Subject"
            className="rounded border border-border bg-elevated px-3 py-2 text-sm text-ink md:col-span-3"
          />
          <select
            value={priority}
            onChange={(e) => setPriority(e.target.value)}
            className="rounded border border-border bg-elevated px-3 py-2 text-sm text-ink"
          >
            <option value="low">Low</option>
            <option value="medium">Medium</option>
            <option value="high">High</option>
            <option value="urgent">Urgent</option>
          </select>
        </div>
        <textarea
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          rows={3}
          placeholder="Describe your issue..."
          className="w-full rounded border border-border bg-elevated p-3 text-sm text-ink"
        />
        <button
          type="button"
          onClick={() => createMut.mutate()}
          disabled={!subject.trim() || !description.trim() || createMut.isPending}
          className="inline-flex items-center gap-1.5 rounded bg-accent px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
        >
          <Send className="h-4 w-4" /> Submit Ticket
        </button>
      </div>

      <div className="space-y-3">
        {(tickets ?? []).map((t) => (
          <div key={t.id} className="rounded-lg border border-border bg-surface p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <HelpCircle className="h-4 w-4 text-accent" />
                <span className="font-semibold text-ink">{t.subject}</span>
                <StatusBadge value={t.priority} />
                <StatusBadge value={t.status} />
              </div>
              {hasPermission("support.manage") && t.status !== "resolved" && (
                <button
                  type="button"
                  onClick={() => resolveMut.mutate(t.id)}
                  className="rounded bg-success px-3 py-1 text-xs font-medium text-white"
                >
                  Mark Resolved
                </button>
              )}
            </div>
            <p className="mt-2 text-xs text-muted">{t.description}</p>
            {t.resolution_notes && (
              <p className="mt-2 rounded bg-elevated p-2 text-xs text-accent">
                Resolution: {t.resolution_notes}
              </p>
            )}
          </div>
        ))}
      </div>
    </div>
  );
};
