import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ShieldAlert } from "lucide-react";
import { api, extractErrorMessage } from "../services/api";
import { useToastStore } from "../store/toastStore";
import { CodeEditor } from "../components/CodeEditor";
import { StatusBadge } from "../components/StatusBadge";
import type { PaginatedResponse, Project } from "../types";

interface SecurityScanItem {
  id: string;
  title: string;
  findings_count: number;
  confirmed_count: number;
  potential_count: number;
  findings: Array<{
    title: string;
    description: string;
    file_name: string;
    line_number: number;
    severity: string;
    certainty: "confirmed" | "potential";
    scanner: string;
  }>;
  created_at: string;
}

export const SecurityPage: React.FC = () => {
  const qc = useQueryClient();
  const addToast = useToastStore((s) => s.addToast);
  const [projectId, setProjectId] = useState("");
  const [code, setCode] = useState(
    `import subprocess\nAPI_KEY = "sk_live_hardcoded_secret_12345"\nquery = f"SELECT * FROM users WHERE id = {user_id}"\nsubprocess.Popen(user_input, shell=True)\n`
  );
  const [current, setCurrent] = useState<SecurityScanItem | null>(null);

  const { data: projects } = useQuery({
    queryKey: ["projects-sec"],
    queryFn: async () => (await api.get<PaginatedResponse<Project>>("/projects/")).data.results,
  });

  const { data: scans } = useQuery({
    queryKey: ["security-scans"],
    queryFn: async () =>
      (await api.get<{ results: SecurityScanItem[] }>("/security/")).data.results,
  });

  const scanMut = useMutation({
    mutationFn: () =>
      api.post<SecurityScanItem>("/security/scan/", {
        project_id: projectId || undefined,
        code: projectId ? undefined : code,
        language: "python",
      }),
    onSuccess: (res) => {
      setCurrent(res.data);
      qc.invalidateQueries({ queryKey: ["security-scans"] });
      addToast({
        type: res.data.confirmed_count > 0 ? "warning" : "success",
        title: "Security scan complete",
        description: `${res.data.confirmed_count} confirmed, ${res.data.potential_count} potential.`,
      });
    },
    onError: (err) =>
      addToast({ type: "error", title: "Scan failed", description: extractErrorMessage(err) }),
  });

  const active = current || scans?.[0] || null;

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-ink">Security Vulnerability Scanner</h1>
        <p className="text-sm text-muted">
          Detect hardcoded credentials, SQL injection, unsafe execution, and insecure patterns using Bandit & pattern engines.
        </p>
      </div>

      <div className="rounded-lg border border-border bg-surface p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <select
            value={projectId}
            onChange={(e) => setProjectId(e.target.value)}
            className="rounded border border-border bg-elevated px-3 py-1.5 text-sm text-ink"
          >
            <option value="">Scan Code Snippet Below</option>
            {(projects ?? []).map((p) => (
              <option key={p.id} value={p.id}>
                Project: {p.name}
              </option>
            ))}
          </select>
          <button
            type="button"
            onClick={() => scanMut.mutate()}
            disabled={scanMut.isPending}
            className="inline-flex items-center gap-1.5 rounded-md bg-accent px-4 py-2 text-sm font-semibold text-white hover:bg-accent-hover disabled:opacity-50"
          >
            <ShieldAlert className="h-4 w-4" />
            {scanMut.isPending ? "Scanning..." : "Run Security Scan"}
          </button>
        </div>
        {!projectId && <CodeEditor value={code} onChange={setCode} language="python" height="200px" />}
      </div>

      {active && (
        <div className="rounded-lg border border-border bg-surface p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border pb-3">
            <h2 className="text-base font-bold text-ink">{active.title}</h2>
            <div className="flex gap-3 text-xs font-semibold">
              <span className="text-danger">Confirmed: {active.confirmed_count}</span>
              <span className="text-amber">Potential: {active.potential_count}</span>
            </div>
          </div>

          {active.findings.length === 0 ? (
            <div className="py-6 text-center text-xs text-success">
              No security vulnerabilities detected.
            </div>
          ) : (
            <div className="space-y-2.5">
              {active.findings.map((f, idx) => (
                <div key={idx} className="rounded border border-border bg-elevated p-3.5 text-xs">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <StatusBadge value={f.severity} />
                      <StatusBadge value={f.certainty} />
                      <span className="font-semibold text-ink">{f.title}</span>
                    </div>
                    <span className="font-mono text-muted">
                      {f.file_name}:{f.line_number} ({f.scanner})
                    </span>
                  </div>
                  <p className="mt-1.5 text-muted">{f.description}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
};
