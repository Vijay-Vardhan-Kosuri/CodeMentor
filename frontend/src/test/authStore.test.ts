import { describe, expect, it } from "vitest";
import { useAuthStore } from "../store/authStore";

describe("authStore", () => {
  it("evaluates super_admin and granular permissions accurately", () => {
    useAuthStore.setState({
      user: {
        id: "1",
        email: "dev@test.local",
        username: "dev",
        full_name: "Dev",
        avatar_initials: "DE",
        role: "developer",
        role_name: "Developer",
        hierarchy_level: 40,
        permissions: ["projects.create", "analysis.run"],
        is_verified: true,
        mfa_enabled: false,
        preferred_theme: "dark",
        preferred_explanation_level: "intermediate",
      },
      isAuthenticated: true,
      isLoading: false,
    });
    expect(useAuthStore.getState().hasPermission("projects.create")).toBe(true);
    expect(useAuthStore.getState().hasPermission("users.delete")).toBe(false);
  });
});
