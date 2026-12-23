"use client";

import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { APP_THEMES, DEFAULT_LIGHT_THEME, getToggleTheme, type ThemeName } from "@/lib/themes";
import { parseDecimal } from "@/lib/format";
import type { CartLine, Product } from "@/lib/types";

// --- Theme Context ---
interface ThemeContextValue {
  theme: ThemeName;
  isDark: boolean;
  setTheme: (next: ThemeName) => void;
  toggleTheme: () => void;
}

const ThemeContext = createContext<ThemeContextValue | null>(null);
const THEME_STORAGE_KEY = "app_farmacia_theme";

// --- Toast Context ---
type ToastKind = "success" | "error" | "info";
interface ToastItem {
  id: number;
  kind: ToastKind;
  message: string;
}
interface ToastContextValue {
  showToast: (message: string, kind?: ToastKind) => void;
}
const ToastContext = createContext<ToastContextValue | null>(null);

// --- Cart Context ---
interface CartContextValue {
  lines: CartLine[];
  isEmpty: boolean;
  hasItems: boolean;
  itemsCount: number;
  totalUnits: number;
  totalAmount: number;
  addItem: (product: Product, quantity: number) => void;
  updateQuantity: (productId: number, newQuantity: number) => void;
  removeItem: (productId: number) => void;
  clearCart: () => void;
}
const CartContext = createContext<CartContextValue | null>(null);

// --- Admin Auth Context ---
interface AdminAuthContextValue {
  isAdminUnlocked: boolean;
  unlockAdmin: () => void;
  lockAdmin: () => void;
}
const AdminAuthContext = createContext<AdminAuthContextValue | null>(null);
const ADMIN_SESSION_KEY = "app_farmacia_admin_unlocked";

