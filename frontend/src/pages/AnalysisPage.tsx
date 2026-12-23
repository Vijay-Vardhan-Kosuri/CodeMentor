import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, Download, Play } from "lucide-react";
import { api, extractErrorMessage } from "../services/api";
import { useAuthStore } from "../store/authStore";
import { useToastStore } from "../store/toastStore";
import { CodeEditor } from "../components/CodeEditor";
import { StatusBadge } from "../components/StatusBadge";
import type { AnalysisReport, PaginatedResponse, Project } from "../types";

export const AnalysisPage: React.FC = () => {
  const qc = useQueryClient();
  const hasPermission = useAuthStore((s) => s.hasPermission);
  const addToast = useToastStore((s) => s.addToast);

  const [projectId, setProjectId] = useState("");
  const [language, setLanguage] = useState("python");
  const [code, setCode] = useState(
    `def process_items(items=[]):\n    try:\n        result = eval("1 + 2")\n        unused_var = 42\n        return result\n    except:\n        return None\n`
  );
  const [useAi, setUseAi] = useState(true);
  const [selectedReport, setSelectedReport] = useState<AnalysisReport | null>(null);
  const [severityFilter, setSeverityFilter] = useState("all");

  const { data: projectsData } = useQuery({
    queryKey: ["projects-select"],
    queryFn: async () => (await api.get<PaginatedResponse<Project>>("/projects/")).data,
  });

  const { data: reportsData, isLoading } = useQuery({
    queryKey: ["analysis-reports"],
    queryFn: async () => (await api.get<PaginatedResponse<AnalysisReport>>("/analysis/")).data,
  });

  const runAnalysisMut = useMutation({
    mutationFn: () =>
      api.post<AnalysisReport>("/analysis/run/", {
        project_id: projectId || undefined,
        code: projectId ? undefined : code,
        language,
        use_ai: useAi,
      }),
    onSuccess: (res) => {
      qc.invalidateQueries({ queryKey: ["analysis-reports"] });
      setSelectedReport(res.data);
      addToast({
        type: "success",
        title: "Analysis complete",
        description: `Quality score: ${res.data.quality_score}/100`,
      });
    },
    onError: (err) =>
      addToast({ type: "error", title: "Analysis failed", description: extractErrorMessage(err) }),
  });

  const resolveFindingMut = useMutation({
    mutationFn: ({ findingId, status }: { findingId: string; status: string }) =>
      api.post(`/analysis/findings/${findingId}/resolve/`, { resolution_status: status }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["analysis-reports"] });
      if (selectedReport) {
        api.get<AnalysisReport>(`/analysis/${selectedReport.id}/`).then((r) => setSelectedReport(r.data));
      }
    },
  });

  const handleExport = async (reportId: string, format: "json" | "pdf") => {
    try {
      const res = await api.get(`/reports/${reportId}/export/${format}/`, {
        responseType: "blob",
      });
      const url = URL.createObjectURL(res.data);
      const a = document.createElement("a");
      a.href = url;
      a.download = `analysis-report.${format}`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      addToast({ type: "error", title: "Export failed", description: extractErrorMessage(err) });
    }
  };

  const reports = reportsData?.results ?? [];
  const activeReport = selectedReport || reports[0] || null;
  const filteredFindings = (activeReport?.findings ?? []).filter(
    (f) => severityFilter === "all" || f.severity === severityFilter
  );

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-ink">AI & Static Code Analysis</h1>
        <p className="text-sm text-muted">
          Detect bugs, complexity hotspots, unused symbols, and anti-patterns across files or entire projects.
        </p>
      </div>

      {hasPermission("analysis.run") && (
        <div className="rounded-lg border border-border bg-surface p-5 space-y-4">
          <div className="grid grid-cols-1 gap-3 md:grid-cols-4">
            <select
              value={projectId}
              onChange={(e) => setProjectId(e.target.value)}
              className="rounded-md border border-border bg-elevated px-3 py-2 text-sm text-ink"
            >
              <option value="">Analyze Code Snippet Below</option>
              {(projectsData?.results ?? []).map((p) => (
                <option key={p.id} value={p.id}>
                  Project: {p.name}
                </option>
              ))}
            </select>

            <select
              value={language}
              onChange={(e) => setLanguage(e.target.value)}
              disabled={Boolean(projectId)}
              className="rounded-md border border-border bg-elevated px-3 py-2 text-sm text-ink disabled:opacity-50"
            >
              {["python", "typescript", "javascript", "java", "go", "rust", "cpp", "csharp", "php", "sql"].map(
                (l) => (
                  <option key={l} value={l}>
                    {l}
                  </option>
                )
              )}
            </select>

            <label className="flex items-center gap-2 text-sm text-ink">
              <input
                type="checkbox"
                checked={useAi}
                onChange={(e) => setUseAi(e.target.checked)}
                className="h-4 w-4 accent-accent"
              />
              Include LLM Deep Analysis
            </label>

            <button
              type="button"
              onClick={() => runAnalysisMut.mutate()}
              disabled={runAnalysisMut.isPending}
              className="inline-flex items-center justify-center gap-2 rounded-md bg-accent px-4 py-2 text-sm font-semibold text-white hover:bg-accent-hover disabled:opacity-50"
            >
              <Play className="h-4 w-4" />
              {runAnalysisMut.isPending ? "Analyzing..." : "Run Analysis"}
            </button>
          </div>

          {!projectId && (
            <CodeEditor value={code} onChange={setCode} language={language} height="240px" />
          )}
        </div>
      )}

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        <div className="rounded-lg border border-border bg-surface p-4 lg:col-span-4">
          <h2 className="mb-3 text-sm font-semibold text-ink">Analysis History</h2>
          {isLoading ? (
            <div className="text-xs text-muted">Loading reports...</div>
          ) : reports.length === 0 ? (
            <div className="text-xs text-muted">No analysis reports yet.</div>
          ) : (
            <div className="space-y-2">
              {reports.map((r) => (
                <button
                  key={r.id}
                  type="button"
                  onClick={() => setSelectedReport(r)}
                  className={`w-full rounded-md border p-3 text-left ${
                    activeReport?.id === r.id
                      ? "border-accent bg-accent/10"
                      : "border-border bg-elevated/60 hover:bg-elevated"
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className="truncate text-sm font-medium text-ink">{r.title}</span>
                    <span className="text-xs font-bold text-accent">{r.quality_score}/100</span>
                  </div>
                  <div className="mt-1 text-xs text-muted">
                    {r.language} · {r.findings.length} findings
                  </div>
                </button>
              ))}
            </div>
          )}
        </div>

        <div className="rounded-lg border border-border bg-surface p-5 lg:col-span-8">
          {!activeReport ? (
            <div className="py-12 text-center text-sm text-muted">
              Select or run an analysis to inspect findings.
            </div>
          ) : (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border pb-3">
                <div>
                  <h2 className="text-lg font-bold text-ink">{activeReport.title}</h2>
                  <p className="text-xs text-muted">{activeReport.summary}</p>
                </div>
                <div className="flex gap-2">
                  {hasPermission("reports.export") && (
                    <>
                      <button
                        type="button"
                        onClick={() => handleExport(activeReport.id, "json")}
                        className="inline-flex items-center gap-1 rounded border border-border bg-elevated px-3 py-1.5 text-xs font-medium text-ink"
                      >
                        <Download className="h-3.5 w-3.5" /> JSON
                      </button>
                      <button
                        type="button"
                        onClick={() => handleExport(activeReport.id, "pdf")}
                        className="inline-flex items-center gap-1 rounded border border-border bg-elevated px-3 py-1.5 text-xs font-medium text-ink"
                      >
                        <Download className="h-3.5 w-3.5" /> PDF
                      </button>
                    </>
                  )}
                </div>
              </div>

              {activeReport.ai_warning && (
                <div className="rounded-md border border-amber/40 bg-amber/10 px-3 py-2 text-xs text-amber">
                  Static analysis completed. AI note: {activeReport.ai_warning}
                </div>
              )}

              <div className="flex items-center gap-2">
                <span className="text-xs text-muted">Filter severity:</span>
                {["all", "critical", "high", "medium", "low", "info"].map((sev) => (
                  <button
                    key={sev}
                    type="button"
                    onClick={() => setSeverityFilter(sev)}
                    className={`rounded px-2.5 py-1 text-xs capitalize ${
                      severityFilter === sev
                        ? "bg-accent text-white"
                        : "bg-elevated text-muted hover:text-ink"
                    }`}
                  >
                    {sev}
                  </button>
                ))}
              </div>

              <div className="space-y-3">
                {filteredFindings.length === 0 ? (
                  <div className="py-6 text-center text-xs text-muted">No findings match this filter.</div>
                ) : (
                  filteredFindings.map((f) => (
                    <div key={f.id} className="rounded-md border border-border bg-elevated p-4">
                      <div className="flex flex-wrap items-start justify-between gap-2">
                        <div className="flex items-center gap-2">
                          <StatusBadge value={f.severity} />
                          <span className="font-semibold text-sm text-ink">{f.title}</span>
                          <span className="font-mono text-xs text-muted">
                            {f.file_name}:{f.line_number}
                          </span>
                        </div>
                        <div className="flex items-center gap-2">
                          <StatusBadge value={f.resolution_status} />
                          {f.resolution_status === "open" && (
                            <button
                              type="button"
                              onClick={() =>
                                resolveFindingMut.mutate({ findingId: f.id, status: "resolved" })
                              }
                              className="inline-flex items-center gap-1 rounded bg-success/15 px-2 py-0.5 text-xs text-success hover:bg-success/25"
                            >
                              <Check className="h-3 w-3" /> Resolve
                            </button>
                          )}
                        </div>
                      </div>
                      <p className="mt-2 text-xs text-muted">{f.description}</p>
                      {f.explanation && (
                        <p className="mt-1.5 text-xs text-ink">
                          <strong>Why:</strong> {f.explanation}
                        </p>
                      )}
                      {f.suggested_fix && (
                        <pre className="mt-2 overflow-x-auto rounded bg-bg p-2 font-mono text-xs text-accent">
                          {f.suggested_fix}
                        </pre>
                      )}
                    </div>
                  ))
                )}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
