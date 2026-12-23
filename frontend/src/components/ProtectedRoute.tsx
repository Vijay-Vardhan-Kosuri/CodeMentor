import React from "react";
import { Navigate } from "react-router-dom";
import { useAuthStore } from "../store/authStore";

interface ProtectedRouteProps {
  children: React.ReactNode;
  permission?: string;
}

export const ProtectedRoute: React.FC<ProtectedRouteProps> = ({
  children,
  permission,
}) => {
  const { isAuthenticated, isLoading, hasPermission } = useAuthStore();

  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-bg text-muted">
        <div className="text-sm">Loading workspace...</div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  if (permission && !hasPermission(permission)) {
    return (
      <div className="flex flex-col items-center justify-center rounded-lg border border-border bg-surface p-10 text-center">
        <h2 className="text-lg font-semibold text-ink">Access Restricted</h2>
        <p className="mt-2 max-w-md text-sm text-muted">
          Your current role does not include the <code>{permission}</code> permission
          required to access this module.
        </p>
      </div>
    );
  }

  return <>{children}</>;
};
