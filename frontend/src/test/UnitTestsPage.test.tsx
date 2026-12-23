import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { UnitTestsPage } from "../pages/UnitTestsPage";

vi.mock("@monaco-editor/react", () => ({
  default: ({ value }: { value: string }) => <textarea readOnly value={value} />,
}));

describe("UnitTestsPage", () => {
  it("renders Generate Tests, Run in Sandbox, and Download buttons", () => {
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <UnitTestsPage />
      </QueryClientProvider>
    );
    expect(screen.getByRole("button", { name: /generate tests/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /run in sandbox/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /download/i })).toBeInTheDocument();
  });
});
