import React from "react";
import Editor from "@monaco-editor/react";
import { useAuthStore } from "../store/authStore";

interface CodeEditorProps {
  value: string;
  onChange?: (value: string) => void;
  language?: string;
  height?: string;
  readOnly?: boolean;
}

const LANGUAGE_MAP: Record<string, string> = {
  python: "python",
  javascript: "javascript",
  typescript: "typescript",
  java: "java",
  c: "c",
  cpp: "cpp",
  csharp: "csharp",
  php: "php",
  go: "go",
  rust: "rust",
  ruby: "ruby",
  kotlin: "kotlin",
  swift: "swift",
  html: "html",
  css: "css",
  sql: "sql",
};

export const CodeEditor: React.FC<CodeEditorProps> = ({
  value,
  onChange,
  language = "python",
  height = "380px",
  readOnly = false,
}) => {
  const theme = useAuthStore((s) => s.theme);
  const monacoLang = LANGUAGE_MAP[language] || "plaintext";

  return (
    <div className="overflow-hidden rounded-md border border-border bg-surface">
      <Editor
        height={height}
        language={monacoLang}
        value={value}
        theme={theme === "dark" ? "vs-dark" : "light"}
        onChange={(val) => onChange?.(val ?? "")}
        options={{
          readOnly,
          minimap: { enabled: false },
          fontSize: 13,
          lineNumbers: "on",
          scrollBeyondLastLine: false,
          automaticLayout: true,
          tabSize: 4,
          wordWrap: "on",
        }}
      />
    </div>
  );
};
