import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { SupportPage } from "../pages/SupportPage";

describe("SupportPage", () => {
  it("renders Support Center ticket submission form", () => {
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <SupportPage />
      </QueryClientProvider>
    );
    expect(screen.getByText("Support Center")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /submit ticket/i })).toBeInTheDocument();
  });
});
