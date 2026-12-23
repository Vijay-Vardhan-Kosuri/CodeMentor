import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Ban, CheckCircle, Trash2, UserPlus } from "lucide-react";
import { api, extractErrorMessage } from "../services/api";
import { useAuthStore } from "../store/authStore";
import { useToastStore } from "../store/toastStore";
import { ConfirmDialog } from "../components/ConfirmDialog";
import { StatusBadge } from "../components/StatusBadge";

interface UserRecord {
  id: string;
  email: string;
  username: string;
  full_name: string;
  role_slug: string;
  role_name: string;
  is_suspended: boolean;
  is_verified: boolean;
}

export const AdminUsersPage: React.FC = () => {
  const qc = useQueryClient();
  const hasPermission = useAuthStore((s) => s.hasPermission);
  const addToast = useToastStore((s) => s.addToast);

  const [email, setEmail] = useState("");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [roleSlug, setRoleSlug] = useState("developer");
  const [deleteTarget, setDeleteTarget] = useState<UserRecord | null>(null);

  const { data: usersData } = useQuery({
    queryKey: ["admin-users"],
    queryFn: async () => (await api.get<{ results: UserRecord[] }>("/users/")).data,
  });

  const { data: rolesData } = useQuery({
    queryKey: ["roles-list"],
    queryFn: async () =>
      (await api.get<{ results: Array<{ slug: string; name: string }> }>("/roles/")).data,
  });

  const createMut = useMutation({
    mutationFn: () =>
      api.post("/users/", { email, username, password, role_slug: roleSlug }),
    onSuccess: () => {
      setEmail("");
      setUsername("");
      setPassword("");
      qc.invalidateQueries({ queryKey: ["admin-users"] });
      addToast({ type: "success", title: "User created" });
    },
    onError: (err) =>
      addToast({ type: "error", title: "Create failed", description: extractErrorMessage(err) }),
  });

  const assignRoleMut = useMutation({
    mutationFn: ({ id, slug }: { id: string; slug: string }) =>
      api.post(`/users/${id}/assign-role/`, { role_slug: slug }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["admin-users"] });
      addToast({ type: "success", title: "Role updated" });
    },
    onError: (err) =>
      addToast({ type: "error", title: "Role update denied", description: extractErrorMessage(err) }),
  });

  const toggleSuspendMut = useMutation({
    mutationFn: ({ id, suspend }: { id: string; suspend: boolean }) =>
      api.post(`/users/${id}/${suspend ? "suspend" : "activate"}/`),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["admin-users"] });
      addToast({ type: "info", title: "User status updated" });
    },
    onError: (err) =>
      addToast({ type: "error", title: "Error", description: extractErrorMessage(err) }),
  });

  const deleteMut = useMutation({
    mutationFn: (id: string) => api.delete(`/users/${id}/`),
    onSuccess: () => {
      setDeleteTarget(null);
      qc.invalidateQueries({ queryKey: ["admin-users"] });
      addToast({ type: "success", title: "User deleted" });
    },
    onError: (err) =>
      addToast({ type: "error", title: "Delete failed", description: extractErrorMessage(err) }),
  });

  const roles = rolesData?.results ?? [];

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-ink">User Management</h1>
        <p className="text-sm text-muted">
          Manage user accounts, assign RBAC roles, and suspend or activate accounts.
        </p>
      </div>

      {hasPermission("users.manage") && (
        <div className="grid grid-cols-1 gap-2 rounded-lg border border-border bg-surface p-4 md:grid-cols-5">
          <input
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="Email"
            className="rounded border border-border bg-elevated px-3 py-2 text-sm text-ink"
          />
          <input
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            placeholder="Username"
            className="rounded border border-border bg-elevated px-3 py-2 text-sm text-ink"
          />
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Password (min 8)"
            className="rounded border border-border bg-elevated px-3 py-2 text-sm text-ink"
          />
          <select
            value={roleSlug}
            onChange={(e) => setRoleSlug(e.target.value)}
            className="rounded border border-border bg-elevated px-3 py-2 text-sm text-ink"
          >
            {roles.map((r) => (
              <option key={r.slug} value={r.slug}>
                {r.name}
              </option>
            ))}
          </select>
          <button
            type="button"
            onClick={() => createMut.mutate()}
            disabled={!email || !username || password.length < 8}
            className="inline-flex items-center justify-center gap-1.5 rounded bg-accent px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
          >
            <UserPlus className="h-4 w-4" /> Add User
          </button>
        </div>
      )}

      <div className="overflow-x-auto rounded-lg border border-border bg-surface">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-border bg-elevated text-xs uppercase text-muted">
            <tr>
              <th className="px-4 py-3">User</th>
              <th className="px-4 py-3">Role</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {(usersData?.results ?? []).map((u) => (
              <tr key={u.id}>
                <td className="px-4 py-3">
                  <div className="font-medium text-ink">{u.username}</div>
                  <div className="text-xs text-muted">{u.email}</div>
                </td>
                <td className="px-4 py-3">
                  {hasPermission("users.manage") ? (
                    <select
                      value={u.role_slug}
                      onChange={(e) => assignRoleMut.mutate({ id: u.id, slug: e.target.value })}
                      className="rounded border border-border bg-elevated px-2 py-1 text-xs text-ink"
                    >
                      {roles.map((r) => (
                        <option key={r.slug} value={r.slug}>
                          {r.name}
                        </option>
                      ))}
                    </select>
                  ) : (
                    <span className="text-xs text-ink">{u.role_name}</span>
                  )}
                </td>
                <td className="px-4 py-3">
                  <StatusBadge value={u.is_suspended ? "failed" : "active"} />
                </td>
                <td className="px-4 py-3 text-right">
                  <div className="inline-flex gap-2">
                    {hasPermission("users.manage") && (
                      <button
                        type="button"
                        onClick={() =>
                          toggleSuspendMut.mutate({ id: u.id, suspend: !u.is_suspended })
                        }
                        className="rounded border border-border bg-elevated p-1.5 text-muted hover:text-ink"
                        title={u.is_suspended ? "Activate" : "Suspend"}
                      >
                        {u.is_suspended ? (
                          <CheckCircle className="h-4 w-4 text-success" />
                        ) : (
                          <Ban className="h-4 w-4 text-amber" />
                        )}
                      </button>
                    )}
                    {hasPermission("users.delete") && (
                      <button
                        type="button"
                        onClick={() => setDeleteTarget(u)}
                        className="rounded border border-danger/30 bg-danger/10 p-1.5 text-danger"
                        title="Delete user"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    )}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title="Delete User Account"
        description={`Permanently delete ${deleteTarget?.email}? This action cannot be undone.`}
        confirmLabel="Delete User"
        destructive
        onConfirm={() => deleteTarget && deleteMut.mutate(deleteTarget.id)}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  );
};
