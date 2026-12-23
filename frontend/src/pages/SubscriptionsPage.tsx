import React from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, CreditCard } from "lucide-react";
import { api, extractErrorMessage } from "../services/api";
import { useToastStore } from "../store/toastStore";

interface Plan {
  id: string;
  name: string;
  slug: string;
  monthly_price_usd: string;
  monthly_ai_requests_limit: number;
  monthly_tokens_limit: number;
  max_file_size_mb: number;
  max_projects: number;
  max_github_repos: number;
  features: string[];
}

export const SubscriptionsPage: React.FC = () => {
  const qc = useQueryClient();
  const addToast = useToastStore((s) => s.addToast);

  const { data: plans } = useQuery({
    queryKey: ["subscription-plans"],
    queryFn: async () => (await api.get<Plan[]>("/subscriptions/plans/")).data,
  });

  const { data: mySub } = useQuery({
    queryKey: ["my-subscription"],
    queryFn: async () =>
      (await api.get<{ plan: Plan | null; status: string }>("/subscriptions/my-subscription/")).data,
  });

  const { data: myUsage } = useQuery({
    queryKey: ["my-usage"],
    queryFn: async () =>
      (
        await api.get<{
          year_month: string;
          ai_requests_count: number;
          tokens_used: number;
          files_uploaded_count: number;
          tests_executed_count: number;
          limits: { monthly_ai_requests_limit: number; monthly_tokens_limit: number };
        }>("/usage/me/")
      ).data,
  });

  const switchMut = useMutation({
    mutationFn: (plan_slug: string) =>
      api.post("/subscriptions/my-subscription/", { plan_slug }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["my-subscription"] });
      qc.invalidateQueries({ queryKey: ["my-usage"] });
      addToast({ type: "success", title: "Subscription plan updated" });
    },
    onError: (err) =>
      addToast({ type: "error", title: "Error", description: extractErrorMessage(err) }),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-ink">Subscription & Usage</h1>
        <p className="text-sm text-muted">Track monthly AI token consumption and manage your plan.</p>
      </div>

      {myUsage && (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-4">
          <div className="rounded-lg border border-border bg-surface p-4">
            <div className="text-xs text-muted">AI Requests ({myUsage.year_month})</div>
            <div className="mt-1 text-xl font-bold text-ink">
              {myUsage.ai_requests_count} / {myUsage.limits.monthly_ai_requests_limit}
            </div>
          </div>
          <div className="rounded-lg border border-border bg-surface p-4">
            <div className="text-xs text-muted">Tokens Used</div>
            <div className="mt-1 text-xl font-bold text-ink">
              {myUsage.tokens_used.toLocaleString()} /{" "}
              {myUsage.limits.monthly_tokens_limit.toLocaleString()}
            </div>
          </div>
          <div className="rounded-lg border border-border bg-surface p-4">
            <div className="text-xs text-muted">Files Uploaded</div>
            <div className="mt-1 text-xl font-bold text-ink">{myUsage.files_uploaded_count}</div>
          </div>
          <div className="rounded-lg border border-border bg-surface p-4">
            <div className="text-xs text-muted">Sandbox Test Runs</div>
            <div className="mt-1 text-xl font-bold text-ink">{myUsage.tests_executed_count}</div>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 gap-5 md:grid-cols-3">
        {(plans ?? []).map((plan) => {
          const isCurrent = mySub?.plan?.slug === plan.slug;
          return (
            <div
              key={plan.id}
              className={`flex flex-col justify-between rounded-lg border p-6 ${
                isCurrent ? "border-accent bg-accent/10" : "border-border bg-surface"
              }`}
            >
              <div>
                <div className="flex items-center justify-between">
                  <h2 className="text-lg font-bold text-ink">{plan.name}</h2>
                  <CreditCard className="h-5 w-5 text-accent" />
                </div>
                <div className="mt-2 text-3xl font-bold text-ink">
                  ${plan.monthly_price_usd}
                  <span className="text-xs font-normal text-muted">/mo</span>
                </div>
                <ul className="mt-4 space-y-2 text-xs text-ink">
                  <li className="flex items-center gap-2">
                    <Check className="h-3.5 w-3.5 text-accent" />
                    {plan.monthly_ai_requests_limit.toLocaleString()} AI requests/month
                  </li>
                  <li className="flex items-center gap-2">
                    <Check className="h-3.5 w-3.5 text-accent" />
                    {plan.max_projects} projects · {plan.max_file_size_mb} MB max file
                  </li>
                  {plan.features.map((f, i) => (
                    <li key={i} className="flex items-center gap-2">
                      <Check className="h-3.5 w-3.5 text-accent" />
                      {f}
                    </li>
                  ))}
                </ul>
              </div>
              <button
                type="button"
                disabled={isCurrent || switchMut.isPending}
                onClick={() => switchMut.mutate(plan.slug)}
                className={`mt-6 w-full rounded-md px-4 py-2 text-sm font-semibold ${
                  isCurrent
                    ? "bg-elevated text-muted cursor-default"
                    : "bg-accent text-white hover:bg-accent-hover"
                }`}
              >
                {isCurrent ? "Current Plan" : `Switch to ${plan.name}`}
              </button>
            </div>
          );
        })}
      </div>
    </div>
  );
};
