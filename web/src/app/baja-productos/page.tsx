"use client";

import React, { useCallback, useEffect, useState } from "react";
import { ArchiveX, CheckSquare, RotateCcw, Search, Square } from "lucide-react";
import { api } from "@/lib/api";
import type { Product, StaleProduct } from "@/lib/types";
import { AdminGate } from "@/components/AdminGate";
import { useToast } from "@/components/AppProviders";

type StalePreset = "90" | "180" | "365" | "never";

function DeactivateProductsContent() {
  const { showToast } = useToast();

  // Pestaña activa en móvil (< xl); en xl+ se ven los dos paneles lado a lado
  const [mobileTab, setMobileTab] = useState<"catalog" | "stale">("stale");

  // Panel 1: Catálogo general
  const [search, setSearch] = useState("");
  const [includeInactive, setIncludeInactive] = useState(false);
  const [catalog, setCatalog] = useState<Product[]>([]);
  const [catalogSelected, setCatalogSelected] = useState<number[]>([]);
  const [loadingCatalog, setLoadingCatalog] = useState(false);

  // Panel 2: Recomendados para dar de baja
  const [stalePreset, setStalePreset] = useState<StalePreset>("180");
  const [excludeNeverSold, setExcludeNeverSold] = useState(false);
  const [staleItems, setStaleItems] = useState<StaleProduct[]>([]);
  const [staleSelected, setStaleSelected] = useState<number[]>([]);
  const [loadingStale, setLoadingStale] = useState(false);

  const loadCatalog = useCallback(async () => {
    setLoadingCatalog(true);
    try {
      const res = await api.listProducts({
        search: search.trim() || undefined,
        include_inactive: includeInactive,
        limit: 250,
      });
      setCatalog(res.items);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Error al cargar catálogo", "error");
    } finally {
      setLoadingCatalog(false);
    }
  }, [search, includeInactive, showToast]);

  const loadStale = useCallback(async () => {
    setLoadingStale(true);
    try {
      const onlyNever = stalePreset === "never";
      const days = onlyNever ? 180 : Number(stalePreset);
      const data = await api.listStaleProducts({
        inactive_days: days,
        only_never_sold: onlyNever,
        exclude_never_sold: onlyNever ? false : excludeNeverSold,
        min_age_days: 90,
        limit: 200,
      });
      setStaleItems(data);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Error al cargar recomendados", "error");
    } finally {
      setLoadingStale(false);
    }
  }, [stalePreset, excludeNeverSold, showToast]);

  useEffect(() => {
    const t = window.setTimeout(loadCatalog, 220);
    return () => window.clearTimeout(t);
  }, [loadCatalog]);

  useEffect(() => {
    loadStale();
  }, [loadStale]);

  const refreshBoth = () => {
    loadCatalog();
    loadStale();
  };

  const handleBulkDeactivate = async (ids: number[], clearFn: () => void) => {
    if (ids.length === 0) return;
    if (
      !window.confirm(
        `¿Dar de baja (archivar) ${ids.length} producto(s)?\nEl historial de ventas previas se mantendrá intacto.`
      )
    ) {
      return;
    }
    try {
      const res = await api.deactivateProductsBulk(ids);
      showToast(res.message, "success");
      clearFn();
      refreshBoth();
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Error al dar de baja", "error");
    }
  };

  const handleBulkRestore = async () => {
    if (catalogSelected.length === 0) return;
    try {
      const res = await api.restoreProductsBulk(catalogSelected);
      showToast(res.message, "success");
      setCatalogSelected([]);
      refreshBoth();
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Error al reactivar", "error");
    }
  };

  const toggleId = (list: number[], setList: React.Dispatch<React.SetStateAction<number[]>>, id: number) => {
    setList(list.includes(id) ? list.filter((x) => x !== id) : [...list, id]);
  };

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-bold sm:text-2xl">Dar de baja productos</h1>
        <p className="text-xs text-surface-muted sm:text-sm">
          Archivá productos obsoletos sin perder el historial de ventas. Las recomendaciones ignoran
          productos cargados en los últimos 90 días.
        </p>
      </div>

      {/* Selector de pestaña en móvil / tablet (< xl) */}
      <div className="grid grid-cols-2 gap-2 xl:hidden">
        <button
          type="button"
          onClick={() => setMobileTab("catalog")}
          className={`btn text-xs ${mobileTab === "catalog" ? "btn-primary" : "btn-secondary"}`}
        >
          Catálogo general ({catalog.length})
        </button>
        <button
          type="button"
          onClick={() => setMobileTab("stale")}
          className={`btn text-xs ${mobileTab === "stale" ? "btn-primary" : "btn-secondary"}`}
        >
          Recomendados ({staleItems.length})
        </button>
      </div>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        {/* Panel 1: Catálogo general */}
        <section
          className={`card flex flex-col overflow-hidden ${
            mobileTab === "catalog" ? "block" : "hidden xl:flex"
          }`}
        >
          <div className="space-y-3 border-b border-surface-border p-4">
            <h2 className="text-base font-bold">Catálogo general</h2>
            <div className="relative">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-surface-muted" />
              <input
                type="search"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Buscar en catálogo..."
                className="input-field pl-9"
              />
            </div>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-medium">
                <input
                  type="checkbox"
                  checked={includeInactive}
                  onChange={(e) => setIncludeInactive(e.target.checked)}
                  className="h-4 w-4 rounded accent-brand-primary"
                />
                Mostrar archivados
              </label>

              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  disabled={catalogSelected.length === 0}
                  onClick={() =>
                    handleBulkDeactivate(catalogSelected, () => setCatalogSelected([]))
                  }
                  className="btn-danger min-h-[36px] px-3 py-1 text-xs"
                >
                  <ArchiveX className="h-3.5 w-3.5" />
                  Baja ({catalogSelected.length})
                </button>
                <button
                  type="button"
                  disabled={catalogSelected.length === 0}
                  onClick={handleBulkRestore}
                  className="btn-success min-h-[36px] px-3 py-1 text-xs"
                >
                  <RotateCcw className="h-3.5 w-3.5" />
                  Reactivar
                </button>
              </div>
            </div>
          </div>

          <div className="max-h-[58vh] divide-y divide-surface-border overflow-y-auto">
            {loadingCatalog ? (
              <p className="p-6 text-center text-sm text-surface-muted">Cargando...</p>
            ) : catalog.length === 0 ? (
              <p className="p-6 text-center text-sm text-surface-muted">Sin resultados.</p>
            ) : (
              catalog.map((p) => {
                const checked = catalogSelected.includes(p.id_producto);
                return (
                  <button
                    key={p.id_producto}
                    type="button"
                    onClick={() => toggleId(catalogSelected, setCatalogSelected, p.id_producto)}
                    className={`flex w-full items-center justify-between gap-3 px-4 py-2.5 text-left ${
                      checked ? "bg-brand-primary/10" : "hover:bg-surface-subtle"
                    }`}
                  >
                    <div className="flex min-w-0 items-center gap-2.5">
                      {checked ? (
                        <CheckSquare className="h-4 w-4 shrink-0 text-brand-primary" />
                      ) : (
                        <Square className="h-4 w-4 shrink-0 text-surface-muted" />
                      )}
                      <div className="min-w-0">
                        <p className="truncate text-sm font-semibold">
                          {p.nombre}
                          {!p.activo && " [ARCHIVADO]"}
                        </p>
                        <p className="truncate text-xs text-surface-muted">
                          Cód: {p.codigo} · Stock: {p.stock}
                        </p>
                      </div>
                    </div>
                    <span className="shrink-0 text-xs font-bold">{p.precio_str}</span>
                  </button>
                );
              })
            )}
          </div>
        </section>

        {/* Panel 2: Recomendados para dar de baja */}
        <section
          className={`card flex flex-col overflow-hidden ${
            mobileTab === "stale" ? "block" : "hidden xl:flex"
          }`}
        >
          <div className="space-y-3 border-b border-surface-border p-4">
            <h2 className="text-base font-bold">Recomendados para dar de baja</h2>
            <div className="flex flex-col gap-2 sm:flex-row">
              <select
                value={stalePreset}
                onChange={(e) => {
                  const next = e.target.value as StalePreset;
                  setStalePreset(next);
                  if (next === "never") setExcludeNeverSold(false);
                }}
                className="input-field flex-1"
              >
                <option value="90">Sin ventas hace más de 90 días</option>
                <option value="180">Sin ventas hace más de 180 días</option>
                <option value="365">Sin ventas hace más de 1 año</option>
                <option value="never">Nunca vendidos</option>
              </select>

              <button
                type="button"
                disabled={staleSelected.length === 0}
                onClick={() => handleBulkDeactivate(staleSelected, () => setStaleSelected([]))}
                className="btn-warning min-h-[42px] px-3 text-xs"
              >
                <ArchiveX className="h-4 w-4" />
                Dar de baja ({staleSelected.length})
              </button>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-2">
              <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-medium">
                <input
                  type="checkbox"
                  checked={excludeNeverSold}
                  onChange={(e) => {
                    const checked = e.target.checked;
                    setExcludeNeverSold(checked);
                    if (checked && stalePreset === "never") setStalePreset("180");
                  }}
                  className="h-4 w-4 rounded accent-brand-primary"
                />
                Ocultar productos nunca vendidos
              </label>
              <span className="text-[11px] italic text-surface-muted">
                Ignora altas &lt; 90 días
              </span>
            </div>
          </div>

          <div className="max-h-[58vh] divide-y divide-surface-border overflow-y-auto">
            {loadingStale ? (
              <p className="p-6 text-center text-sm text-surface-muted">Consultando...</p>
            ) : staleItems.length === 0 ? (
              <p className="p-6 text-center text-sm text-surface-muted">
                No hay productos recomendados para este criterio.
              </p>
            ) : (
              staleItems.map((item) => {
                const checked = staleSelected.includes(item.id_producto);
                return (
                  <button
                    key={item.id_producto}
                    type="button"
                    onClick={() => toggleId(staleSelected, setStaleSelected, item.id_producto)}
                    className={`flex w-full items-center justify-between gap-3 px-4 py-2.5 text-left ${
                      checked ? "bg-brand-warning/15" : "hover:bg-surface-subtle"
                    }`}
                  >
                    <div className="flex min-w-0 items-center gap-2.5">
                      {checked ? (
                        <CheckSquare className="h-4 w-4 shrink-0 text-brand-warning" />
                      ) : (
                        <Square className="h-4 w-4 shrink-0 text-surface-muted" />
                      )}
                      <div className="min-w-0">
                        <p className="truncate text-sm font-semibold">{item.nombre}</p>
                        <p className="truncate text-xs text-surface-muted">
                          {item.ultima_venta_str} · Stock: {item.stock}
                        </p>
                      </div>
                    </div>
                    <span className="shrink-0 text-xs font-bold">{item.precio_str}</span>
                  </button>
                );
              })
            )}
          </div>
        </section>
      </div>
    </div>
  );
}

export default function DeactivateProductsPage() {
  return (
    <AdminGate sectionTitle="Dar de baja productos">
      <DeactivateProductsContent />
    </AdminGate>
  );
}
