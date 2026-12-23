import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { SecurityPage } from "../pages/SecurityPage";

vi.mock("@monaco-editor/react", () => ({
  default: ({ value }: { value: string }) => <textarea readOnly value={value} />,
}));

describe("SecurityPage", () => {
  it("renders Run Security Scan button", () => {
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <SecurityPage />
      </QueryClientProvider>
    );
    expect(screen.getByRole("button", { name: /run security scan/i })).toBeInTheDocument();
  });
});
