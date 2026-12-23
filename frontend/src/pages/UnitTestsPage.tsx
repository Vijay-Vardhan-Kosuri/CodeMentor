import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, Play, Sparkles } from "lucide-react";
import { api, extractErrorMessage } from "../services/api";
import { useAuthStore } from "../store/authStore";
import { useToastStore } from "../store/toastStore";
import { CodeEditor } from "../components/CodeEditor";
import { StatusBadge } from "../components/StatusBadge";

interface GeneratedSuite {
  id: string;
  language: string;
  framework: string;
  source_code: string;
  test_file_name: string;
  test_code: string;
  test_cases: Array<{ name: string; category: string; description: string }>;
}

interface ExecutionRun {
  id: string;
  framework: string;
  status: string;
  passed_count: number;
  failed_count: number;
  error_count: number;
  duration_ms: number;
  stdout: string;
  stderr: string;
}

export const UnitTestsPage: React.FC = () => {
  const qc = useQueryClient();
  const hasPermission = useAuthStore((s) => s.hasPermission);
  const addToast = useToastStore((s) => s.addToast);
  const [language, setLanguage] = useState("python");
  const [framework, setFramework] = useState("pytest");
  const [sourceCode, setSourceCode] = useState(
    `def add(a: int, b: int) -> int:\n    return a + b\n\ndef divide(a: float, b: float) -> float:\n    if b == 0:\n        raise ValueError("Cannot divide by zero")\n    return a / b\n`
  );
  const [testCode, setTestCode] = useState(
    `import pytest\nfrom test_submission import *\n\ndef test_addition():\n    assert 1 + 2 == 3\n`
  );
  const [activeSuite, setActiveSuite] = useState<GeneratedSuite | null>(null);
  const [lastRun, setLastRun] = useState<ExecutionRun | null>(null);

  const { data: suites } = useQuery({
    queryKey: ["generated-tests"],
    queryFn: async () =>
      (await api.get<{ results: GeneratedSuite[] }>("/test-generation/")).data.results,
  });

  const generateMut = useMutation({
    mutationFn: () =>
      api.post<GeneratedSuite>("/test-generation/generate/", {
        code: sourceCode,
        language,
        framework,
      }),
    onSuccess: (res) => {
      setActiveSuite(res.data);
      setTestCode(res.data.test_code);
      qc.invalidateQueries({ queryKey: ["generated-tests"] });
      addToast({ type: "success", title: "Unit tests generated" });
    },
    onError: (err) =>
      addToast({ type: "error", title: "Generation failed", description: extractErrorMessage(err) }),
  });

  const executeMut = useMutation({
    mutationFn: () =>
      api.post<ExecutionRun>("/test-execution/run/", {
        source_code: sourceCode,
        test_code: testCode,
        framework,
      }),
    onSuccess: (res) => {
      setLastRun(res.data);
      addToast({
        type: res.data.status === "passed" ? "success" : "warning",
        title: `Test run ${res.data.status}`,
        description: `${res.data.passed_count} passed, ${res.data.failed_count} failed`,
      });
    },
    onError: (err) =>
      addToast({ type: "error", title: "Execution failed", description: extractErrorMessage(err) }),
  });

  const handleDownload = () => {
    const blob = new Blob([testCode], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = activeSuite?.test_file_name || `test_suite.${language === "python" ? "py" : "txt"}`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-ink">AI Unit Test Generator & Sandbox</h1>
        <p className="text-sm text-muted">
          Generate positive, negative, and boundary unit tests and execute Python suites in an isolated sandbox.
        </p>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-border bg-surface p-4">
        <div className="flex flex-wrap gap-2">
          <select
            value={language}
            onChange={(e) => setLanguage(e.target.value)}
            className="rounded border border-border bg-elevated px-3 py-1.5 text-sm text-ink"
          >
            {["python", "typescript", "javascript", "java", "csharp", "go"].map((l) => (
              <option key={l} value={l}>
                {l}
              </option>
            ))}
          </select>
          <select
            value={framework}
            onChange={(e) => setFramework(e.target.value)}
            className="rounded border border-border bg-elevated px-3 py-1.5 text-sm text-ink"
          >
            <option value="pytest">Pytest</option>
            <option value="unittest">unittest</option>
            <option value="junit">JUnit</option>
            <option value="jest">Jest</option>
            <option value="vitest">Vitest</option>
            <option value="nunit">NUnit</option>
            <option value="go_test">Go testing</option>
          </select>
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => generateMut.mutate()}
            disabled={generateMut.isPending || !hasPermission("tests.generate")}
            title={!hasPermission("tests.generate") ? "Your role has read-only access" : undefined}
            className="inline-flex items-center gap-1.5 rounded-md bg-accent px-4 py-2 text-sm font-medium text-white hover:bg-accent-hover disabled:opacity-50"
          >
            <Sparkles className="h-4 w-4" />
            {generateMut.isPending ? "Generating..." : "Generate Tests"}
          </button>
          <button
            type="button"
            onClick={() => executeMut.mutate()}
            disabled={executeMut.isPending || !hasPermission("tests.execute")}
            title={!hasPermission("tests.execute") ? "Your role has read-only access" : undefined}
            className="inline-flex items-center gap-1.5 rounded-md border border-border bg-elevated px-4 py-2 text-sm font-medium text-ink hover:bg-border/40 disabled:opacity-50"
          >
            <Play className="h-4 w-4" />
            {executeMut.isPending ? "Running..." : "Run in Sandbox"}
          </button>
          <button
            type="button"
            onClick={handleDownload}
            className="inline-flex items-center gap-1.5 rounded-md border border-border bg-surface px-3 py-2 text-sm font-medium text-ink hover:bg-elevated"
          >
            <Download className="h-4 w-4" /> Download
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <div className="space-y-2">
          <div className="text-xs font-semibold uppercase text-muted">Source Code</div>
          <CodeEditor value={sourceCode} onChange={setSourceCode} language={language} height="300px" />
        </div>
        <div className="space-y-2">
          <div className="text-xs font-semibold uppercase text-muted">
            Generated / Editable Test Code
          </div>
          <CodeEditor value={testCode} onChange={setTestCode} language={language} height="300px" />
        </div>
      </div>

      {lastRun && (
        <div className="rounded-lg border border-border bg-surface p-5 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <h2 className="text-base font-bold text-ink">Sandbox Execution Result</h2>
              <StatusBadge value={lastRun.status} />
            </div>
            <div className="flex gap-4 text-xs">
              <span className="text-success font-semibold">Passed: {lastRun.passed_count}</span>
              <span className="text-danger font-semibold">Failed: {lastRun.failed_count}</span>
              <span className="text-amber font-semibold">Errors: {lastRun.error_count}</span>
              <span className="text-muted">{lastRun.duration_ms} ms</span>
            </div>
          </div>
          {lastRun.stdout && (
            <pre className="max-h-60 overflow-auto rounded bg-bg p-3 font-mono text-xs text-ink">
              {lastRun.stdout}
            </pre>
          )}
          {lastRun.stderr && (
            <pre className="max-h-40 overflow-auto rounded bg-danger/10 p-3 font-mono text-xs text-danger">
              {lastRun.stderr}
            </pre>
          )}
        </div>
      )}

      {suites && suites.length > 0 && (
        <div className="rounded-lg border border-border bg-surface p-4">
          <h3 className="mb-2 text-sm font-semibold text-ink">Recent Generated Suites</h3>
          <div className="flex flex-wrap gap-2">
            {suites.slice(0, 6).map((s) => (
              <button
                key={s.id}
                type="button"
                onClick={() => {
                  setActiveSuite(s);
                  setTestCode(s.test_code);
                  setSourceCode(s.source_code);
                }}
                className="rounded border border-border bg-elevated px-3 py-1.5 text-xs text-ink hover:border-accent"
              >
                {s.test_file_name} ({s.framework})
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
