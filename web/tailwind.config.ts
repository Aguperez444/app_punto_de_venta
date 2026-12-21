import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          primary: "rgb(var(--color-primary) / <alpha-value>)",
          secondary: "rgb(var(--color-secondary) / <alpha-value>)",
          success: "rgb(var(--color-success) / <alpha-value>)",
          info: "rgb(var(--color-info) / <alpha-value>)",
          warning: "rgb(var(--color-warning) / <alpha-value>)",
          danger: "rgb(var(--color-danger) / <alpha-value>)",
        },
        surface: {
          bg: "rgb(var(--color-bg) / <alpha-value>)",
          card: "rgb(var(--color-card) / <alpha-value>)",
          subtle: "rgb(var(--color-subtle) / <alpha-value>)",
          border: "rgb(var(--color-border) / <alpha-value>)",
          fg: "rgb(var(--color-fg) / <alpha-value>)",
          muted: "rgb(var(--color-muted) / <alpha-value>)",
          input: "rgb(var(--color-input-bg) / <alpha-value>)",
        },
      },
    },
  },
  plugins: [],
};

export default config;
