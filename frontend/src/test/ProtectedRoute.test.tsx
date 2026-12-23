import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { ProtectedRoute } from "../components/ProtectedRoute";
import { useAuthStore } from "../store/authStore";

describe("ProtectedRoute", () => {
  it("denies access when user lacks required permission", () => {
    useAuthStore.setState({
      isAuthenticated: true,
      isLoading: false,
      user: {
        id: "1",
        email: "v@test.local",
        username: "viewer",
        full_name: "Viewer",
        avatar_initials: "VI",
        role: "viewer",
        role_name: "Viewer",
        hierarchy_level: 10,
        permissions: ["projects.view"],
        is_verified: true,
        mfa_enabled: false,
        preferred_theme: "dark",
        preferred_explanation_level: "beginner",
      },
    });
    render(
      <MemoryRouter>
        <ProtectedRoute permission="roles.manage">
          <div>Secret Admin Panel</div>
        </ProtectedRoute>
      </MemoryRouter>
    );
    expect(screen.getByText("Access Restricted")).toBeInTheDocument();
  });
});
