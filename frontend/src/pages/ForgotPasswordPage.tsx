import React, { useState } from "react";
import { Link } from "react-router-dom";
import { api, extractErrorMessage } from "../services/api";

export const ForgotPasswordPage: React.FC = () => {
  const [email, setEmail] = useState("");
  const [token, setToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [step, setStep] = useState<"request" | "confirm" | "done">("request");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleRequest = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const res = await api.post<{ detail: string; reset_token_preview?: string }>(
        "/auth/password-reset/",
        { email }
      );
      setMessage(res.data.detail);
      if (res.data.reset_token_preview) {
        setToken(res.data.reset_token_preview);
      }
      setStep("confirm");
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  const handleConfirm = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const res = await api.post<{ detail: string }>("/auth/password-reset/confirm/", {
        token,
        new_password: newPassword,
        confirm_password: confirmPassword,
      });
      setMessage(res.data.detail);
      setStep("done");
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-bg px-4">
      <div className="w-full max-w-md rounded-xl border border-border bg-surface p-8 shadow-lg">
        <h1 className="text-xl font-bold text-ink">Password Reset</h1>
        {message && <p className="mt-2 text-xs text-accent">{message}</p>}
        {error && <p className="mt-2 text-xs text-danger">{error}</p>}

        {step === "request" && (
          <form onSubmit={handleRequest} className="mt-4 space-y-4">
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="Enter your account email"
              className="w-full rounded-md border border-border bg-elevated px-3 py-2 text-sm text-ink"
            />
            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-md bg-accent px-4 py-2 text-sm font-semibold text-white hover:bg-accent-hover"
            >
              {loading ? "Sending..." : "Send Reset Link"}
            </button>
          </form>
        )}

        {step === "confirm" && (
          <form onSubmit={handleConfirm} className="mt-4 space-y-3">
            <input
              type="text"
              required
              value={token}
              onChange={(e) => setToken(e.target.value)}
              placeholder="Reset token"
              className="w-full rounded-md border border-border bg-elevated px-3 py-2 text-sm text-ink"
            />
            <input
              type="password"
              required
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              placeholder="New password"
              className="w-full rounded-md border border-border bg-elevated px-3 py-2 text-sm text-ink"
            />
            <input
              type="password"
              required
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              placeholder="Confirm new password"
              className="w-full rounded-md border border-border bg-elevated px-3 py-2 text-sm text-ink"
            />
            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-md bg-accent px-4 py-2 text-sm font-semibold text-white hover:bg-accent-hover"
            >
              {loading ? "Updating..." : "Reset Password"}
            </button>
          </form>
        )}

        {step === "done" && (
          <div className="mt-4">
            <Link
              to="/login"
              className="block w-full rounded-md bg-accent px-4 py-2 text-center text-sm font-semibold text-white"
            >
              Return to Sign In
            </Link>
          </div>
        )}
      </div>
    </div>
  );
};