export function AppProviders({ children }: { children: React.ReactNode }) {
  // Theme state
  const [theme, setThemeState] = useState<ThemeName>(DEFAULT_LIGHT_THEME);

  useEffect(() => {
    const saved = window.localStorage.getItem(THEME_STORAGE_KEY) as ThemeName | null;
    const initial = saved && saved in APP_THEMES ? saved : DEFAULT_LIGHT_THEME;
    setThemeState(initial);
    document.documentElement.dataset.theme = initial;
  }, []);

  const setTheme = useCallback((next: ThemeName) => {
    setThemeState(next);
    document.documentElement.dataset.theme = next;
    window.localStorage.setItem(THEME_STORAGE_KEY, next);
  }, []);

  const toggleTheme = useCallback(() => {
    setThemeState((prev) => {
      const next = getToggleTheme(prev);
      document.documentElement.dataset.theme = next;
      window.localStorage.setItem(THEME_STORAGE_KEY, next);
      return next;
    });
  }, []);

  const themeValue = useMemo<ThemeContextValue>(
    () => ({
      theme,
      isDark: APP_THEMES[theme].mode === "dark",
      setTheme,
      toggleTheme,
    }),
    [theme, setTheme, toggleTheme]
  );

  // Toast state
  const [toasts, setToasts] = useState<ToastItem[]>([]);
  const showToast = useCallback((message: string, kind: ToastKind = "info") => {
    const id = Date.now() + Math.floor(Math.random() * 1000);
    setToasts((prev) => [...prev.slice(-3), { id, kind, message }]);
    window.setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 3800);
  }, []);

  // Cart state
  const [lines, setLines] = useState<CartLine[]>([]);

  const addItem = useCallback((product: Product, quantity: number) => {
    if (quantity <= 0) return;
    setLines((prev) => {
      const idx = prev.findIndex((l) => l.product.id_producto === product.id_producto);
      if (idx >= 0) {
        const copy = [...prev];
        copy[idx] = { product, quantity: copy[idx].quantity + quantity };
        return copy;
      }
      return [...prev, { product, quantity }];
    });
  }, []);

  const updateQuantity = useCallback((productId: number, newQuantity: number) => {
    setLines((prev) => {
      if (newQuantity <= 0) {
        return prev.filter((l) => l.product.id_producto !== productId);
      }
      return prev.map((l) =>
        l.product.id_producto === productId ? { ...l, quantity: newQuantity } : l
      );
    });
  }, []);

  const removeItem = useCallback((productId: number) => {
    setLines((prev) => prev.filter((l) => l.product.id_producto !== productId));
  }, []);

  const clearCart = useCallback(() => {
    setLines([]);
  }, []);

  // Aviso del navegador si intenta cerrar/recargar pestaña con productos en el carrito
  useEffect(() => {
    if (lines.length === 0) return;
    const handleBeforeUnload = (e: BeforeUnloadEvent) => {
      e.preventDefault();
      e.returnValue = "";
    };
    window.addEventListener("beforeunload", handleBeforeUnload);
    return () => window.removeEventListener("beforeunload", handleBeforeUnload);
  }, [lines.length]);

  const cartValue = useMemo<CartContextValue>(() => {
    const totalUnits = lines.reduce((acc, l) => acc + l.quantity, 0);
    const totalAmount = lines.reduce(
      (acc, l) => acc + parseDecimal(l.product.precio) * l.quantity,
      0
    );
    return {
      lines,
      isEmpty: lines.length === 0,
      hasItems: lines.length > 0,
      itemsCount: lines.length,
      totalUnits,
      totalAmount: Math.round(totalAmount * 100) / 100,
      addItem,
      updateQuantity,
      removeItem,
      clearCart,
    };
  }, [lines, addItem, updateQuantity, removeItem, clearCart]);

  // Admin auth state
  const [isAdminUnlocked, setIsAdminUnlocked] = useState(false);

  useEffect(() => {
    if (window.sessionStorage.getItem(ADMIN_SESSION_KEY) === "1") {
      setIsAdminUnlocked(true);
    }
  }, []);

  const unlockAdmin = useCallback(() => {
    setIsAdminUnlocked(true);
    window.sessionStorage.setItem(ADMIN_SESSION_KEY, "1");
  }, []);

  const lockAdmin = useCallback(() => {
    setIsAdminUnlocked(false);
    window.sessionStorage.removeItem(ADMIN_SESSION_KEY);
  }, []);

  const adminValue = useMemo<AdminAuthContextValue>(
    () => ({ isAdminUnlocked, unlockAdmin, lockAdmin }),
    [isAdminUnlocked, unlockAdmin, lockAdmin]
  );

  return (
    <ThemeContext.Provider value={themeValue}>
      <ToastContext.Provider value={{ showToast }}>
        <AdminAuthContext.Provider value={adminValue}>
          <CartContext.Provider value={cartValue}>
            {children}

            {/* Toast stack responsive */}
            <div
              aria-live="polite"
              className="pointer-events-none fixed bottom-20 left-3 right-3 z-50 flex flex-col gap-2 sm:bottom-5 sm:left-auto sm:right-5 sm:w-96"
            >
              {toasts.map((t) => {
                const bg =
                  t.kind === "success"
                    ? "bg-brand-success text-white"
                    : t.kind === "error"
                      ? "bg-brand-danger text-white"
                      : "bg-brand-info text-white";
                return (
                  <div
                    key={t.id}
                    className={`pointer-events-auto rounded-xl px-4 py-3 text-sm font-medium shadow-lg ${bg}`}
                  >
                    {t.message}
                  </div>
                );
              })}
            </div>
          </CartContext.Provider>
        </AdminAuthContext.Provider>
      </ToastContext.Provider>
    </ThemeContext.Provider>
  );
}

export function useTheme() {
  const ctx = useContext(ThemeContext);
  if (!ctx) throw new Error("useTheme debe usarse dentro de AppProviders");
  return ctx;
}

export function useToast() {
  const ctx = useContext(ToastContext);
  if (!ctx) throw new Error("useToast debe usarse dentro de AppProviders");
  return ctx;
}

export function useCart() {
  const ctx = useContext(CartContext);
  if (!ctx) throw new Error("useCart debe usarse dentro de AppProviders");
  return ctx;
}

export function useAdminAuth() {
  const ctx = useContext(AdminAuthContext);
  if (!ctx) throw new Error("useAdminAuth debe usarse dentro de AppProviders");
  return ctx;
}
