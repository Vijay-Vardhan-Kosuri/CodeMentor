export type RoleSlug =
  | "super_admin"
  | "admin"
  | "team_lead"
  | "code_reviewer"
  | "developer"
  | "viewer"
  | string;

export interface AuthUser {
  id: string;
  email: string;
  username: string;
  full_name: string;
  avatar_initials: string;
  role: RoleSlug;
  role_name: string;
  hierarchy_level: number;
  permissions: string[];
  is_verified: boolean;
  mfa_enabled: boolean;
  preferred_theme: "dark" | "light";
  preferred_explanation_level: "beginner" | "intermediate" | "advanced";
  job_title?: string;
  bio?: string;
}

export interface Project {
  id: string;
  name: string;
  description: string;
  owner: string;
  owner_email: string;
  owner_username: string;
  team: string | null;
  primary_language: string;
  visibility: "private" | "team" | "organization";
  is_archived: boolean;
  source_type: string;
  github_repo_full_name: string;
  file_count: number;
  total_lines: number;
  created_at: string;
  updated_at: string;
}

export interface ProjectFile {
  id: string;
  project?: string;
  file_name: string;
  relative_path: string;
  language: string;
  encoding?: string;
  content?: string;
  size_bytes: number;
  line_count: number;
  updated_at: string;
}

export interface AnalysisFinding {
  id: string;
  title: string;
  description: string;
  file_name: string;
  line_number: number;
  severity: "critical" | "high" | "medium" | "low" | "info";
  category: string;
  explanation: string;
  suggested_fix: string;
  confidence: number;
  source: "static" | "ai";
  resolution_status: "open" | "resolved" | "ignored";
}

export interface AnalysisReport {
  id: string;
  project: string | null;
  project_name: string | null;
  title: string;
  scope: string;
  language: string;
  status: string;
  quality_score: number;
  summary: string;
  ai_provider_used: string;
  ai_warning: string;
  finding_counts: Record<string, number>;
  findings: AnalysisFinding[];
  created_at: string;
}

export interface NotificationItem {
  id: string;
  title: string;
  message: string;
  category: string;
  link: string;
  is_read: boolean;
  created_at: string;
}

export interface PaginatedResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  page: number;
  page_size: number;
  total_pages: number;
  results: T[];
}
