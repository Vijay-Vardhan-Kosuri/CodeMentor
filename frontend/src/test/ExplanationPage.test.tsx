import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { ExplanationPage } from "../pages/ExplanationPage";

vi.mock("@monaco-editor/react", () => ({
  default: ({ value }: { value: string }) => <textarea readOnly value={value} />,
}));

describe("ExplanationPage", () => {
  it("renders beginner, intermediate, and advanced level toggles", () => {
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <ExplanationPage />
      </QueryClientProvider>
    );
    expect(screen.getByRole("button", { name: "beginner" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "intermediate" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "advanced" })).toBeInTheDocument();
  });
});
