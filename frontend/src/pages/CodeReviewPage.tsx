import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, MessageSquarePlus, Sparkles, X } from "lucide-react";
import { api, extractErrorMessage } from "../services/api";
import { useAuthStore } from "../store/authStore";
import { useToastStore } from "../store/toastStore";
import { CodeEditor } from "../components/CodeEditor";
import { StatusBadge } from "../components/StatusBadge";

interface ReviewSubmission {
  id: string;
  title: string;
  description: string;
  language: string;
  source_code: string;
  status: string;
  ai_summary: string;
  maintainability_score: number | null;
  submitted_by_username: string;
  comments: Array<{
    id: string;
    author_username: string;
    is_ai_generated: boolean;
    line_number: number;
    severity: string;
    body: string;
  }>;
}

export const CodeReviewPage: React.FC = () => {
  const qc = useQueryClient();
  const hasPermission = useAuthStore((s) => s.hasPermission);
  const addToast = useToastStore((s) => s.addToast);

  const [title, setTitle] = useState("");
  const [language, setLanguage] = useState("python");
  const [code, setCode] = useState("");
  const [selected, setSelected] = useState<ReviewSubmission | null>(null);
  const [commentBody, setCommentBody] = useState("");

  const { data: reviews } = useQuery({
    queryKey: ["code-reviews"],
    queryFn: async () =>
      (await api.get<{ results: ReviewSubmission[] }>("/reviews/")).data.results,
  });

  const submitMut = useMutation({
    mutationFn: () =>
      api.post<ReviewSubmission>("/reviews/", {
        title,
        language,
        source_code: code,
      }),
    onSuccess: (res) => {
      setTitle("");
      setCode("");
      setSelected(res.data);
      qc.invalidateQueries({ queryKey: ["code-reviews"] });
      addToast({ type: "success", title: "Submitted for review" });
    },
    onError: (err) =>
      addToast({ type: "error", title: "Submission failed", description: extractErrorMessage(err) }),
  });

  const aiReviewMut = useMutation({
    mutationFn: (id: string) => api.post<ReviewSubmission>(`/reviews/${id}/run-ai-review/`),
    onSuccess: (res) => {
      setSelected(res.data);
      qc.invalidateQueries({ queryKey: ["code-reviews"] });
      addToast({ type: "success", title: "AI review complete" });
    },
    onError: (err) =>
      addToast({ type: "error", title: "AI review failed", description: extractErrorMessage(err) }),
  });

  const commentMut = useMutation({
    mutationFn: (id: string) =>
      api.post(`/reviews/${id}/comments/`, { body: commentBody, line_number: 1 }),
    onSuccess: () => {
      setCommentBody("");
      if (selected) {
        api.get<ReviewSubmission>(`/reviews/${selected.id}/`).then((r) => setSelected(r.data));
      }
      qc.invalidateQueries({ queryKey: ["code-reviews"] });
    },
  });

  const decisionMut = useMutation({
    mutationFn: ({ id, action }: { id: string; action: "approve" | "request-changes" }) =>
      api.post<ReviewSubmission>(`/reviews/${id}/${action}/`),
    onSuccess: (res) => {
      setSelected(res.data);
      qc.invalidateQueries({ queryKey: ["code-reviews"] });
      addToast({ type: "info", title: `Review marked ${res.data.status}` });
    },
  });

  const active = selected || reviews?.[0] || null;

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-ink">AI & Peer Code Review</h1>
        <p className="text-sm text-muted">
          Submit code for review, generate AI review comments, and approve or request changes.
        </p>
      </div>

      {hasPermission("reviews.submit") && (
        <div className="rounded-lg border border-border bg-surface p-4 space-y-3">
          <div className="flex flex-wrap gap-2">
            <input
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Review title (e.g. Refactor auth middleware)"
              className="flex-1 rounded border border-border bg-elevated px-3 py-1.5 text-sm text-ink"
            />
            <select
              value={language}
              onChange={(e) => setLanguage(e.target.value)}
              className="rounded border border-border bg-elevated px-3 py-1.5 text-sm text-ink"
            >
              {["python", "typescript", "javascript", "java", "go"].map((l) => (
                <option key={l} value={l}>
                  {l}
                </option>
              ))}
            </select>
            <button
              type="button"
              onClick={() => submitMut.mutate()}
              disabled={!title.trim() || !code.trim() || submitMut.isPending}
              className="rounded bg-accent px-4 py-1.5 text-sm font-medium text-white disabled:opacity-50"
            >
              Submit for Review
            </button>
          </div>
          <CodeEditor value={code} onChange={setCode} language={language} height="160px" />
        </div>
      )}

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        <div className="rounded-lg border border-border bg-surface p-4 lg:col-span-4">
          <h2 className="mb-3 text-sm font-semibold text-ink">Review Queue</h2>
          <div className="space-y-2">
            {(reviews ?? []).map((r) => (
              <button
                key={r.id}
                type="button"
                onClick={() => setSelected(r)}
                className={`w-full rounded border p-3 text-left ${
                  active?.id === r.id ? "border-accent bg-accent/10" : "border-border bg-elevated/60"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="truncate text-sm font-medium text-ink">{r.title}</span>
                  <StatusBadge value={r.status} />
                </div>
                <div className="mt-1 text-xs text-muted">
                  by {r.submitted_by_username} · {r.comments.length} comments
                </div>
              </button>
            ))}
          </div>
        </div>

        <div className="rounded-lg border border-border bg-surface p-5 lg:col-span-8">
          {!active ? (
            <div className="py-12 text-center text-sm text-muted">Select a review submission.</div>
          ) : (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border pb-3">
                <div>
                  <h2 className="text-lg font-bold text-ink">{active.title}</h2>
                  <StatusBadge value={active.status} />
                </div>
                <div className="flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={() => aiReviewMut.mutate(active.id)}
                    disabled={aiReviewMut.isPending}
                    className="inline-flex items-center gap-1 rounded bg-accent px-3 py-1.5 text-xs font-medium text-white"
                  >
                    <Sparkles className="h-3.5 w-3.5" /> Run AI Review
                  </button>
                  {hasPermission("reviews.approve") && (
                    <>
                      <button
                        type="button"
                        onClick={() => decisionMut.mutate({ id: active.id, action: "approve" })}
                        className="inline-flex items-center gap-1 rounded bg-success px-3 py-1.5 text-xs font-medium text-white"
                      >
                        <Check className="h-3.5 w-3.5" /> Approve
                      </button>
                      <button
                        type="button"
                        onClick={() =>
                          decisionMut.mutate({ id: active.id, action: "request-changes" })
                        }
                        className="inline-flex items-center gap-1 rounded bg-amber px-3 py-1.5 text-xs font-medium text-white"
                      >
                        <X className="h-3.5 w-3.5" /> Request Changes
                      </button>
                    </>
                  )}
                </div>
              </div>

              {active.ai_summary && (
                <div className="rounded border border-border bg-elevated p-3 text-xs text-ink">
                  <strong>AI Summary:</strong> {active.ai_summary}
                </div>
              )}

              <CodeEditor value={active.source_code} language={active.language} height="220px" readOnly />

              <div className="space-y-2">
                <h3 className="text-xs font-semibold uppercase text-muted">Review Comments</h3>
                {active.comments.map((c) => (
                  <div key={c.id} className="rounded border border-border bg-elevated p-3 text-xs">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-ink">
                        {c.is_ai_generated ? "AI Reviewer" : c.author_username} · Line {c.line_number}
                      </span>
                      <StatusBadge value={c.severity} />
                    </div>
                    <p className="mt-1 whitespace-pre-wrap text-ink">{c.body}</p>
                  </div>
                ))}
              </div>

              {hasPermission("reviews.comment") && (
                <div className="flex gap-2">
                  <input
                    value={commentBody}
                    onChange={(e) => setCommentBody(e.target.value)}
                    placeholder="Add a review comment..."
                    className="flex-1 rounded border border-border bg-elevated px-3 py-2 text-sm text-ink"
                  />
                  <button
                    type="button"
                    onClick={() => commentMut.mutate(active.id)}
                    disabled={!commentBody.trim()}
                    className="inline-flex items-center gap-1 rounded bg-accent px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
                  >
                    <MessageSquarePlus className="h-4 w-4" /> Comment
                  </button>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
