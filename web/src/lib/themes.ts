export type ThemeName = "journal_1" | "darkly_1" | "farma_claro" | "farma_oscuro";

export interface ThemeSpec {
  id: ThemeName;
  label: string;
  mode: "light" | "dark";
  swatches: {
    primary: string;
    secondary: string;
    success: string;
    info: string;
    warning: string;
    danger: string;
    bg: string;
    fg: string;
  };
}

export const DEFAULT_LIGHT_THEME: ThemeName = "journal_1";
export const DEFAULT_DARK_THEME: ThemeName = "darkly_1";

export const APP_THEMES: Record<ThemeName, ThemeSpec> = {
  journal_1: {
    id: "journal_1",
    label: "Journal 1 (Claro por defecto)",
    mode: "light",
    swatches: {
      primary: "#eb718c",
      secondary: "#33aaaa",
      success: "#22b24c",
      info: "#336699",
      warning: "#f59925",
      danger: "#f54800",
      bg: "#ffffff",
      fg: "#222222",
    },
  },
  darkly_1: {
    id: "darkly_1",
    label: "Darkly 1 (Oscuro por defecto)",
    mode: "dark",
    swatches: {
      primary: "#375a7f",
      secondary: "#444444",
      success: "#00bc8c",
      info: "#3498db",
      warning: "#f39c12",
      danger: "#e74c3c",
      bg: "#222222",
      fg: "#ffffff",
    },
  },
  farma_claro: {
    id: "farma_claro",
    label: "Farma Claro (Esmeralda)",
    mode: "light",
    swatches: {
      primary: "#0d9488",
      secondary: "#64748b",
      success: "#16a34a",
      info: "#0284c7",
      warning: "#d97706",
      danger: "#dc2626",
      bg: "#f8fafc",
      fg: "#0f172a",
    },
  },
  farma_oscuro: {
    id: "farma_oscuro",
    label: "Farma Oscuro (Pizarra)",
    mode: "dark",
    swatches: {
      primary: "#14b8a6",
      secondary: "#475569",
      success: "#22c55e",
      info: "#38bdf8",
      warning: "#f59e0b",
      danger: "#ef4444",
      bg: "#1e293b",
      fg: "#f8fafc",
    },
  },
};

export function getToggleTheme(current: ThemeName): ThemeName {
  if (current === "journal_1") return "darkly_1";
  if (current === "darkly_1") return "journal_1";
  if (current === "farma_claro") return "farma_oscuro";
  return "farma_claro";
}
