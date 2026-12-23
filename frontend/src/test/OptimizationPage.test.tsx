import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { OptimizationPage } from "../pages/OptimizationPage";

vi.mock("@monaco-editor/react", () => ({
  default: ({ value }: { value: string }) => <textarea readOnly value={value} />,
  DiffEditor: () => <div data-testid="diff-editor" />,
}));

describe("OptimizationPage", () => {
  it("renders Optimize Code button", () => {
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <OptimizationPage />
      </QueryClientProvider>
    );
    expect(screen.getByRole("button", { name: /optimize code/i })).toBeInTheDocument();
  });
});
