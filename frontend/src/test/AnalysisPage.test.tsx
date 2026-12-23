import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AnalysisPage } from "../pages/AnalysisPage";
import { useAuthStore } from "../store/authStore";

vi.mock("@monaco-editor/react", () => ({
  default: ({ value }: { value: string }) => <textarea readOnly value={value} />,
}));

describe("AnalysisPage", () => {
  it("renders Run Analysis button when user has analysis.run permission", () => {
    useAuthStore.setState({
      isAuthenticated: true,
      isLoading: false,
      user: {
        id: "1", email: "d@t.co", username: "d", full_name: "D", avatar_initials: "DD",
        role: "developer", role_name: "Developer", hierarchy_level: 40,
        permissions: ["analysis.view", "analysis.run"],
        is_verified: true, mfa_enabled: false, preferred_theme: "dark", preferred_explanation_level: "intermediate",
      },
    });
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <AnalysisPage />
      </QueryClientProvider>
    );
    expect(screen.getByRole("button", { name: /run analysis/i })).toBeInTheDocument();
  });
});
