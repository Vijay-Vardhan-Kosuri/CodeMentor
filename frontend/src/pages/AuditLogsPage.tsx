import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "../services/api";
import { StatusBadge } from "../components/StatusBadge";

interface AuditRecord {
  id: string;
  actor_email: string;
  action: string;
  resource_type: string;
  resource_id: string;
  severity: string;
  ip_address: string | null;
  created_at: string;
}

export const AuditLogsPage: React.FC = () => {
  const [search, setSearch] = useState("");
  const { data, isLoading } = useQuery({
    queryKey: ["audit-logs", search],
    queryFn: async () =>
      (await api.get<{ results: AuditRecord[] }>("/audit-logs/", { params: { search } })).data,
  });

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-ink">Immutable Audit Logs</h1>
          <p className="text-sm text-muted">
            Tamper-protected security, RBAC, and administrative event records.
          </p>
        </div>
        <input
          type="search"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Filter by action or email..."
          className="rounded-md border border-border bg-surface px-3 py-2 text-sm text-ink"
        />
      </div>

      <div className="overflow-x-auto rounded-lg border border-border bg-surface">
        <table className="w-full text-left text-xs">
          <thead className="border-b border-border bg-elevated uppercase text-muted">
            <tr>
              <th className="px-4 py-3">Timestamp</th>
              <th className="px-4 py-3">Actor</th>
              <th className="px-4 py-3">Action</th>
              <th className="px-4 py-3">Resource</th>
              <th className="px-4 py-3">Severity</th>
              <th className="px-4 py-3">IP</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {isLoading ? (
              <tr>
                <td colSpan={6} className="px-4 py-8 text-center text-muted">
                  Loading audit logs...
                </td>
              </tr>
            ) : (
              (data?.results ?? []).map((log) => (
                <tr key={log.id}>
                  <td className="px-4 py-2.5 text-muted">
                    {new Date(log.created_at).toLocaleString()}
                  </td>
                  <td className="px-4 py-2.5 text-ink">{log.actor_email || "system"}</td>
                  <td className="px-4 py-2.5 font-mono text-accent">{log.action}</td>
                  <td className="px-4 py-2.5 text-muted">
                    {log.resource_type} {log.resource_id ? `(${log.resource_id.slice(0, 8)})` : ""}
                  </td>
                  <td className="px-4 py-2.5">
                    <StatusBadge value={log.severity} />
                  </td>
                  <td className="px-4 py-2.5 text-muted">{log.ip_address || "-"}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};
