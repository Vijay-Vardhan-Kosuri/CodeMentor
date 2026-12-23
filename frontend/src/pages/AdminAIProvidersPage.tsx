import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Activity, Cpu, Plus } from "lucide-react";
import { api, extractErrorMessage } from "../services/api";
import { useAuthStore } from "../store/authStore";
import { useToastStore } from "../store/toastStore";
import { StatusBadge } from "../components/StatusBadge";

interface ProviderItem {
  id: string;
  name: string;
  provider_type: string;
  base_url: string;
  has_api_key: boolean;
  default_model: string;
  is_active: boolean;
  is_default: boolean;
}

interface AIRequestLogItem {
  id: string;
  user_email: string;
  provider_name: string;
  model_name: string;
  task_type: string;
  total_tokens: number;
  latency_ms: number;
  status: string;
  created_at: string;
}

export const AdminAIProvidersPage: React.FC = () => {
  const qc = useQueryClient();
  const hasPermission = useAuthStore((s) => s.hasPermission);
  const addToast = useToastStore((s) => s.addToast);

  const [name, setName] = useState("");
  const [providerType, setProviderType] = useState("openai");
  const [defaultModel, setDefaultModel] = useState("gpt-4o-mini");
  const [baseUrl, setBaseUrl] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [isDefault, setIsDefault] = useState(true);

  const { data: providers } = useQuery({
    queryKey: ["ai-providers"],
    queryFn: async () => (await api.get<ProviderItem[]>("/ai-providers/")).data,
  });

  const { data: logs } = useQuery({
    queryKey: ["ai-request-logs"],
    queryFn: async () =>
      (await api.get<{ results: AIRequestLogItem[] }>("/ai-engine/logs/")).data.results,
  });

  const createMut = useMutation({
    mutationFn: () =>
      api.post("/ai-providers/", {
        name,
        provider_type: providerType,
        default_model: defaultModel,
        base_url: baseUrl,
        api_key: apiKey,
        is_default: isDefault,
      }),
    onSuccess: () => {
      setName("");
      setApiKey("");
      qc.invalidateQueries({ queryKey: ["ai-providers"] });
      addToast({ type: "success", title: "AI Provider saved" });
    },
    onError: (err) =>
      addToast({ type: "error", title: "Error", description: extractErrorMessage(err) }),
  });

  const testMut = useMutation({
    mutationFn: (id: string) =>
      api.post<{ reachable: boolean; detail: string }>(`/ai-providers/${id}/test-connection/`),
    onSuccess: (res) => {
      addToast({
        type: res.data.reachable ? "success" : "warning",
        title: res.data.reachable ? "Provider reachable" : "Provider unreachable",
        description: res.data.detail,
      });
    },
    onError: (err) =>
      addToast({ type: "error", title: "Connection test failed", description: extractErrorMessage(err) }),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-ink">AI Providers & Request Telemetry</h1>
        <p className="text-sm text-muted">
          Configure LLM providers, encrypted API keys, default models, and monitor token usage.
        </p>
      </div>

      {hasPermission("ai_providers.configure") && (
        <div className="rounded-lg border border-border bg-surface p-5 space-y-3">
          <h2 className="text-sm font-semibold text-ink">Add AI Provider</h2>
          <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
            <input
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Provider Name (e.g. Production OpenAI)"
              className="rounded border border-border bg-elevated px-3 py-2 text-sm text-ink"
            />
            <select
              value={providerType}
              onChange={(e) => setProviderType(e.target.value)}
              className="rounded border border-border bg-elevated px-3 py-2 text-sm text-ink"
            >
              <option value="openai">OpenAI</option>
              <option value="anthropic">Anthropic</option>
              <option value="gemini">Google Gemini</option>
              <option value="ollama">Ollama (Local)</option>
              <option value="openai_compatible">OpenAI-Compatible</option>
            </select>
            <input
              value={defaultModel}
              onChange={(e) => setDefaultModel(e.target.value)}
              placeholder="Default model (e.g. gpt-4o-mini)"
              className="rounded border border-border bg-elevated px-3 py-2 text-sm text-ink"
            />
            <input
              value={baseUrl}
              onChange={(e) => setBaseUrl(e.target.value)}
              placeholder="Base URL (optional)"
              className="rounded border border-border bg-elevated px-3 py-2 text-sm text-ink"
            />
            <input
              type="password"
              value={apiKey}
              onChange={(e) => setApiKey(e.target.value)}
              placeholder="API Key (encrypted at rest)"
              className="rounded border border-border bg-elevated px-3 py-2 text-sm text-ink"
            />
            <div className="flex items-center justify-between gap-2">
              <label className="flex items-center gap-2 text-xs text-ink">
                <input
                  type="checkbox"
                  checked={isDefault}
                  onChange={(e) => setIsDefault(e.target.checked)}
                  className="accent-accent"
                />
                Default
              </label>
              <button
                type="button"
                onClick={() => createMut.mutate()}
                disabled={!name || !defaultModel}
                className="inline-flex items-center gap-1 rounded bg-accent px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
              >
                <Plus className="h-4 w-4" /> Save Provider
              </button>
            </div>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {(providers ?? []).map((p) => (
          <div key={p.id} className="rounded-lg border border-border bg-surface p-4 space-y-2">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Cpu className="h-4 w-4 text-accent" />
                <span className="font-semibold text-ink">{p.name}</span>
                {p.is_default && <StatusBadge value="active" />}
              </div>
              <button
                type="button"
                onClick={() => testMut.mutate(p.id)}
                className="inline-flex items-center gap-1 rounded border border-border bg-elevated px-2.5 py-1 text-xs text-ink"
              >
                <Activity className="h-3 w-3" /> Test Connection
              </button>
            </div>
            <div className="text-xs text-muted">
              Type: {p.provider_type} · Model: <span className="font-mono text-ink">{p.default_model}</span> · Key:{" "}
              {p.has_api_key ? "Configured (Encrypted)" : "Not set"}
            </div>
          </div>
        ))}
      </div>

      <div className="rounded-lg border border-border bg-surface p-5">
        <h2 className="mb-3 text-sm font-semibold text-ink">Recent AI Request Logs</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-border text-muted">
              <tr>
                <th className="py-2">Task</th>
                <th className="py-2">Provider / Model</th>
                <th className="py-2">Tokens</th>
                <th className="py-2">Latency</th>
                <th className="py-2">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {(logs ?? []).slice(0, 15).map((l) => (
                <tr key={l.id}>
                  <td className="py-2 font-medium text-ink">{l.task_type}</td>
                  <td className="py-2 text-muted">
                    {l.provider_name} ({l.model_name})
                  </td>
                  <td className="py-2 text-ink">{l.total_tokens}</td>
                  <td className="py-2 text-muted">{l.latency_ms} ms</td>
                  <td className="py-2">
                    <StatusBadge value={l.status} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
