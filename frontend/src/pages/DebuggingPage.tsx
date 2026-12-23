import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bug, Check, X } from "lucide-react";
import { api, extractErrorMessage } from "../services/api";
import { useAuthStore } from "../store/authStore";
import { useToastStore } from "../store/toastStore";
import { CodeEditor } from "../components/CodeEditor";
import { DiffViewer } from "../components/DiffViewer";
import { StatusBadge } from "../components/StatusBadge";

interface DebugSessionItem {
  id: string;
  language: string;
  error_message: string;
  original_code: string;
  root_cause: string;
  error_type: string;
  explanation: string;
  suggested_code: string;
  fix_steps: string[];
  status: "pending" | "accepted" | "rejected";
}

export const DebuggingPage: React.FC = () => {
  const qc = useQueryClient();
  const hasPermission = useAuthStore((s) => s.hasPermission);
  const addToast = useToastStore((s) => s.addToast);
  const [language, setLanguage] = useState("python");
  const [errorMessage, setErrorMessage] = useState(
    "TypeError: unsupported operand type(s) for +: 'int' and 'NoneType'"
  );
  const [code, setCode] = useState(
    `def calculate_total(items):\n    total = 0\n    for item in items:\n        total += item.get("price")\n    return total\n`
  );
  const [current, setCurrent] = useState<DebugSessionItem | null>(null);

  const { data: history } = useQuery({
    queryKey: ["debug-sessions"],
    queryFn: async () =>
      (await api.get<{ results: DebugSessionItem[] }>("/debugging/")).data.results,
  });

  const diagnoseMut = useMutation({
    mutationFn: () =>
      api.post<DebugSessionItem>("/debugging/diagnose/", {
        code,
        error_message: errorMessage,
        language,
      }),
    onSuccess: (res) => {
      setCurrent(res.data);
      qc.invalidateQueries({ queryKey: ["debug-sessions"] });
      addToast({ type: "success", title: "Diagnosis ready" });
    },
    onError: (err) =>
      addToast({ type: "error", title: "Diagnosis failed", description: extractErrorMessage(err) }),
  });

  const respondMut = useMutation({
    mutationFn: ({ id, action }: { id: string; action: "accept" | "reject" }) =>
      api.post<DebugSessionItem>(`/debugging/${id}/${action}/`),
    onSuccess: (res) => {
      setCurrent(res.data);
      if (res.data.status === "accepted") {
        setCode(res.data.suggested_code);
      }
      qc.invalidateQueries({ queryKey: ["debug-sessions"] });
      addToast({
        type: "info",
        title: res.data.status === "accepted" ? "Fix accepted" : "Fix rejected",
      });
    },
  });

  const active = current || history?.[0] || null;

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-ink">AI Debugging Assistant</h1>
        <p className="text-sm text-muted">
          Diagnose stack traces and logical errors. Original code is never modified without your explicit confirmation.
        </p>
      </div>

      <div className="rounded-lg border border-border bg-surface p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <select
            value={language}
            onChange={(e) => setLanguage(e.target.value)}
            className="rounded border border-border bg-elevated px-3 py-1.5 text-sm text-ink"
          >
            {["python", "typescript", "javascript", "java", "go", "rust"].map((l) => (
              <option key={l} value={l}>
                {l}
              </option>
            ))}
          </select>
          <button
            type="button"
            onClick={() => diagnoseMut.mutate()}
            disabled={diagnoseMut.isPending || !hasPermission("debugging.run")}
            title={!hasPermission("debugging.run") ? "Your role has read-only access" : undefined}
            className="inline-flex items-center gap-1.5 rounded-md bg-accent px-4 py-2 text-sm font-semibold text-white hover:bg-accent-hover disabled:opacity-50"
          >
            <Bug className="h-4 w-4" />
            {diagnoseMut.isPending ? "Diagnosing..." : "Diagnose Bug"}
          </button>
        </div>

        <textarea
          value={errorMessage}
          onChange={(e) => setErrorMessage(e.target.value)}
          rows={3}
          placeholder="Paste exception message or stack trace..."
          className="w-full rounded-md border border-border bg-elevated p-3 font-mono text-xs text-ink"
        />
        <CodeEditor value={code} onChange={setCode} language={language} height="220px" />
      </div>

      {active && (
        <div className="rounded-lg border border-border bg-surface p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <h2 className="text-base font-bold text-ink">
                Root Cause: {active.error_type || "Bug Diagnosis"}
              </h2>
              <StatusBadge value={active.status} />
            </div>

            {active.status === "pending" && (
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => respondMut.mutate({ id: active.id, action: "accept" })}
                  className="inline-flex items-center gap-1 rounded bg-success px-3 py-1.5 text-xs font-semibold text-white"
                >
                  <Check className="h-3.5 w-3.5" /> Accept Fix
                </button>
                <button
                  type="button"
                  onClick={() => respondMut.mutate({ id: active.id, action: "reject" })}
                  className="inline-flex items-center gap-1 rounded border border-danger/50 bg-danger/10 px-3 py-1.5 text-xs font-semibold text-danger"
                >
                  <X className="h-3.5 w-3.5" /> Reject
                </button>
              </div>
            )}
          </div>

          <p className="text-sm text-ink">{active.root_cause}</p>
          <p className="text-xs text-muted">{active.explanation}</p>

          <DiffViewer
            original={active.original_code}
            modified={active.suggested_code}
            language={active.language}
            height="320px"
          />
        </div>
      )}
    </div>
  );
};
