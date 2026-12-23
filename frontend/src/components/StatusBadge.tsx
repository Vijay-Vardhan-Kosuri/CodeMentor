import React from "react";

const STYLES: Record<string, string> = {
  critical: "bg-danger/15 text-danger border-danger/30",
  high: "bg-amber/20 text-amber border-amber/40",
  medium: "bg-amber/10 text-amber border-amber/25",
  low: "bg-accent/15 text-accent border-accent/30",
  info: "bg-elevated text-muted border-border",
  passed: "bg-success/15 text-success border-success/30",
  approved: "bg-success/15 text-success border-success/30",
  accepted: "bg-success/15 text-success border-success/30",
  completed: "bg-success/15 text-success border-success/30",
  resolved: "bg-success/15 text-success border-success/30",
  failed: "bg-danger/15 text-danger border-danger/30",
  rejected: "bg-danger/15 text-danger border-danger/30",
  changes_requested: "bg-amber/20 text-amber border-amber/40",
  pending: "bg-elevated text-muted border-border",
  open: "bg-amber/15 text-amber border-amber/30",
  confirmed: "bg-danger/15 text-danger border-danger/30",
  potential: "bg-amber/15 text-amber border-amber/30",
};

export const StatusBadge: React.FC<{ value: string; className?: string }> = ({
  value,
  className = "",
}) => {
  const key = (value || "").toLowerCase();
  const style = STYLES[key] || "bg-elevated text-muted border-border";
  return (
    <span
      className={`inline-flex items-center rounded border px-2 py-0.5 text-xs font-medium capitalize ${style} ${className}`}
    >
      {value.replace(/_/g, " ")}
    </span>
  );
};
