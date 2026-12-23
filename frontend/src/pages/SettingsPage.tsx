import React, { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { KeyRound, ShieldCheck, UserCheck } from "lucide-react";
import { api, extractErrorMessage } from "../services/api";
import { useAuthStore } from "../store/authStore";
import { useToastStore } from "../store/toastStore";

export const SettingsPage: React.FC = () => {
  const { user, setUser } = useAuthStore();
  const addToast = useToastStore((s) => s.addToast);

  const [fullName, setFullName] = useState(user?.full_name || "");
  const [jobTitle, setJobTitle] = useState(user?.job_title || "");
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");

  const [mfaSecret, setMfaSecret] = useState("");
  const [mfaCode, setMfaCode] = useState("");

  const { data: loginHistory } = useQuery({
    queryKey: ["login-history"],
    queryFn: async () =>
      (
        await api.get<{
          results: Array<{
            id: string;
            ip_address: string;
            success: boolean;
            failure_reason: string;
            created_at: string;
          }>;
        }>("/accounts/login-history/")
      ).data.results,
  });

  const updateProfileMut = useMutation({
    mutationFn: () =>
      api.patch("/accounts/profile/", { full_name: fullName, job_title: jobTitle }),
    onSuccess: (res) => {
      setUser(res.data);
      addToast({ type: "success", title: "Profile updated" });
    },
    onError: (err) =>
      addToast({ type: "error", title: "Error", description: extractErrorMessage(err) }),
  });

  const changePasswordMut = useMutation({
    mutationFn: () =>
      api.post("/auth/change-password/", {
        current_password: currentPassword,
        new_password: newPassword,
        confirm_password: confirmPassword,
      }),
    onSuccess: () => {
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
      addToast({ type: "success", title: "Password changed" });
    },
    onError: (err) =>
      addToast({ type: "error", title: "Error", description: extractErrorMessage(err) }),
  });

  const setupMfaMut = useMutation({
    mutationFn: () => api.post<{ secret: string }>("/auth/mfa/setup/"),
    onSuccess: (res) => setMfaSecret(res.data.secret),
  });

  const enableMfaMut = useMutation({
    mutationFn: () => api.post("/auth/mfa/enable/", { code: mfaCode }),
    onSuccess: () => {
      if (user) setUser({ ...user, mfa_enabled: true });
      setMfaSecret("");
      setMfaCode("");
      addToast({ type: "success", title: "MFA enabled" });
    },
    onError: (err) =>
      addToast({ type: "error", title: "Invalid code", description: extractErrorMessage(err) }),
  });

  const disableMfaMut = useMutation({
    mutationFn: () => api.post("/auth/mfa/disable/"),
    onSuccess: () => {
      if (user) setUser({ ...user, mfa_enabled: false });
      addToast({ type: "info", title: "MFA disabled" });
    },
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-ink">Account & Security Settings</h1>
        <p className="text-sm text-muted">Manage your profile, password, MFA, and login history.</p>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-lg border border-border bg-surface p-5 space-y-3">
          <div className="flex items-center gap-2 text-sm font-semibold text-ink">
            <UserCheck className="h-4 w-4 text-accent" /> Profile Information
          </div>
          <input
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            placeholder="Full Name"
            className="w-full rounded border border-border bg-elevated px-3 py-2 text-sm text-ink"
          />
          <input
            value={jobTitle}
            onChange={(e) => setJobTitle(e.target.value)}
            placeholder="Job Title"
            className="w-full rounded border border-border bg-elevated px-3 py-2 text-sm text-ink"
          />
          <button
            type="button"
            onClick={() => updateProfileMut.mutate()}
            className="rounded bg-accent px-4 py-2 text-sm font-medium text-white"
          >
            Save Profile
          </button>
        </div>

        <div className="rounded-lg border border-border bg-surface p-5 space-y-3">
          <div className="flex items-center gap-2 text-sm font-semibold text-ink">
            <KeyRound className="h-4 w-4 text-accent" /> Change Password
          </div>
          <input
            type="password"
            value={currentPassword}
            onChange={(e) => setCurrentPassword(e.target.value)}
            placeholder="Current password"
            className="w-full rounded border border-border bg-elevated px-3 py-2 text-sm text-ink"
          />
          <input
            type="password"
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            placeholder="New password"
            className="w-full rounded border border-border bg-elevated px-3 py-2 text-sm text-ink"
          />
          <input
            type="password"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            placeholder="Confirm new password"
            className="w-full rounded border border-border bg-elevated px-3 py-2 text-sm text-ink"
          />
          <button
            type="button"
            onClick={() => changePasswordMut.mutate()}
            className="rounded bg-accent px-4 py-2 text-sm font-medium text-white"
          >
            Update Password
          </button>
        </div>
      </div>

      <div className="rounded-lg border border-border bg-surface p-5 space-y-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2 text-sm font-semibold text-ink">
            <ShieldCheck className="h-4 w-4 text-accent" /> Multi-Factor Authentication (TOTP)
          </div>
          {user?.mfa_enabled ? (
            <button
              type="button"
              onClick={() => disableMfaMut.mutate()}
              className="rounded border border-danger/40 bg-danger/10 px-3 py-1.5 text-xs font-medium text-danger"
            >
              Disable MFA
            </button>
          ) : (
            <button
              type="button"
              onClick={() => setupMfaMut.mutate()}
              className="rounded bg-accent px-3 py-1.5 text-xs font-medium text-white"
            >
              Setup MFA
            </button>
          )}
        </div>
        {mfaSecret && (
          <div className="space-y-2 rounded border border-border bg-elevated p-3 text-xs">
            <div>
              Authenticator Secret: <code className="font-mono text-accent">{mfaSecret}</code>
            </div>
            <div className="flex gap-2">
              <input
                value={mfaCode}
                onChange={(e) => setMfaCode(e.target.value)}
                placeholder="Enter 6-digit code"
                className="rounded border border-border bg-surface px-3 py-1.5 text-sm text-ink"
              />
              <button
                type="button"
                onClick={() => enableMfaMut.mutate()}
                className="rounded bg-success px-3 py-1.5 text-xs font-medium text-white"
              >
                Verify & Enable
              </button>
            </div>
          </div>
        )}
      </div>

      <div className="rounded-lg border border-border bg-surface p-5">
        <h2 className="mb-3 text-sm font-semibold text-ink">Recent Login History</h2>
        <div className="space-y-1.5 text-xs">
          {(loginHistory ?? []).slice(0, 10).map((item) => (
            <div
              key={item.id}
              className="flex items-center justify-between rounded bg-elevated px-3 py-2"
            >
              <span className="text-ink">
                {item.success ? "Successful sign-in" : `Failed: ${item.failure_reason}`} ·{" "}
                {item.ip_address || "local"}
              </span>
              <span className="text-muted">
                {new Date(item.created_at).toLocaleString()}
              </span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
