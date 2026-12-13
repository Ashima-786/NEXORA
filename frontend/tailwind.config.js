/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
        display: ["Space Grotesk", "Inter", "sans-serif"],
        mono: ["JetBrains Mono", "monospace"],
      },
      colors: {
        midnight: {
          950: "#040711",
          900: "#070b18",
          850: "#0b1122",
          800: "#10182f",
          700: "#192444",
        },
        nexora: {
          blue: "#3b82f6",
          violet: "#8b5cf6",
          cyan: "#22d3ee",
        },
      },
      boxShadow: {
        glow: "0 0 24px -6px rgba(59, 130, 246, 0.35), 0 0 12px -4px rgba(139, 92, 246, 0.25)",
      },
    },
  },
  plugins: [],
};
