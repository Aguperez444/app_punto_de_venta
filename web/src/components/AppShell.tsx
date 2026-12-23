"use client";

import React, { useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import {
  AlertTriangle,
  ArchiveX,
  BadgeDollarSign,
  BarChart3,
  Boxes,
  Lock,
  LockOpen,
  Menu,
  Moon,
  PackagePlus,
  Pencil,
  ReceiptText,
  Search,
  Settings,
  ShoppingCart,
  Sun,
  X,
} from "lucide-react";
import { api } from "@/lib/api";
import type { HealthResponse } from "@/lib/types";
import { useAdminAuth, useCart, useTheme } from "./AppProviders";
import { Modal } from "./Modal";

interface NavItem {
  href: string;
  label: string;
  shortLabel: string;
  icon: React.ComponentType<{ className?: string }>;
  admin?: boolean;
}

const DAILY_NAV: NavItem[] = [
  { href: "/", label: "Buscar productos", shortLabel: "Vender", icon: Search },
  { href: "/productos/nuevo", label: "Añadir nuevos productos", shortLabel: "Nuevo", icon: PackagePlus },
  { href: "/ventas", label: "Listado de ventas", shortLabel: "Ventas", icon: ReceiptText },
  { href: "/stock", label: "Añadir / Ajustar Stock", shortLabel: "Stock", icon: Boxes },
  { href: "/sin-stock", label: "Productos sin stock", shortLabel: "Sin stock", icon: AlertTriangle },
];

// Opciones protegidas con contraseña agrupadas al final (mismo orden que Tkinter)
const ADMIN_NAV: NavItem[] = [
  { href: "/precios", label: "Actualizar los precios", shortLabel: "Precios", icon: BadgeDollarSign, admin: true },
  { href: "/editar-productos", label: "Editar productos", shortLabel: "Editar", icon: Pencil, admin: true },
  { href: "/baja-productos", label: "Dar de baja productos", shortLabel: "Bajas", icon: ArchiveX, admin: true },
  { href: "/movimiento", label: "Movimiento de productos", shortLabel: "Movimiento", icon: BarChart3, admin: true },
];

const ALL_NAV = [
  ...DAILY_NAV,
  ...ADMIN_NAV,
  { href: "/configuracion", label: "Configuración", shortLabel: "Config", icon: Settings },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { isDark, toggleTheme } = useTheme();
  const { hasItems, itemsCount, clearCart } = useCart();
  const { isAdminUnlocked, lockAdmin } = useAdminAuth();

  const [drawerOpen, setDrawerOpen] = useState(false);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [pendingRoute, setPendingRoute] = useState<string | null>(null);

  useEffect(() => {
    let mounted = true;
    const check = () => {
      api
        .health()
        .then((res) => {
          if (mounted) setHealth(res);
        })
        .catch(() => {
          if (mounted) setHealth(null);
        });
    };
    check();
    const timer = window.setInterval(check, 30000);
    return () => {
      mounted = false;
      window.clearInterval(timer);
    };
  }, []);

  const currentItem = ALL_NAV.find((item) => item.href === pathname) || DAILY_NAV[0];

  const handleNavigate = (href: string) => {
    setDrawerOpen(false);
    if (href === pathname) return;
    // Misma regla que Tkinter: avisar si sale de Búsqueda con artículos en el carrito
    if (pathname === "/" && hasItems) {
      setPendingRoute(href);
      return;
    }
    router.push(href);
  };

  const confirmLeaveWithCart = () => {
    const dest = pendingRoute;
    setPendingRoute(null);
    clearCart();
    if (dest) router.push(dest);
  };

  const renderNavList = () => (
    <div className="flex flex-1 flex-col gap-5 overflow-y-auto px-3 py-4">
      <div>
        <p className="mb-2 px-3 text-[11px] font-bold uppercase tracking-wider text-surface-muted">
          Mostrador y Stock
        </p>
        <nav className="flex flex-col gap-1">
          {DAILY_NAV.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href;
            return (
              <button
                key={item.href}
                type="button"
                onClick={() => handleNavigate(item.href)}
                className={`flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left text-sm font-semibold transition ${
                  active
                    ? "bg-brand-primary text-white shadow-sm"
                    : "text-surface-fg hover:bg-surface-subtle"
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span className="truncate">{item.label}</span>
              </button>
            );
          })}
        </nav>
      </div>

      <div>
        <div className="mb-2 flex items-center justify-between px-3">
          <p className="text-[11px] font-bold uppercase tracking-wider text-surface-muted">
            Administración
          </p>
          {isAdminUnlocked ? (
            <button
              type="button"
              onClick={lockAdmin}
              title="Bloquear sesión administrativa"
              className="inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-[11px] font-semibold text-brand-success hover:bg-surface-subtle"
            >
              <LockOpen className="h-3 w-3" />
              Abierta
            </button>
          ) : (
            <span className="inline-flex items-center gap-1 text-[11px] text-surface-muted">
              <Lock className="h-3 w-3" />
              Clave
            </span>
          )}
        </div>
        <nav className="flex flex-col gap-1">
          {ADMIN_NAV.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href;
            return (
              <button
                key={item.href}
                type="button"
                onClick={() => handleNavigate(item.href)}
                className={`flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left text-sm font-semibold transition ${
                  active
                    ? "bg-brand-primary text-white shadow-sm"
                    : "text-surface-fg hover:bg-surface-subtle"
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span className="truncate">{item.label}</span>
              </button>
            );
          })}
        </nav>
      </div>

      <div className="mt-auto border-t border-surface-border pt-3">
        <button
          type="button"
          onClick={() => handleNavigate("/configuracion")}
          className={`flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left text-sm font-semibold transition ${
            pathname === "/configuracion"
              ? "bg-brand-primary text-white shadow-sm"
              : "text-surface-fg hover:bg-surface-subtle"
          }`}
        >
          <Settings className="h-4 w-4 shrink-0" />
          <span>Configuración</span>
        </button>

        <div className="mt-3 flex items-center justify-between px-3 text-xs text-surface-muted">
          <span className="inline-flex items-center gap-1.5">
            <span
              className={`h-2 w-2 rounded-full ${
                health?.status === "ok" ? "bg-brand-success" : "bg-brand-danger"
              }`}
            />
            {health?.status === "ok" ? `API v${health.version}` : "API sin conexión"}
          </span>
          <button
            type="button"
            onClick={toggleTheme}
            className="inline-flex items-center gap-1 rounded-lg border border-surface-border px-2 py-1 text-xs font-medium text-surface-fg hover:bg-surface-subtle"
          >
            {isDark ? <Sun className="h-3.5 w-3.5" /> : <Moon className="h-3.5 w-3.5" />}
            {isDark ? "Claro" : "Oscuro"}
          </button>
        </div>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-surface-bg text-surface-fg">
      {/* Sidebar Desktop (lg+) */}
      <aside className="hidden lg:sticky lg:top-0 lg:flex lg:h-screen lg:w-64 lg:shrink-0 lg:flex-col lg:border-r lg:border-surface-border lg:bg-surface-card">
        <div className="flex h-16 items-center gap-3 border-b border-surface-border px-4">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src="/icon.svg" alt="APP Farmacia" className="h-9 w-9 rounded-lg" />
          <div className="min-w-0">
            <p className="truncate text-sm font-bold text-surface-fg">APP Farmacia</p>
            <p className="truncate text-[11px] text-surface-muted">Punto de Venta Web</p>
          </div>
        </div>
        {renderNavList()}
      </aside>

      {/* Drawer móvil */}
      {drawerOpen && (
        <div
          className="fixed inset-0 z-50 flex bg-black/60 lg:hidden"
          onClick={(e) => {
            if (e.target === e.currentTarget) setDrawerOpen(false);
          }}
        >
          <div className="flex h-full w-72 max-w-[85vw] flex-col bg-surface-card shadow-2xl">
            <div className="flex h-14 items-center justify-between border-b border-surface-border px-4">
              <div className="flex items-center gap-2.5">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img src="/icon.svg" alt="APP Farmacia" className="h-8 w-8 rounded-lg" />
                <span className="text-sm font-bold">APP Farmacia</span>
              </div>
              <button
                type="button"
                onClick={() => setDrawerOpen(false)}
                className="rounded-lg p-1.5 text-surface-muted hover:bg-surface-subtle"
                aria-label="Cerrar menú"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            {renderNavList()}
          </div>
        </div>
      )}

      {/* Columna principal */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Top bar móvil / compacta */}
        <header className="sticky top-0 z-30 flex h-14 items-center justify-between gap-2 border-b border-surface-border bg-surface-card/95 px-3 backdrop-blur lg:hidden">
          <div className="flex min-w-0 items-center gap-2">
            <button
              type="button"
              onClick={() => setDrawerOpen(true)}
              className="rounded-lg p-2 text-surface-fg hover:bg-surface-subtle"
              aria-label="Abrir menú"
            >
              <Menu className="h-5 w-5" />
            </button>
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src="/icon.svg" alt="" className="h-7 w-7 rounded-md" />
            <span className="truncate text-sm font-bold">{currentItem.label}</span>
          </div>

          <div className="flex items-center gap-1.5">
            {hasItems && pathname !== "/" && (
              <button
                type="button"
                onClick={() => handleNavigate("/")}
                className="inline-flex items-center gap-1 rounded-full bg-brand-success px-2.5 py-1 text-xs font-bold text-white"
              >
                <ShoppingCart className="h-3.5 w-3.5" />
                {itemsCount}
              </button>
            )}
            <button
              type="button"
              onClick={toggleTheme}
              className="rounded-lg p-2 text-surface-fg hover:bg-surface-subtle"
              aria-label="Cambiar tema"
            >
              {isDark ? <Sun className="h-5 w-5" /> : <Moon className="h-5 w-5" />}
            </button>
          </div>
        </header>

        {/* Contenido principal con margen inferior para la bottom bar móvil */}
        <main className="mx-auto w-full max-w-7xl flex-1 px-3 py-4 pb-24 sm:px-6 lg:py-6 lg:pb-8">
          {children}
        </main>

        {/* Bottom Navigation Bar móvil (mobile-first) */}
        <nav className="fixed bottom-0 left-0 right-0 z-30 grid h-16 grid-cols-4 border-t border-surface-border bg-surface-card/95 backdrop-blur lg:hidden">
          {[
            { href: "/", label: "Vender", icon: Search, badge: itemsCount },
            { href: "/ventas", label: "Ventas", icon: ReceiptText, badge: 0 },
            { href: "/stock", label: "Stock", icon: Boxes, badge: 0 },
          ].map((tab) => {
            const Icon = tab.icon;
            const active = pathname === tab.href;
            return (
              <button
                key={tab.href}
                type="button"
                onClick={() => handleNavigate(tab.href)}
                className={`relative flex flex-col items-center justify-center gap-0.5 text-[11px] font-semibold ${
                  active ? "text-brand-primary" : "text-surface-muted"
                }`}
              >
                <Icon className="h-5 w-5" />
                <span>{tab.label}</span>
                {tab.badge > 0 && (
                  <span className="absolute right-4 top-1.5 flex h-4 min-w-4 items-center justify-center rounded-full bg-brand-success px-1 text-[10px] font-bold text-white">
                    {tab.badge}
                  </span>
                )}
              </button>
            );
          })}
          <button
            type="button"
            onClick={() => setDrawerOpen(true)}
            className="flex flex-col items-center justify-center gap-0.5 text-[11px] font-semibold text-surface-muted"
          >
            <Menu className="h-5 w-5" />
            <span>Más</span>
          </button>
        </nav>
      </div>

      {/* Confirmación al salir de Búsqueda con artículos en el carrito */}
      <Modal
        open={pendingRoute !== null}
        title="Carrito con productos"
        onClose={() => setPendingRoute(null)}
        maxWidthClass="max-w-md"
      >
        <p className="text-sm text-surface-fg">
          Hay <strong>{itemsCount}</strong> producto(s) en el carrito. Si salís de la pantalla de
          búsqueda, el carrito se vaciará.
        </p>
        <p className="mt-2 text-xs text-surface-muted">¿Desea salir de todos modos?</p>
        <div className="mt-5 flex justify-end gap-2">
          <button type="button" onClick={() => setPendingRoute(null)} className="btn-secondary">
            Quedarme
          </button>
          <button type="button" onClick={confirmLeaveWithCart} className="btn-danger">
            Salir y vaciar carrito
          </button>
        </div>
      </Modal>
    </div>
  );
}
