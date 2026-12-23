import React from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  Activity,
  AlertOctagon,
  Cpu,
  FileCode2,
  FolderGit2,
  Terminal,
  Users,
} from "lucide-react";
import { api } from "../services/api";
import { useAuthStore } from "../store/authStore";

interface DashboardResponse {
  role: string;
  developer: {
    total_projects: number;
    total_analyzed_files: number;
    total_issues: number;
    critical_issues: number;
    generated_unit_tests: number;
    github_repos_count: number;
    recent_analyses: Array<{
      id: string;
      title: string;
      language: string;
      quality_score: number;
      created_at: string;
    }>;
    quality_trends: Array<{ label: string; score: number }>;
    severity_breakdown: Array<{ severity: string; count: number }>;
  };
  team_lead?: {
    teams_count: number;
    team_members_count: number;
    assigned_projects_count: number;
    average_quality_score: number;
    pending_reviews_count: number;
  };
  admin?: {
    total_users: number;
    active_users: number;
    suspended_users: number;
    total_projects: number;
    total_ai_requests: number;
    failed_ai_requests: number;
    open_support_tickets: number;
  };
  super_admin?: {
    active_ai_providers: number;
    total_tokens_consumed: number;
    total_security_scans: number;
    recent_audit_events: number;
    role_distribution: Array<{ name: string; slug: string; user_count: number }>;
  };
}

const StatCard: React.FC<{
  label: string;
  value: string | number;
  icon: React.FC<{ className?: string }>;
  accent?: string;
}> = ({ label, value, icon: Icon, accent = "text-accent" }) => (
  <div className="rounded-lg border border-border bg-surface p-4">
    <div className="flex items-center justify-between">
      <span className="text-xs font-medium text-muted">{label}</span>
      <Icon className={`h-4 w-4 ${accent}`} />
    </div>
    <div className="mt-2 text-2xl font-bold text-ink">{value}</div>
  </div>
);

