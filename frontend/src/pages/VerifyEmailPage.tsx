import React, { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { api, extractErrorMessage } from "../services/api";

export const VerifyEmailPage: React.FC = () => {
  const [params] = useSearchParams();
  const [status, setStatus] = useState<"verifying" | "success" | "error">("verifying");
  const [message, setMessage] = useState("Verifying your email address...");

  useEffect(() => {
    const token = params.get("token");
    if (!token) {
      setStatus("error");
      setMessage("Missing verification token.");
      return;
    }
    api
      .post<{ detail: string }>("/auth/verify-email/", { token })
      .then((res) => {
        setStatus("success");
        setMessage(res.data.detail);
      })
      .catch((err) => {
        setStatus("error");
        setMessage(extractErrorMessage(err, "Verification failed."));
      });
  }, [params]);

  return (
    <div className="flex min-h-screen items-center justify-center bg-bg px-4">
      <div className="w-full max-w-md rounded-xl border border-border bg-surface p-8 text-center">
        <h1 className="text-xl font-bold text-ink">Email Verification</h1>
        <p
          className={`mt-3 text-sm ${
            status === "success" ? "text-success" : status === "error" ? "text-danger" : "text-muted"
          }`}
        >
          {message}
        </p>
        <Link
          to="/dashboard"
          className="mt-6 inline-block rounded-md bg-accent px-4 py-2 text-sm font-medium text-white"
        >
          Go to Workspace
        </Link>
      </div>
    </div>
  );
};
