import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, UserPlus, Users } from "lucide-react";
import { api, extractErrorMessage } from "../services/api";
import { useAuthStore } from "../store/authStore";
import { useToastStore } from "../store/toastStore";

interface TeamItem {
  id: string;
  name: string;
  description: string;
  lead_email: string;
  member_count: number;
  members_detail: Array<{
    id: string;
    user_id: string;
    email: string;
    username: string;
    team_role: string;
  }>;
}

export const TeamsPage: React.FC = () => {
  const qc = useQueryClient();
  const hasPermission = useAuthStore((s) => s.hasPermission);
  const addToast = useToastStore((s) => s.addToast);

  const [teamName, setTeamName] = useState("");
  const [teamDesc, setTeamDesc] = useState("");
  const [inviteEmails, setInviteEmails] = useState<Record<string, string>>({});

  const { data: teams } = useQuery({
    queryKey: ["teams"],
    queryFn: async () => (await api.get<{ results: TeamItem[] }>("/teams/")).data.results,
  });

  const createTeamMut = useMutation({
    mutationFn: () => api.post("/teams/", { name: teamName, description: teamDesc }),
    onSuccess: () => {
      setTeamName("");
      setTeamDesc("");
      qc.invalidateQueries({ queryKey: ["teams"] });
      addToast({ type: "success", title: "Team created" });
    },
    onError: (err) =>
      addToast({ type: "error", title: "Error", description: extractErrorMessage(err) }),
  });

  const inviteMut = useMutation({
    mutationFn: ({ teamId, email }: { teamId: string; email: string }) =>
      api.post(`/teams/${teamId}/invite-member/`, { email, team_role: "developer" }),
    onSuccess: (_, vars) => {
      setInviteEmails((prev) => ({ ...prev, [vars.teamId]: "" }));
      qc.invalidateQueries({ queryKey: ["teams"] });
      addToast({ type: "success", title: "Member invited" });
    },
    onError: (err) =>
      addToast({ type: "error", title: "Invite failed", description: extractErrorMessage(err) }),
  });

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-ink">Development Teams</h1>
        <p className="text-sm text-muted">Collaborate on shared repositories and team quality metrics.</p>
      </div>

      {hasPermission("teams.manage") && (
        <div className="flex flex-wrap gap-2 rounded-lg border border-border bg-surface p-4">
          <input
            value={teamName}
            onChange={(e) => setTeamName(e.target.value)}
            placeholder="New team name"
            className="rounded border border-border bg-elevated px-3 py-2 text-sm text-ink"
          />
          <input
            value={teamDesc}
            onChange={(e) => setTeamDesc(e.target.value)}
            placeholder="Description"
            className="flex-1 rounded border border-border bg-elevated px-3 py-2 text-sm text-ink"
          />
          <button
            type="button"
            onClick={() => createTeamMut.mutate()}
            disabled={!teamName.trim() || createTeamMut.isPending}
            className="inline-flex items-center gap-1.5 rounded bg-accent px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
          >
            <Plus className="h-4 w-4" /> Create Team
          </button>
        </div>
      )}

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {(teams ?? []).map((team) => (
          <div key={team.id} className="rounded-lg border border-border bg-surface p-5 space-y-3">
            <div className="flex items-start justify-between">
              <div className="flex items-center gap-2">
                <Users className="h-5 w-5 text-accent" />
                <div>
                  <h2 className="text-base font-semibold text-ink">{team.name}</h2>
                  <p className="text-xs text-muted">{team.description || "No description"}</p>
                </div>
              </div>
              <span className="text-xs text-muted">{team.member_count} members</span>
            </div>

            <div className="space-y-1">
              {team.members_detail.map((m) => (
                <div
                  key={m.id}
                  className="flex items-center justify-between rounded bg-elevated px-3 py-1.5 text-xs"
                >
                  <span className="text-ink">{m.email}</span>
                  <span className="capitalize text-muted">{m.team_role}</span>
                </div>
              ))}
            </div>

            {hasPermission("teams.manage") && (
              <div className="flex gap-2 pt-2">
                <input
                  value={inviteEmails[team.id] || ""}
                  onChange={(e) =>
                    setInviteEmails((prev) => ({ ...prev, [team.id]: e.target.value }))
                  }
                  placeholder="Invite developer by email"
                  className="flex-1 rounded border border-border bg-elevated px-3 py-1.5 text-xs text-ink"
                />
                <button
                  type="button"
                  onClick={() =>
                    inviteMut.mutate({ teamId: team.id, email: inviteEmails[team.id] || "" })
                  }
                  className="inline-flex items-center gap-1 rounded bg-accent px-3 py-1.5 text-xs font-medium text-white"
                >
                  <UserPlus className="h-3.5 w-3.5" /> Invite
                </button>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
};
