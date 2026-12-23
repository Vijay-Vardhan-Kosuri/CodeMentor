import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FolderGit2, GitCommit, GitPullRequest, Import, Link2, Unlink } from "lucide-react";
import { api, extractErrorMessage } from "../services/api";
import { useToastStore } from "../store/toastStore";

interface GitHubStatus {
  connected: boolean;
  github_username: string | null;
  oauth_configured: boolean;
  oauth_authorize_url: string;
}

interface RepoItem {
  id: number;
  full_name: string;
  name: string;
  private: boolean;
  default_branch: string;
  language: string;
  description: string;
}

export const GitHubPage: React.FC = () => {
  const qc = useQueryClient();
  const addToast = useToastStore((s) => s.addToast);
  const [patToken, setPatToken] = useState("");
  const [selectedRepo, setSelectedRepo] = useState<RepoItem | null>(null);
  const [selectedPaths, setSelectedPaths] = useState<string[]>([]);
  const [prReviewResult, setPrReviewResult] = useState<Record<string, unknown> | null>(null);

  const { data: ghStatus } = useQuery({
    queryKey: ["github-status"],
    queryFn: async () => (await api.get<GitHubStatus>("/github/status/")).data,
  });

  const { data: reposData, isLoading: loadingRepos } = useQuery({
    queryKey: ["github-repos"],
    queryFn: async () => (await api.get<{ results: RepoItem[] }>("/github/repos/")).data,
    enabled: Boolean(ghStatus?.connected),
  });

  const ownerRepo = selectedRepo?.full_name.split("/") || [];
  const { data: repoFiles } = useQuery({
    queryKey: ["github-repo-files", selectedRepo?.full_name],
    queryFn: async () =>
      (
        await api.get<{ files: Array<{ path: string; size: number }> }>(
          `/github/repos/${ownerRepo[0]}/${ownerRepo[1]}/files/`,
          { params: { branch: selectedRepo?.default_branch || "main" } }
        )
      ).data,
    enabled: Boolean(selectedRepo),
  });

  const { data: repoActivity } = useQuery({
    queryKey: ["github-repo-activity", selectedRepo?.full_name],
    queryFn: async () =>
      (
        await api.get<{
          commits: Array<{ sha: string; full_sha: string; message: string; author: string; date: string }>;
          pull_requests: Array<{ number: number; title: string; author: string }>;
        }>(`/github/repos/${ownerRepo[0]}/${ownerRepo[1]}/activity/`)
      ).data,
    enabled: Boolean(selectedRepo),
  });

  const connectMut = useMutation({
    mutationFn: () => api.post("/github/connect/", { access_token: patToken }),
    onSuccess: () => {
      setPatToken("");
      qc.invalidateQueries({ queryKey: ["github-status"] });
      qc.invalidateQueries({ queryKey: ["github-repos"] });
      addToast({ type: "success", title: "GitHub connected" });
    },
    onError: (err) =>
      addToast({ type: "error", title: "Connection failed", description: extractErrorMessage(err) }),
  });

  const disconnectMut = useMutation({
    mutationFn: () => api.delete("/github/connect/"),
    onSuccess: () => {
      setSelectedRepo(null);
      qc.invalidateQueries({ queryKey: ["github-status"] });
      addToast({ type: "info", title: "GitHub disconnected" });
    },
  });

  const importMut = useMutation({
    mutationFn: () =>
      api.post(`/github/repos/${ownerRepo[0]}/${ownerRepo[1]}/import/`, {
        branch: selectedRepo?.default_branch || "main",
        paths: selectedPaths,
      }),
    onSuccess: (res) => {
      setSelectedPaths([]);
      addToast({
        type: "success",
        title: "Repository imported",
        description: `${res.data.imported_count} file(s) added as a CodeMentor project.`,
      });
    },
    onError: (err) =>
      addToast({ type: "error", title: "Import failed", description: extractErrorMessage(err) }),
  });

  const reviewPrMut = useMutation({
    mutationFn: (prNumber: number) =>
      api.post(`/github/repos/${ownerRepo[0]}/${ownerRepo[1]}/pulls/${prNumber}/review/`),
    onSuccess: (res) => {
      setPrReviewResult(res.data.review);
      addToast({ type: "success", title: "PR review generated" });
    },
    onError: (err) =>
      addToast({ type: "error", title: "PR review failed", description: extractErrorMessage(err) }),
  });

  const togglePath = (path: string) => {
    setSelectedPaths((prev) =>
      prev.includes(path) ? prev.filter((p) => p !== path) : [...prev, path]
    );
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-ink">GitHub Repository Integration</h1>
          <p className="text-sm text-muted">
            Connect your GitHub account, import repository files for analysis, and review pull requests.
          </p>
        </div>
        {ghStatus?.connected && (
          <div className="flex items-center gap-3">
            <span className="text-sm font-medium text-accent">
              Connected as @{ghStatus.github_username}
            </span>
            <button
              type="button"
              onClick={() => disconnectMut.mutate()}
              className="inline-flex items-center gap-1 rounded border border-danger/40 bg-danger/10 px-3 py-1.5 text-xs font-medium text-danger"
            >
              <Unlink className="h-3.5 w-3.5" /> Disconnect
            </button>
          </div>
        )}
      </div>

      {!ghStatus?.connected ? (
        <div className="max-w-xl rounded-lg border border-border bg-surface p-6 space-y-4">
          <h2 className="text-base font-semibold text-ink">Connect GitHub Account</h2>
          {ghStatus?.oauth_configured && (
            <a
              href={ghStatus.oauth_authorize_url}
              className="inline-flex items-center gap-2 rounded-md bg-accent px-4 py-2 text-sm font-semibold text-white"
            >
              <Link2 className="h-4 w-4" /> Authorize with GitHub OAuth
            </a>
          )}
          <div className="space-y-2">
            <label className="block text-xs font-medium text-muted">
              Or connect with a GitHub Personal Access Token (encrypted at rest)
            </label>
            <div className="flex gap-2">
              <input
                type="password"
                value={patToken}
                onChange={(e) => setPatToken(e.target.value)}
                placeholder="ghp_..."
                className="flex-1 rounded border border-border bg-elevated px-3 py-2 text-sm text-ink"
              />
              <button
                type="button"
                onClick={() => connectMut.mutate()}
                disabled={!patToken.trim() || connectMut.isPending}
                className="rounded bg-accent px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
              >
                Connect
              </button>
            </div>
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
          <div className="rounded-lg border border-border bg-surface p-4 lg:col-span-4">
            <h2 className="mb-3 text-sm font-semibold text-ink">Accessible Repositories</h2>
            {loadingRepos ? (
              <div className="text-xs text-muted">Loading repositories...</div>
            ) : (
              <div className="max-h-[520px] space-y-2 overflow-y-auto">
                {(reposData?.results ?? []).map((repo) => (
                  <button
                    key={repo.id}
                    type="button"
                    onClick={() => {
                      setSelectedRepo(repo);
                      setSelectedPaths([]);
                      setPrReviewResult(null);
                    }}
                    className={`w-full rounded border p-3 text-left ${
                      selectedRepo?.id === repo.id
                        ? "border-accent bg-accent/10"
                        : "border-border bg-elevated/60 hover:bg-elevated"
                    }`}
                  >
                    <div className="flex items-center gap-2 font-medium text-sm text-ink">
                      <FolderGit2 className="h-4 w-4 text-accent" />
                      <span className="truncate">{repo.full_name}</span>
                    </div>
                    <div className="mt-1 text-xs text-muted">
                      {repo.language || "Multi"} · {repo.default_branch}
                    </div>
                  </button>
                ))}
              </div>
            )}
          </div>

          <div className="rounded-lg border border-border bg-surface p-5 lg:col-span-8">
            {!selectedRepo ? (
              <div className="py-12 text-center text-sm text-muted">
                Select a repository to browse files, commits, and pull requests.
              </div>
            ) : (
              <div className="space-y-5">
                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border pb-3">
                  <div>
                    <h2 className="text-lg font-bold text-ink">{selectedRepo.full_name}</h2>
                    <p className="text-xs text-muted">{selectedRepo.description}</p>
                  </div>
                  <button
                    type="button"
                    onClick={() => importMut.mutate()}
                    disabled={selectedPaths.length === 0 || importMut.isPending}
                    className="inline-flex items-center gap-1.5 rounded bg-accent px-3.5 py-2 text-xs font-semibold text-white disabled:opacity-50"
                  >
                    <Import className="h-3.5 w-3.5" />
                    Import Selected ({selectedPaths.length})
                  </button>
                </div>

                <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                  <div>
                    <h3 className="mb-2 text-xs font-semibold uppercase text-muted">Repository Files</h3>
                    <div className="max-h-64 space-y-1 overflow-y-auto rounded border border-border bg-elevated p-2">
                      {(repoFiles?.files ?? []).map((f) => (
                        <label
                          key={f.path}
                          className="flex cursor-pointer items-center gap-2 rounded px-2 py-1 text-xs text-ink hover:bg-surface"
                        >
                          <input
                            type="checkbox"
                            checked={selectedPaths.includes(f.path)}
                            onChange={() => togglePath(f.path)}
                            className="accent-accent"
                          />
                          <span className="truncate font-mono">{f.path}</span>
                        </label>
                      ))}
                    </div>
                  </div>

                  <div className="space-y-4">
                    <div>
                      <h3 className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase text-muted">
                        <GitPullRequest className="h-3.5 w-3.5" /> Open Pull Requests
                      </h3>
                      <div className="space-y-2">
                        {(repoActivity?.pull_requests ?? []).length === 0 ? (
                          <div className="text-xs text-muted">No open pull requests.</div>
                        ) : (
                          (repoActivity?.pull_requests ?? []).map((pr) => (
                            <div
                              key={pr.number}
                              className="flex items-center justify-between rounded border border-border bg-elevated p-2 text-xs"
                            >
                              <span className="truncate text-ink">
                                #{pr.number} {pr.title}
                              </span>
                              <button
                                type="button"
                                onClick={() => reviewPrMut.mutate(pr.number)}
                                className="rounded bg-accent px-2 py-1 text-[11px] font-medium text-white"
                              >
                                AI Review
                              </button>
                            </div>
                          ))
                        )}
                      </div>
                    </div>

                    <div>
                      <h3 className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase text-muted">
                        <GitCommit className="h-3.5 w-3.5" /> Recent Commits
                      </h3>
                      <div className="max-h-36 space-y-1.5 overflow-y-auto">
                        {(repoActivity?.commits ?? []).slice(0, 6).map((c) => (
                          <div key={c.full_sha} className="rounded border border-border bg-elevated p-2 text-xs">
                            <span className="font-mono text-accent">{c.sha}</span>{" "}
                            <span className="text-ink">{c.message.split("\n")[0]}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>

                {prReviewResult && (
                  <div className="rounded border border-border bg-elevated p-4 text-xs">
                    <h3 className="font-semibold text-ink">AI Pull Request Review</h3>
                    <pre className="mt-2 whitespace-pre-wrap text-ink">
                      {JSON.stringify(prReviewResult, null, 2)}
                    </pre>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
