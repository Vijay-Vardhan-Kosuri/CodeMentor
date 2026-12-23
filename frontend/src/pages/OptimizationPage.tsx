import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Zap } from "lucide-react";
import { api, extractErrorMessage } from "../services/api";
import { useAuthStore } from "../store/authStore";
import { useToastStore } from "../store/toastStore";
import { CodeEditor } from "../components/CodeEditor";
import { DiffViewer } from "../components/DiffViewer";

interface OptimizationItem {
  id: string;
  language: string;
  focus: string;
  original_code: string;
  optimized_code: string;
  time_complexity_before: string;
  time_complexity_after: string;
  space_complexity_before: string;
  space_complexity_after: string;
  recommendations: Array<{
    title: string;
    category: string;
    impact: string;
    explanation: string;
  }>;
}

export const OptimizationPage: React.FC = () => {
  const qc = useQueryClient();
  const hasPermission = useAuthStore((s) => s.hasPermission);
  const addToast = useToastStore((s) => s.addToast);
  const [language, setLanguage] = useState("python");
  const [focus, setFocus] = useState("performance_and_readability");
  const [code, setCode] = useState(
    `def find_duplicates(nums):\n    dups = []\n    for i in range(len(nums)):\n        for j in range(i + 1, len(nums)):\n            if nums[i] == nums[j] and nums[i] not in dups:\n                dups.append(nums[i])\n    return dups\n`
  );
  const [current, setCurrent] = useState<OptimizationItem | null>(null);

  const { data: history } = useQuery({
    queryKey: ["optimizations"],
    queryFn: async () =>
      (await api.get<{ results: OptimizationItem[] }>("/optimization/")).data.results,
  });

  const optimizeMut = useMutation({
    mutationFn: () =>
      api.post<OptimizationItem>("/optimization/optimize/", { code, language, focus }),
    onSuccess: (res) => {
      setCurrent(res.data);
      qc.invalidateQueries({ queryKey: ["optimizations"] });
      addToast({ type: "success", title: "Optimization complete" });
    },
    onError: (err) =>
      addToast({ type: "error", title: "Optimization failed", description: extractErrorMessage(err) }),
  });

  const active = current || history?.[0] || null;

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-ink">Code Optimization Engine</h1>
        <p className="text-sm text-muted">
          Analyze time & space complexity and compare original vs. refactored code side-by-side.
        </p>
      </div>

      <div className="rounded-lg border border-border bg-surface p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex gap-2">
            <select
              value={language}
              onChange={(e) => setLanguage(e.target.value)}
              className="rounded border border-border bg-elevated px-3 py-1.5 text-sm text-ink"
            >
              {["python", "typescript", "javascript", "java", "go", "rust", "sql"].map((l) => (
                <option key={l} value={l}>
                  {l}
                </option>
              ))}
            </select>
            <select
              value={focus}
              onChange={(e) => setFocus(e.target.value)}
              className="rounded border border-border bg-elevated px-3 py-1.5 text-sm text-ink"
            >
              <option value="performance_and_readability">Performance & Readability</option>
              <option value="memory_efficiency">Memory Efficiency</option>
              <option value="database_queries">Database Query Optimization</option>
              <option value="maintainability">Maintainability & Refactoring</option>
            </select>
          </div>
          <button
            type="button"
            onClick={() => optimizeMut.mutate()}
            disabled={optimizeMut.isPending || !hasPermission("optimization.run")}
            title={!hasPermission("optimization.run") ? "Your role has read-only access" : undefined}
            className="inline-flex items-center gap-1.5 rounded-md bg-accent px-4 py-2 text-sm font-semibold text-white hover:bg-accent-hover disabled:opacity-50"
          >
            <Zap className="h-4 w-4" />
            {optimizeMut.isPending ? "Optimizing..." : "Optimize Code"}
          </button>
        </div>

        <CodeEditor value={code} onChange={setCode} language={language} height="220px" />
      </div>

      {active && (
        <div className="rounded-lg border border-border bg-surface p-5 space-y-4">
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
            <div className="rounded border border-border bg-elevated p-3">
              <div className="text-xs text-muted">Time (Before)</div>
              <div className="mt-1 font-mono text-sm font-bold text-amber">
                {active.time_complexity_before || "N/A"}
              </div>
            </div>
            <div className="rounded border border-border bg-elevated p-3">
              <div className="text-xs text-muted">Time (After)</div>
              <div className="mt-1 font-mono text-sm font-bold text-success">
                {active.time_complexity_after || "N/A"}
              </div>
            </div>
            <div className="rounded border border-border bg-elevated p-3">
              <div className="text-xs text-muted">Space (Before)</div>
              <div className="mt-1 font-mono text-sm font-bold text-amber">
                {active.space_complexity_before || "N/A"}
              </div>
            </div>
            <div className="rounded border border-border bg-elevated p-3">
              <div className="text-xs text-muted">Space (After)</div>
              <div className="mt-1 font-mono text-sm font-bold text-success">
                {active.space_complexity_after || "N/A"}
              </div>
            </div>
          </div>

          <DiffViewer
            original={active.original_code}
            modified={active.optimized_code}
            language={active.language}
            height="340px"
          />

          {active.recommendations?.length > 0 && (
            <div className="space-y-2">
              <h3 className="text-sm font-semibold text-ink">Recommendations</h3>
              {active.recommendations.map((rec, i) => (
                <div key={i} className="rounded border border-border bg-elevated p-3 text-xs">
                  <div className="font-semibold text-ink">{rec.title}</div>
                  <div className="mt-1 text-muted">{rec.explanation}</div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
};
