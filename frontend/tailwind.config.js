/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: "var(--cm-bg)",
        surface: "var(--cm-surface)",
        elevated: "var(--cm-elevated)",
        border: "var(--cm-border)",
        ink: "var(--cm-ink)",
        muted: "var(--cm-muted)",
        accent: "var(--cm-accent)",
        "accent-hover": "var(--cm-accent-hover)",
        amber: "var(--cm-amber)",
        danger: "var(--cm-danger)",
        success: "var(--cm-success)",
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "sans-serif"],
        mono: ["JetBrains Mono", "Fira Code", "Consolas", "monospace"],
      },
    },
  },
  plugins: [],
};
