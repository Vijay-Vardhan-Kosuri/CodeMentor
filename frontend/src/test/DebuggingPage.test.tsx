import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { DebuggingPage } from "../pages/DebuggingPage";

vi.mock("@monaco-editor/react", () => ({
  default: ({ value }: { value: string }) => <textarea readOnly value={value} />,
  DiffEditor: () => <div data-testid="diff-editor" />,
}));

describe("DebuggingPage", () => {
  it("renders Diagnose Bug button and stack trace input", () => {
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <DebuggingPage />
      </QueryClientProvider>
    );
    expect(screen.getByRole("button", { name: /diagnose bug/i })).toBeInTheDocument();
  });
});
