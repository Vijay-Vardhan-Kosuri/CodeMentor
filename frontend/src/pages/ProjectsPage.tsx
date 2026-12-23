import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Archive,
  Download,
  FilePlus,
  FolderArchive,
  Plus,
  Save,
  Trash2,
  Upload,
} from "lucide-react";
import { api, extractErrorMessage } from "../services/api";
import { useAuthStore } from "../store/authStore";
import { useToastStore } from "../store/toastStore";
import { CodeEditor } from "../components/CodeEditor";
import { ConfirmDialog } from "../components/ConfirmDialog";
import { StatusBadge } from "../components/StatusBadge";
import type { PaginatedResponse, Project, ProjectFile } from "../types";

export const ProjectsPage: React.FC = () => {
  const qc = useQueryClient();
  const hasPermission = useAuthStore((s) => s.hasPermission);
  const addToast = useToastStore((s) => s.addToast);

  const [selectedProjectId, setSelectedProjectId] = useState<string | null>(null);
  const [selectedFile, setSelectedFile] = useState<ProjectFile | null>(null);
  const [editedContent, setEditedContent] = useState("");
  const [search, setSearch] = useState("");

  // Modals
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newName, setNewName] = useState("");
  const [newDesc, setNewDesc] = useState("");
  const [newLang, setNewLang] = useState("python");

  const [showNewFileModal, setShowNewFileModal] = useState(false);
  const [newFileName, setNewFileName] = useState("main.py");
  const [deleteTarget, setDeleteTarget] = useState<Project | null>(null);

  const { data: projectsData, isLoading } = useQuery({
    queryKey: ["projects", search],
    queryFn: async () => {
      const res = await api.get<PaginatedResponse<Project>>("/projects/", {
        params: { search },
      });
      return res.data;
    },
  });

  const { data: projectFilesData } = useQuery({
    queryKey: ["project-files", selectedProjectId],
    queryFn: async () => {
      const res = await api.get<{ files: ProjectFile[] }>(
        `/projects/${selectedProjectId}/files/`
      );
      return res.data;
    },
    enabled: Boolean(selectedProjectId),
  });

  const createProjectMut = useMutation({
    mutationFn: () =>
      api.post<Project>("/projects/", {
        name: newName,
        description: newDesc,
        primary_language: newLang,
      }),
    onSuccess: (res) => {
      qc.invalidateQueries({ queryKey: ["projects"] });
      setSelectedProjectId(res.data.id);
      setShowCreateModal(false);
      setNewName("");
      setNewDesc("");
      addToast({ type: "success", title: "Project created" });
    },
    onError: (err) =>
      addToast({ type: "error", title: "Error", description: extractErrorMessage(err) }),
  });

  const createFileMut = useMutation({
    mutationFn: () =>
      api.post<ProjectFile>(`/projects/${selectedProjectId}/create-file/`, {
        file_name: newFileName,
        relative_path: newFileName,
        content: `# ${newFileName}\n`,
      }),
    onSuccess: (res) => {
      qc.invalidateQueries({ queryKey: ["project-files", selectedProjectId] });
      qc.invalidateQueries({ queryKey: ["projects"] });
      setShowNewFileModal(false);
      setSelectedFile(res.data);
      setEditedContent(res.data.content || "");
      addToast({ type: "success", title: "File created" });
    },
    onError: (err) =>
      addToast({ type: "error", title: "Error", description: extractErrorMessage(err) }),
  });

  const saveFileMut = useMutation({
    mutationFn: () =>
      api.patch<ProjectFile>(`/projects/files/${selectedFile?.id}/`, {
        content: editedContent,
      }),
    onSuccess: (res) => {
      setSelectedFile(res.data);
      qc.invalidateQueries({ queryKey: ["project-files", selectedProjectId] });
      addToast({ type: "success", title: "File saved" });
    },
    onError: (err) =>
      addToast({ type: "error", title: "Error", description: extractErrorMessage(err) }),
  });

  const deleteProjectMut = useMutation({
    mutationFn: (id: string) => api.delete(`/projects/${id}/`),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["projects"] });
      if (deleteTarget?.id === selectedProjectId) {
        setSelectedProjectId(null);
        setSelectedFile(null);
      }
      setDeleteTarget(null);
      addToast({ type: "success", title: "Project deleted" });
    },
    onError: (err) =>
      addToast({ type: "error", title: "Delete failed", description: extractErrorMessage(err) }),
  });

  const handleOpenFile = async (fileId: string) => {
    try {
      const res = await api.get<ProjectFile>(`/projects/files/${fileId}/`);
      setSelectedFile(res.data);
      setEditedContent(res.data.content || "");
    } catch (err) {
      addToast({ type: "error", title: "Could not load file", description: extractErrorMessage(err) });
    }
  };

  const handleUploadFiles = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files;
    if (!files || files.length === 0) return;
    const formData = new FormData();
    if (selectedProjectId) formData.append("project_id", selectedProjectId);
    else formData.append("project_name", "Uploaded Source Files");
    Array.from(files).forEach((f) => formData.append("files", f));
    try {
      const res = await api.post<{ project_id: string; uploaded: unknown[] }>(
        "/uploads/files/",
        formData,
        { headers: { "Content-Type": "multipart/form-data" } }
      );
      qc.invalidateQueries({ queryKey: ["projects"] });
      setSelectedProjectId(res.data.project_id);
      qc.invalidateQueries({ queryKey: ["project-files", res.data.project_id] });
      addToast({
        type: "success",
        title: "Files uploaded",
        description: `${res.data.uploaded.length} file(s) added.`,
      });
    } catch (err) {
      addToast({ type: "error", title: "Upload failed", description: extractErrorMessage(err) });
    }
    e.target.value = "";
  };

  const handleUploadZip = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const formData = new FormData();
    formData.append("archive", file);
    try {
      const res = await api.post<{ project_id: string; extracted_count: number }>(
        "/uploads/zip/",
        formData,
        { headers: { "Content-Type": "multipart/form-data" } }
      );
      qc.invalidateQueries({ queryKey: ["projects"] });
      setSelectedProjectId(res.data.project_id);
      qc.invalidateQueries({ queryKey: ["project-files", res.data.project_id] });
      addToast({
        type: "success",
        title: "ZIP archive extracted",
        description: `${res.data.extracted_count} source file(s) imported.`,
      });
    } catch (err) {
      addToast({ type: "error", title: "ZIP upload failed", description: extractErrorMessage(err) });
    }
    e.target.value = "";
  };

  const handleDownloadProject = async (project: Project) => {
    try {
      const res = await api.get(`/projects/${project.id}/download/`, {
        responseType: "blob",
      });
      const url = URL.createObjectURL(res.data);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${project.name}.zip`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      addToast({ type: "error", title: "Download failed", description: extractErrorMessage(err) });
    }
  };

  const handleArchiveToggle = async (project: Project) => {
    try {
      await api.post(`/projects/${project.id}/archive/`);
      qc.invalidateQueries({ queryKey: ["projects"] });
      addToast({
        type: "info",
        title: project.is_archived ? "Project unarchived" : "Project archived",
      });
    } catch (err) {
      addToast({ type: "error", title: "Error", description: extractErrorMessage(err) });
    }
  };

  const projects = projectsData?.results ?? [];
  const selectedProject = projects.find((p) => p.id === selectedProjectId) || null;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-ink">Projects & Codebase</h1>
          <p className="text-sm text-muted">
            Upload source files or ZIP archives, browse project trees, and edit code.
          </p>
        </div>

        {hasPermission("projects.create") && (
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => setShowCreateModal(true)}
              className="inline-flex items-center gap-1.5 rounded-md bg-accent px-3.5 py-2 text-sm font-medium text-white hover:bg-accent-hover"
            >
              <Plus className="h-4 w-4" /> New Project
            </button>
            <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-md border border-border bg-surface px-3.5 py-2 text-sm font-medium text-ink hover:bg-elevated">
              <Upload className="h-4 w-4" /> Upload Files
              <input type="file" multiple className="hidden" onChange={handleUploadFiles} />
            </label>
            <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-md border border-border bg-surface px-3.5 py-2 text-sm font-medium text-ink hover:bg-elevated">
              <FolderArchive className="h-4 w-4" /> Upload ZIP
              <input type="file" accept=".zip" className="hidden" onChange={handleUploadZip} />
            </label>
          </div>
        )}
      </div>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        {/* Project List */}
        <div className="rounded-lg border border-border bg-surface p-4 lg:col-span-4">
          <input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search projects..."
            className="mb-3 w-full rounded-md border border-border bg-elevated px-3 py-1.5 text-sm text-ink"
          />
          {isLoading ? (
            <div className="py-8 text-center text-xs text-muted">Loading projects...</div>
          ) : projects.length === 0 ? (
            <div className="py-8 text-center text-xs text-muted">
              No projects found. Create one or upload a ZIP archive.
            </div>
          ) : (
            <div className="space-y-2">
              {projects.map((p) => (
                <div
                  key={p.id}
                  onClick={() => {
                    setSelectedProjectId(p.id);
                    setSelectedFile(null);
                  }}
                  className={`cursor-pointer rounded-md border p-3 transition-colors ${
                    selectedProjectId === p.id
                      ? "border-accent bg-accent/10"
                      : "border-border bg-elevated/60 hover:bg-elevated"
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="font-medium text-ink">{p.name}</div>
                    <StatusBadge value={p.primary_language} />
                  </div>
                  <div className="mt-1 flex items-center justify-between text-xs text-muted">
                    <span>
                      {p.file_count} files · {p.total_lines} lines
                    </span>
                    {p.is_archived && <span className="text-amber">Archived</span>}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* File Tree & Editor */}
        <div className="rounded-lg border border-border bg-surface p-4 lg:col-span-8">
          {!selectedProject ? (
            <div className="flex h-96 items-center justify-center text-sm text-muted">
              Select a project on the left to browse and edit its source files.
            </div>
          ) : (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border pb-3">
                <div>
                  <h2 className="text-lg font-semibold text-ink">{selectedProject.name}</h2>
                  <p className="text-xs text-muted">{selectedProject.description || "No description"}</p>
                </div>
                <div className="flex flex-wrap gap-2">
                  {hasPermission("projects.update") && (
                    <button
                      type="button"
                      onClick={() => setShowNewFileModal(true)}
                      className="inline-flex items-center gap-1 rounded border border-border bg-elevated px-2.5 py-1.5 text-xs font-medium text-ink hover:bg-border/40"
                    >
                      <FilePlus className="h-3.5 w-3.5" /> Add File
                    </button>
                  )}
                  {hasPermission("projects.download") && (
                    <button
                      type="button"
                      onClick={() => handleDownloadProject(selectedProject)}
                      className="inline-flex items-center gap-1 rounded border border-border bg-elevated px-2.5 py-1.5 text-xs font-medium text-ink hover:bg-border/40"
                    >
                      <Download className="h-3.5 w-3.5" /> ZIP
                    </button>
                  )}
                  {hasPermission("projects.update") && (
                    <button
                      type="button"
                      onClick={() => handleArchiveToggle(selectedProject)}
                      className="inline-flex items-center gap-1 rounded border border-border bg-elevated px-2.5 py-1.5 text-xs font-medium text-ink hover:bg-border/40"
                    >
                      <Archive className="h-3.5 w-3.5" />
                      {selectedProject.is_archived ? "Unarchive" : "Archive"}
                    </button>
                  )}
                  {hasPermission("projects.delete") && (
                    <button
                      type="button"
                      onClick={() => setDeleteTarget(selectedProject)}
                      className="inline-flex items-center gap-1 rounded border border-danger/40 bg-danger/10 px-2.5 py-1.5 text-xs font-medium text-danger hover:bg-danger/20"
                    >
                      <Trash2 className="h-3.5 w-3.5" /> Delete
                    </button>
                  )}
                </div>
              </div>

              <div className="grid grid-cols-1 gap-4 md:grid-cols-12">
                <div className="max-h-96 overflow-y-auto rounded border border-border bg-elevated p-2 md:col-span-4">
                  <div className="mb-2 px-2 text-xs font-semibold uppercase text-muted">Files</div>
                  {(projectFilesData?.files ?? []).length === 0 ? (
                    <div className="px-2 py-4 text-xs text-muted">No files in project.</div>
                  ) : (
                    (projectFilesData?.files ?? []).map((f) => (
                      <button
                        key={f.id}
                        type="button"
                        onClick={() => handleOpenFile(f.id)}
                        className={`block w-full truncate rounded px-2 py-1.5 text-left text-xs ${
                          selectedFile?.id === f.id
                            ? "bg-accent text-white"
                            : "text-ink hover:bg-surface"
                        }`}
                      >
                        {f.relative_path}
                      </button>
                    ))
                  )}
                </div>

                <div className="md:col-span-8">
                  {selectedFile ? (
                    <div className="space-y-2">
                      <div className="flex items-center justify-between">
                        <span className="font-mono text-xs text-muted">
                          {selectedFile.relative_path} ({selectedFile.language})
                        </span>
                        {hasPermission("projects.update") && (
                          <button
                            type="button"
                            onClick={() => saveFileMut.mutate()}
                            disabled={saveFileMut.isPending}
                            className="inline-flex items-center gap-1 rounded bg-accent px-3 py-1 text-xs font-medium text-white hover:bg-accent-hover"
                          >
                            <Save className="h-3.5 w-3.5" />
                            {saveFileMut.isPending ? "Saving..." : "Save File"}
                          </button>
                        )}
                      </div>
                      <CodeEditor
                        value={editedContent}
                        onChange={setEditedContent}
                        language={selectedFile.language}
                        height="360px"
                        readOnly={!hasPermission("projects.update")}
                      />
                    </div>
                  ) : (
                    <div className="flex h-80 items-center justify-center rounded border border-border bg-elevated text-xs text-muted">
                      Click any file in the list to view or edit its source code.
                    </div>
                  )}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Create Project Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4">
          <div className="w-full max-w-md rounded-lg border border-border bg-surface p-6">
            <h3 className="text-base font-semibold text-ink">Create New Project</h3>
            <div className="mt-4 space-y-3">
              <input
                value={newName}
                onChange={(e) => setNewName(e.target.value)}
                placeholder="Project name"
                className="w-full rounded border border-border bg-elevated px-3 py-2 text-sm text-ink"
              />
              <textarea
                value={newDesc}
                onChange={(e) => setNewDesc(e.target.value)}
                placeholder="Description"
                rows={3}
                className="w-full rounded border border-border bg-elevated px-3 py-2 text-sm text-ink"
              />
              <select
                value={newLang}
                onChange={(e) => setNewLang(e.target.value)}
                className="w-full rounded border border-border bg-elevated px-3 py-2 text-sm text-ink"
              >
                {["python", "typescript", "javascript", "java", "go", "rust", "cpp", "csharp", "php", "ruby", "kotlin", "swift", "sql"].map(
                  (l) => (
                    <option key={l} value={l}>
                      {l}
                    </option>
                  )
                )}
              </select>
            </div>
            <div className="mt-5 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setShowCreateModal(false)}
                className="rounded border border-border bg-elevated px-4 py-2 text-sm text-ink"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={() => createProjectMut.mutate()}
                disabled={!newName.trim() || createProjectMut.isPending}
                className="rounded bg-accent px-4 py-2 text-sm font-medium text-white"
              >
                Create
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Add File Modal */}
      {showNewFileModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4">
          <div className="w-full max-w-sm rounded-lg border border-border bg-surface p-6">
            <h3 className="text-base font-semibold text-ink">Add Source File</h3>
            <input
              value={newFileName}
              onChange={(e) => setNewFileName(e.target.value)}
              placeholder="e.g. src/utils.py"
              className="mt-3 w-full rounded border border-border bg-elevated px-3 py-2 text-sm text-ink"
            />
            <div className="mt-4 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setShowNewFileModal(false)}
                className="rounded border border-border bg-elevated px-3 py-1.5 text-sm text-ink"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={() => createFileMut.mutate()}
                className="rounded bg-accent px-3 py-1.5 text-sm font-medium text-white"
              >
                Create File
              </button>
            </div>
          </div>
        </div>
      )}

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title="Delete Project"
        description={`Are you sure you want to permanently delete "${deleteTarget?.name}" and all its source files?`}
        confirmLabel="Delete Project"
        destructive
        loading={deleteProjectMut.isPending}
        onConfirm={() => deleteTarget && deleteProjectMut.mutate(deleteTarget.id)}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  );
};
