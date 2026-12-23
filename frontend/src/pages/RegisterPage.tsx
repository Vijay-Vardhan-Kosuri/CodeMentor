import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Sparkles } from "lucide-react";
import { api, extractErrorMessage } from "../services/api";
import { useAuthStore } from "../store/authStore";
import { useToastStore } from "../store/toastStore";
import type { AuthUser } from "../types";

const registerSchema = z
  .object({
    full_name: z.string().min(2, "Full name is required"),
    username: z.string().min(3, "Username must be at least 3 characters"),
    email: z.string().email("Enter a valid email address"),
    password: z.string().min(8, "Password must be at least 8 characters"),
    confirm_password: z.string().min(8),
  })
  .refine((d) => d.password === d.confirm_password, {
    message: "Passwords do not match",
    path: ["confirm_password"],
  });

type RegisterForm = z.infer<typeof registerSchema>;

export const RegisterPage: React.FC = () => {
  const navigate = useNavigate();
  const setAuth = useAuthStore((s) => s.setAuth);
  const addToast = useToastStore((s) => s.addToast);
  const [errorMsg, setErrorMsg] = useState("");

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<RegisterForm>({ resolver: zodResolver(registerSchema) });

  const onSubmit = async (values: RegisterForm) => {
    setErrorMsg("");
    try {
      const res = await api.post<{
        user: AuthUser;
        access: string;
        refresh: string;
      }>("/auth/register/", values);
      setAuth(res.data.user, res.data.access, res.data.refresh);
      addToast({
        type: "success",
        title: "Account created",
        description: "Check your email/console for verification.",
      });
      navigate("/dashboard");
    } catch (err) {
      setErrorMsg(extractErrorMessage(err, "Registration failed."));
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-bg px-4 py-12">
      <div className="w-full max-w-md rounded-xl border border-border bg-surface p-8 shadow-lg">
        <div className="mb-6 flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-accent text-white">
            <Sparkles className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-ink">Create Account</h1>
            <p className="text-xs text-muted">Join CodeMentor AI as a Developer</p>
          </div>
        </div>

        {errorMsg && (
          <div className="mb-4 rounded-md border border-danger/40 bg-danger/10 px-3 py-2 text-xs text-danger">
            {errorMsg}
          </div>
        )}

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-3.5">
          <div>
            <label className="mb-1 block text-xs font-medium text-muted">Full Name</label>
            <input
              {...register("full_name")}
              className="w-full rounded-md border border-border bg-elevated px-3 py-2 text-sm text-ink focus:border-accent focus:outline-none"
            />
            {errors.full_name && <p className="mt-1 text-xs text-danger">{errors.full_name.message}</p>}
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-muted">Username</label>
            <input
              {...register("username")}
              className="w-full rounded-md border border-border bg-elevated px-3 py-2 text-sm text-ink focus:border-accent focus:outline-none"
            />
            {errors.username && <p className="mt-1 text-xs text-danger">{errors.username.message}</p>}
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-muted">Email</label>
            <input
              type="email"
              {...register("email")}
              className="w-full rounded-md border border-border bg-elevated px-3 py-2 text-sm text-ink focus:border-accent focus:outline-none"
            />
            {errors.email && <p className="mt-1 text-xs text-danger">{errors.email.message}</p>}
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-muted">Password</label>
            <input
              type="password"
              {...register("password")}
              className="w-full rounded-md border border-border bg-elevated px-3 py-2 text-sm text-ink focus:border-accent focus:outline-none"
            />
            {errors.password && <p className="mt-1 text-xs text-danger">{errors.password.message}</p>}
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-muted">Confirm Password</label>
            <input
              type="password"
              {...register("confirm_password")}
              className="w-full rounded-md border border-border bg-elevated px-3 py-2 text-sm text-ink focus:border-accent focus:outline-none"
            />
            {errors.confirm_password && (
              <p className="mt-1 text-xs text-danger">{errors.confirm_password.message}</p>
            )}
          </div>
          <button
            type="submit"
            disabled={isSubmitting}
            className="w-full rounded-md bg-accent px-4 py-2.5 text-sm font-semibold text-white hover:bg-accent-hover disabled:opacity-50"
          >
            {isSubmitting ? "Creating account..." : "Register"}
          </button>
        </form>

        <p className="mt-6 text-center text-xs text-muted">
          Already have an account?{" "}
          <Link to="/login" className="font-medium text-accent hover:underline">
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
};
