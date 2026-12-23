import React from "react";
import { DiffEditor } from "@monaco-editor/react";
import { useAuthStore } from "../store/authStore";

interface DiffViewerProps {
  original: string;
  modified: string;
  language?: string;
  height?: string;
}

export const DiffViewer: React.FC<DiffViewerProps> = ({
  original,
  modified,
  language = "python",
  height = "400px",
}) => {
  const theme = useAuthStore((s) => s.theme);

  return (
    <div className="overflow-hidden rounded-md border border-border bg-surface">
      <DiffEditor
        height={height}
        language={language}
        original={original}
        modified={modified}
        theme={theme === "dark" ? "vs-dark" : "light"}
        options={{
          readOnly: true,
          renderSideBySide: true,
          minimap: { enabled: false },
          fontSize: 13,
          scrollBeyondLastLine: false,
          automaticLayout: true,
        }}
      />
    </div>
  );
};
