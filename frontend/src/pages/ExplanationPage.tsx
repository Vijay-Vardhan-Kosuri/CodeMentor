import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BookOpen } from "lucide-react";
import { api, extractErrorMessage } from "../services/api";
import { useToastStore } from "../store/toastStore";
import { CodeEditor } from "../components/CodeEditor";

interface ExplanationItem {
  id: string;
  language: string;
  level: "beginner" | "intermediate" | "advanced";
  source_code: string;
  overview: string;
  execution_flow: string[];
  line_explanations: Array<{ line_range: string; explanation: string }>;
  dependencies: string[];
  concepts: Array<{ name: string; description: string }>;
  created_at: string;
}

export const ExplanationPage: React.FC = () => {
  const qc = useQueryClient();
  const addToast = useToastStore((s) => s.addToast);
  const [language, setLanguage] = useState("python");
  const [level, setLevel] = useState<"beginner" | "intermediate" | "advanced">("intermediate");
  const [code, setCode] = useState(
    `def binary_search(arr, target):\n    low, high = 0, len(arr) - 1\n    while low <= high:\n        mid = (low + high) // 2\n        if arr[mid] == target:\n            return mid\n        elif arr[mid] < target:\n            low = mid + 1\n        else:\n            high = mid - 1\n    return -1\n`
  );
  const [result, setResult] = useState<ExplanationItem | null>(null);

  const { data: history } = useQuery({
    queryKey: ["code-explanations"],
    queryFn: async () =>
      (await api.get<{ results: ExplanationItem[] }>("/explanations/")).data.results,
  });

  const explainMut = useMutation({
    mutationFn: () =>
      api.post<ExplanationItem>("/explanations/explain/", { code, language, level }),
    onSuccess: (res) => {
      setResult(res.data);
      qc.invalidateQueries({ queryKey: ["code-explanations"] });
      addToast({ type: "success", title: "Explanation generated" });
    },
    onError: (err) =>
      addToast({ type: "error", title: "Explanation failed", description: extractErrorMessage(err) }),
  });

  const active = result || history?.[0] || null;

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-ink">Line-by-Line Code Explanation</h1>
        <p className="text-sm text-muted">
          Understand unfamiliar codebases, execution flow, and concepts tailored to your experience level.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        <div className="space-y-3 rounded-lg border border-border bg-surface p-4 lg:col-span-6">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <select
              value={language}
              onChange={(e) => setLanguage(e.target.value)}
              className="rounded border border-border bg-elevated px-3 py-1.5 text-sm text-ink"
            >
              {["python", "typescript", "javascript", "java", "go", "rust", "cpp", "sql"].map((l) => (
                <option key={l} value={l}>
                  {l}
                </option>
              ))}
            </select>

            <div className="flex rounded-md border border-border bg-elevated p-0.5">
              {(["beginner", "intermediate", "advanced"] as const).map((lvl) => (
                <button
                  key={lvl}
                  type="button"
                  onClick={() => setLevel(lvl)}
                  className={`rounded px-3 py-1 text-xs font-medium capitalize ${
                    level === lvl ? "bg-accent text-white" : "text-muted hover:text-ink"
                  }`}
                >
                  {lvl}
                </button>
              ))}
            </div>

            <button
              type="button"
              onClick={() => explainMut.mutate()}
              disabled={explainMut.isPending}
              className="inline-flex items-center gap-1.5 rounded-md bg-accent px-4 py-1.5 text-sm font-medium text-white hover:bg-accent-hover disabled:opacity-50"
            >
              <BookOpen className="h-4 w-4" />
              {explainMut.isPending ? "Explaining..." : "Explain Code"}
            </button>
          </div>
          <CodeEditor value={code} onChange={setCode} language={language} height="420px" />
        </div>

        <div className="rounded-lg border border-border bg-surface p-5 lg:col-span-6">
          {!active ? (
            <div className="flex h-96 items-center justify-center text-sm text-muted">
              Click "Explain Code" to receive a structured breakdown alongside your source code.
            </div>
          ) : (
            <div className="space-y-4">
              <div className="flex items-center justify-between border-b border-border pb-2">
                <h2 className="text-base font-semibold text-ink">Explanation ({active.level})</h2>
                <span className="text-xs text-muted">{active.language}</span>
              </div>
              <div>
                <h3 className="text-xs font-semibold uppercase text-muted">Overview</h3>
                <p className="mt-1 text-sm text-ink leading-relaxed">{active.overview}</p>
              </div>
              {active.line_explanations?.length > 0 && (
                <div>
                  <h3 className="text-xs font-semibold uppercase text-muted">Line Breakdown</h3>
                  <div className="mt-2 space-y-2">
                    {active.line_explanations.map((item, idx) => (
                      <div key={idx} className="rounded border border-border bg-elevated p-2.5 text-xs">
                        <span className="font-mono font-semibold text-accent">
                          Lines {item.line_range}:
                        </span>{" "}
                        <span className="text-ink">{item.explanation}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
              {active.execution_flow?.length > 0 && (
                <div>
                  <h3 className="text-xs font-semibold uppercase text-muted">Execution Flow</h3>
                  <ol className="mt-1 list-inside list-decimal space-y-1 text-xs text-ink">
                    {active.execution_flow.map((step, i) => (
                      <li key={i}>{step}</li>
                    ))}
                  </ol>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
