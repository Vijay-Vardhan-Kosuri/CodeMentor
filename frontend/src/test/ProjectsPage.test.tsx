import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { ProjectsPage } from "../pages/ProjectsPage";
import { useAuthStore } from "../store/authStore";

vi.mock("@monaco-editor/react", () => ({
  default: ({ value }: { value: string }) => <textarea readOnly value={value} />,
}));

describe("ProjectsPage", () => {
  it("renders project workspace header and upload buttons for developer", () => {
    useAuthStore.setState({
      isAuthenticated: true,
      isLoading: false,
      user: {
        id: "1",
        email: "dev@test.local",
        username: "dev",
        full_name: "Dev",
        avatar_initials: "DE",
        role: "developer",
        role_name: "Developer",
        hierarchy_level: 40,
        permissions: ["projects.view", "projects.create"],
        is_verified: true,
        mfa_enabled: false,
        preferred_theme: "dark",
        preferred_explanation_level: "intermediate",
      },
    });
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <ProjectsPage />
        </MemoryRouter>
      </QueryClientProvider>
    );
    expect(screen.getByText("Projects & Codebase")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /new project/i })).toBeInTheDocument();
  });
});
