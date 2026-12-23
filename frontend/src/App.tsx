import React, { useEffect } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useAuthStore } from "./store/authStore";
import { Layout } from "./components/Layout";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { LoginPage } from "./pages/LoginPage";
import { RegisterPage } from "./pages/RegisterPage";
import { ForgotPasswordPage } from "./pages/ForgotPasswordPage";
import { VerifyEmailPage } from "./pages/VerifyEmailPage";
import { DashboardPage } from "./pages/DashboardPage";
import { ProjectsPage } from "./pages/ProjectsPage";
import { AnalysisPage } from "./pages/AnalysisPage";
import { ExplanationPage } from "./pages/ExplanationPage";
import { DebuggingPage } from "./pages/DebuggingPage";
import { OptimizationPage } from "./pages/OptimizationPage";
import { UnitTestsPage } from "./pages/UnitTestsPage";
import { GitHubPage } from "./pages/GitHubPage";
import { CodeReviewPage } from "./pages/CodeReviewPage";
import { SecurityPage } from "./pages/SecurityPage";
import { TeamsPage } from "./pages/TeamsPage";
import { NotificationsPage } from "./pages/NotificationsPage";
import { SubscriptionsPage } from "./pages/SubscriptionsPage";
import { SupportPage } from "./pages/SupportPage";
import { SettingsPage } from "./pages/SettingsPage";
import { AdminUsersPage } from "./pages/AdminUsersPage";
import { AdminRolesPage } from "./pages/AdminRolesPage";
import { AdminAIProvidersPage } from "./pages/AdminAIProvidersPage";
import { AuditLogsPage } from "./pages/AuditLogsPage";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      staleTime: 15000,
    },
  },
});

const AppRoutes: React.FC = () => {
  const initialize = useAuthStore((s) => s.initialize);

  useEffect(() => {
    initialize();
  }, [initialize]);

  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route path="/forgot-password" element={<ForgotPasswordPage />} />
      <Route path="/reset-password" element={<ForgotPasswordPage />} />
      <Route path="/verify-email" element={<VerifyEmailPage />} />

      <Route
        path="/"
        element={
          <ProtectedRoute>
            <Layout />
          </ProtectedRoute>
        }
      >
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route path="dashboard" element={<DashboardPage />} />
        <Route
          path="projects"
          element={
            <ProtectedRoute permission="projects.view">
              <ProjectsPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="analysis"
          element={
            <ProtectedRoute permission="analysis.view">
              <AnalysisPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="explain"
          element={
            <ProtectedRoute permission="analysis.view">
              <ExplanationPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="debug"
          element={
            <ProtectedRoute permission="analysis.view">
              <DebuggingPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="optimize"
          element={
            <ProtectedRoute permission="analysis.view">
              <OptimizationPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="unit-tests"
          element={
            <ProtectedRoute permission="analysis.view">
              <UnitTestsPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="github"
          element={
            <ProtectedRoute permission="github.connect">
              <GitHubPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="code-review"
          element={
            <ProtectedRoute permission="reviews.view">
              <CodeReviewPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="security"
          element={
            <ProtectedRoute permission="security.view">
              <SecurityPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="teams"
          element={
            <ProtectedRoute permission="teams.view">
              <TeamsPage />
            </ProtectedRoute>
          }
        />
        <Route path="notifications" element={<NotificationsPage />} />
        <Route
          path="subscriptions"
          element={
            <ProtectedRoute permission="subscriptions.view">
              <SubscriptionsPage />
            </ProtectedRoute>
          }
        />
        <Route path="support" element={<SupportPage />} />
        <Route path="settings" element={<SettingsPage />} />
        <Route
          path="admin/users"
          element={
            <ProtectedRoute permission="users.view">
              <AdminUsersPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="admin/roles"
          element={
            <ProtectedRoute permission="roles.view">
              <AdminRolesPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="admin/ai-providers"
          element={
            <ProtectedRoute permission="ai_providers.view">
              <AdminAIProvidersPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="admin/audit-logs"
          element={
            <ProtectedRoute permission="audit_logs.view">
              <AuditLogsPage />
            </ProtectedRoute>
          }
        />
      </Route>
      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  );
};

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <AppRoutes />
      </BrowserRouter>
    </QueryClientProvider>
  );
}

export default App;