export const DashboardPage: React.FC = () => {
  const user = useAuthStore((s) => s.user);
  const { data, isLoading } = useQuery({
    queryKey: ["dashboard-analytics"],
    queryFn: async () => {
      const res = await api.get<DashboardResponse>("/analytics/dashboard/");
      return res.data;
    },
  });

  if (isLoading || !data) {
    return <div className="py-12 text-center text-sm text-muted">Loading analytics...</div>;
  }

  const dev = data.developer;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-ink">
            Welcome, {user?.full_name || user?.username}
          </h1>
          <p className="text-sm text-muted">
            Role: <span className="font-medium text-ink">{user?.role_name}</span> — Live
            metrics from your workspace database.
          </p>
        </div>
        <div className="flex gap-2">
          <Link
            to="/projects"
            className="rounded-md bg-accent px-4 py-2 text-sm font-medium text-white hover:bg-accent-hover"
          >
            Open Projects
          </Link>
          <Link
            to="/analysis"
            className="rounded-md border border-border bg-surface px-4 py-2 text-sm font-medium text-ink hover:bg-elevated"
          >
            Run Analysis
          </Link>
        </div>
      </div>

      {/* Developer Metrics */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-6">
        <StatCard label="Projects" value={dev.total_projects} icon={FileCode2} />
        <StatCard label="Analyzed Files" value={dev.total_analyzed_files} icon={Activity} />
        <StatCard label="Issues Found" value={dev.total_issues} icon={AlertOctagon} accent="text-amber" />
        <StatCard label="Critical Issues" value={dev.critical_issues} icon={AlertOctagon} accent="text-danger" />
        <StatCard label="Unit Test Suites" value={dev.generated_unit_tests} icon={Terminal} />
        <StatCard label="GitHub Repos" value={dev.github_repos_count} icon={FolderGit2} />
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-lg border border-border bg-surface p-5">
          <h2 className="mb-4 text-sm font-semibold text-ink">Code Quality Score Trend</h2>
          {dev.quality_trends.length === 0 ? (
            <div className="flex h-56 items-center justify-center text-xs text-muted">
              Run an analysis to populate quality trend metrics.
            </div>
          ) : (
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={dev.quality_trends}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--cm-border)" />
                  <XAxis dataKey="label" stroke="var(--cm-muted)" fontSize={11} />
                  <YAxis domain={[0, 100]} stroke="var(--cm-muted)" fontSize={11} />
                  <Tooltip />
                  <Line type="monotone" dataKey="score" stroke="#2a8c72" strokeWidth={2} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="rounded-lg border border-border bg-surface p-5">
          <h2 className="mb-4 text-sm font-semibold text-ink">Findings by Severity</h2>
          {dev.severity_breakdown.length === 0 ? (
            <div className="flex h-56 items-center justify-center text-xs text-muted">
              No findings recorded yet.
            </div>
          ) : (
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={dev.severity_breakdown}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--cm-border)" />
                  <XAxis dataKey="severity" stroke="var(--cm-muted)" fontSize={11} />
                  <YAxis stroke="var(--cm-muted)" fontSize={11} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#d48a34" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </div>

      {/* Team Lead Section */}
      {data.team_lead && (
        <div className="rounded-lg border border-border bg-surface p-5">
          <h2 className="mb-3 text-sm font-semibold text-ink">Team Lead Overview</h2>
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-5">
            <StatCard label="Teams" value={data.team_lead.teams_count} icon={Users} />
            <StatCard label="Team Members" value={data.team_lead.team_members_count} icon={Users} />
            <StatCard label="Assigned Projects" value={data.team_lead.assigned_projects_count} icon={FileCode2} />
            <StatCard label="Avg Quality" value={`${data.team_lead.average_quality_score}%`} icon={Activity} />
            <StatCard label="Pending Reviews" value={data.team_lead.pending_reviews_count} icon={AlertOctagon} accent="text-amber" />
          </div>
        </div>
      )}

      {/* Admin & Super Admin Sections */}
      {data.admin && (
        <div className="rounded-lg border border-border bg-surface p-5">
          <h2 className="mb-3 text-sm font-semibold text-ink">Platform Administration</h2>
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
            <StatCard label="Total Users" value={data.admin.total_users} icon={Users} />
            <StatCard label="Active Users" value={data.admin.active_users} icon={Users} />
            <StatCard label="AI Requests" value={data.admin.total_ai_requests} icon={Cpu} />
            <StatCard label="Open Support" value={data.admin.open_support_tickets} icon={AlertOctagon} accent="text-amber" />
          </div>
        </div>
      )}

      {data.super_admin && (
        <div className="rounded-lg border border-border bg-surface p-5">
          <h2 className="mb-3 text-sm font-semibold text-ink">Super Admin System Health</h2>
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
            <StatCard label="Active AI Providers" value={data.super_admin.active_ai_providers} icon={Cpu} />
            <StatCard label="Tokens Consumed" value={data.super_admin.total_tokens_consumed.toLocaleString()} icon={Activity} />
            <StatCard label="Security Scans" value={data.super_admin.total_security_scans} icon={AlertOctagon} />
            <StatCard label="Audit Events" value={data.super_admin.recent_audit_events} icon={Activity} />
          </div>
        </div>
      )}

      {/* Recent Analyses */}
      <div className="rounded-lg border border-border bg-surface p-5">
        <h2 className="mb-3 text-sm font-semibold text-ink">Recent Analyses</h2>
        {dev.recent_analyses.length === 0 ? (
          <p className="text-xs text-muted">No analyses yet. Upload a project or run a snippet scan.</p>
        ) : (
          <div className="divide-y divide-border">
            {dev.recent_analyses.map((a) => (
              <div key={a.id} className="flex items-center justify-between py-2.5 text-sm">
                <div>
                  <div className="font-medium text-ink">{a.title}</div>
                  <div className="text-xs text-muted">{a.language}</div>
                </div>
                <div className="text-sm font-semibold text-accent">{a.quality_score}/100</div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
