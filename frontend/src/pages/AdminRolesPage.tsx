import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Lock, Plus } from "lucide-react";
import { api, extractErrorMessage } from "../services/api";
import { useAuthStore } from "../store/authStore";
import { useToastStore } from "../store/toastStore";

interface RoleItem {
  id: string;
  name: string;
  slug: string;
  description: string;
  hierarchy_level: number;
  is_system_role: boolean;
  permissions: string[];
  user_count: number;
}

interface PermItem {
  id: string;
  code: string;
  name: string;
  module: string;
}

export const AdminRolesPage: React.FC = () => {
  const qc = useQueryClient();
  const hasPermission = useAuthStore((s) => s.hasPermission);
  const addToast = useToastStore((s) => s.addToast);

  const [selectedRole, setSelectedRole] = useState<RoleItem | null>(null);
  const [newName, setNewName] = useState("");
  const [newSlug, setNewSlug] = useState("");
  const [newLevel, setNewLevel] = useState(30);

  const { data: rolesData } = useQuery({
    queryKey: ["rbac-roles"],
    queryFn: async () => (await api.get<{ results: RoleItem[] }>("/roles/")).data,
  });

  const { data: perms } = useQuery({
    queryKey: ["rbac-permissions"],
    queryFn: async () => (await api.get<PermItem[]>("/permissions/catalog/")).data,
  });

  const createRoleMut = useMutation({
    mutationFn: () =>
      api.post("/roles/", {
        name: newName,
        slug: newSlug,
        hierarchy_level: newLevel,
        permission_codes: ["projects.view", "analysis.view"],
      }),
    onSuccess: () => {
      setNewName("");
      setNewSlug("");
      qc.invalidateQueries({ queryKey: ["rbac-roles"] });
      addToast({ type: "success", title: "Custom role created" });
    },
    onError: (err) =>
      addToast({ type: "error", title: "Error", description: extractErrorMessage(err) }),
  });

  const updatePermsMut = useMutation({
    mutationFn: ({ roleId, codes }: { roleId: string; codes: string[] }) =>
      api.post<RoleItem>(`/roles/${roleId}/assign-permissions/`, { permission_codes: codes }),
    onSuccess: (res) => {
      setSelectedRole(res.data);
      qc.invalidateQueries({ queryKey: ["rbac-roles"] });
      addToast({ type: "success", title: "Permissions updated" });
    },
    onError: (err) =>
      addToast({ type: "error", title: "Denied", description: extractErrorMessage(err) }),
  });

  const roles = rolesData?.results ?? [];
  const active = selectedRole || roles[0] || null;

  const togglePerm = (code: string) => {
    if (!active || !hasPermission("roles.manage")) return;
    const next = active.permissions.includes(code)
      ? active.permissions.filter((p) => p !== code)
      : [...active.permissions, code];
    updatePermsMut.mutate({ roleId: active.id, codes: next });
  };

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-ink">Roles & RBAC Permissions</h1>
        <p className="text-sm text-muted">
          Inspect system hierarchy roles, create custom roles, and manage granular permission mappings.
        </p>
      </div>

      {hasPermission("roles.manage") && (
        <div className="flex flex-wrap gap-2 rounded-lg border border-border bg-surface p-4">
          <input
            value={newName}
            onChange={(e) => setNewName(e.target.value)}
            placeholder="Custom Role Name"
            className="rounded border border-border bg-elevated px-3 py-2 text-sm text-ink"
          />
          <input
            value={newSlug}
            onChange={(e) => setNewSlug(e.target.value)}
            placeholder="slug (e.g. security_auditor)"
            className="rounded border border-border bg-elevated px-3 py-2 text-sm text-ink"
          />
          <input
            type="number"
            value={newLevel}
            onChange={(e) => setNewLevel(Number(e.target.value))}
            min={1}
            max={99}
            className="w-28 rounded border border-border bg-elevated px-3 py-2 text-sm text-ink"
          />
          <button
            type="button"
            onClick={() => createRoleMut.mutate()}
            disabled={!newName || !newSlug}
            className="inline-flex items-center gap-1 rounded bg-accent px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
          >
            <Plus className="h-4 w-4" /> Create Custom Role
          </button>
        </div>
      )}

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        <div className="space-y-2 rounded-lg border border-border bg-surface p-4 lg:col-span-4">
          {roles.map((r) => (
            <button
              key={r.id}
              type="button"
              onClick={() => setSelectedRole(r)}
              className={`w-full rounded border p-3 text-left ${
                active?.id === r.id ? "border-accent bg-accent/10" : "border-border bg-elevated/60"
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="font-semibold text-sm text-ink">{r.name}</span>
                <span className="text-xs text-muted">Level {r.hierarchy_level}</span>
              </div>
              <div className="mt-1 text-xs text-muted">
                {r.permissions.length} permissions · {r.user_count} users
              </div>
            </button>
          ))}
        </div>

        <div className="rounded-lg border border-border bg-surface p-5 lg:col-span-8">
          {active && (
            <div className="space-y-4">
              <div className="flex items-center gap-2 border-b border-border pb-3">
                <Lock className="h-4 w-4 text-accent" />
                <div>
                  <h2 className="text-base font-bold text-ink">{active.name}</h2>
                  <p className="text-xs text-muted">{active.description}</p>
                </div>
              </div>
              <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                {(perms ?? []).map((p) => {
                  const granted = active.permissions.includes(p.code);
                  return (
                    <label
                      key={p.id}
                      className={`flex cursor-pointer items-center justify-between rounded border px-3 py-2 text-xs ${
                        granted ? "border-accent/50 bg-accent/10" : "border-border bg-elevated"
                      }`}
                    >
                      <div>
                        <div className="font-medium text-ink">{p.name}</div>
                        <div className="font-mono text-[11px] text-muted">{p.code}</div>
                      </div>
                      <input
                        type="checkbox"
                        checked={granted}
                        disabled={!hasPermission("roles.manage")}
                        onChange={() => togglePerm(p.code)}
                        className="h-4 w-4 accent-accent"
                      />
                    </label>
                  );
                })}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
