"use client";

import React, { useCallback, useEffect, useState } from "react";
import { CheckSquare, Download, Flame, Percent, Square, TrendingDown } from "lucide-react";
import { api } from "@/lib/api";
import { downloadCsv } from "@/lib/format";
import type { ProductMovement } from "@/lib/types";
import { AdminGate } from "@/components/AdminGate";
import { useToast } from "@/components/AppProviders";

function ProductMovementContent() {
  const { showToast } = useToast();
  const [tab, setTab] = useState<"slow" | "fast">("slow");

  // Filtros poco movimiento
  const [slowDays, setSlowDays] = useState(90);
  const [slowMaxUnits, setSlowMaxUnits] = useState(2);
  const [onlyWithStock, setOnlyWithStock] = useState(true);
  const [excludeNeverSold, setExcludeNeverSold] = useState(false);
  const [slowItems, setSlowItems] = useState<ProductMovement[]>([]);
  const [slowSelected, setSlowSelected] = useState<number[]>([]);
  const [discountPct, setDiscountPct] = useState("15");

  // Filtros mucho movimiento
  const [fastDays, setFastDays] = useState(30);
  const [fastMinUnits, setFastMinUnits] = useState(1);
  const [fastItems, setFastItems] = useState<ProductMovement[]>([]);
  const [fastSelected, setFastSelected] = useState<number[]>([]);
  const [increasePct, setIncreasePct] = useState("10");

  const [loading, setLoading] = useState(false);

  const loadSlow = useCallback(async () => {
    setLoading(true);
    try {
      const data = await api.listSlowMovingProducts({
        days: slowDays,
        min_age_days: 90,
        only_with_stock: onlyWithStock,
        exclude_never_sold: excludeNeverSold,
        max_units: slowMaxUnits,
        limit: 150,
      });
      setSlowItems(data);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Error al cargar poco movimiento", "error");
    } finally {
      setLoading(false);
    }
  }, [slowDays, onlyWithStock, excludeNeverSold, slowMaxUnits, showToast]);

  const loadFast = useCallback(async () => {
    setLoading(true);
    try {
      const data = await api.listFastMovingProducts({
        days: fastDays,
        min_units: fastMinUnits,
        limit: 150,
      });
      setFastItems(data);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Error al cargar mucho movimiento", "error");
    } finally {
      setLoading(false);
    }
  }, [fastDays, fastMinUnits, showToast]);

  useEffect(() => {
    if (tab === "slow") loadSlow();
    else loadFast();
  }, [tab, loadSlow, loadFast]);

  const handleAdjustSelected = async (ids: number[], pct: string, isDiscount: boolean) => {
    if (ids.length === 0) return;
    const label = isDiscount ? `descuento del ${pct}%` : `aumento del ${pct}%`;
    if (!window.confirm(`¿Aplicar ${label} a ${ids.length} producto(s)?`)) return;
    try {
      const effective = isDiscount ? `-${pct}` : pct;
      const res = await api.updatePricesBulk({ product_ids: ids, percent: effective });
      showToast(res.message, "success");
      if (isDiscount) {
        setSlowSelected([]);
        loadSlow();
      } else {
        setFastSelected([]);
        loadFast();
      }
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Error al ajustar precios", "error");
    }
  };

  const handleExport = (items: ProductMovement[], name: string) => {
    if (items.length === 0) {
      showToast("No hay datos para exportar.", "info");
      return;
    }
    downloadCsv(
      name,
      [
        "ID",
        "Producto",
        "Código",
        "Precio",
        "Stock",
        "Unidades vendidas",
        "Ventas",
        "Ingresos",
        "Última venta",
        "Sugerencia",
      ],
      items.map((i) => [
        i.id_producto,
        i.nombre,
        i.codigo,
        i.precio_str,
        i.stock,
        i.unidades_vendidas,
        i.cantidad_ventas,
        i.ingresos_str,
        i.ultima_venta_str,
        i.sugerencia,
      ])
    );
    showToast("CSV exportado correctamente.", "success");
  };

  const toggle = (list: number[], setList: React.Dispatch<React.SetStateAction<number[]>>, id: number) => {
    setList(list.includes(id) ? list.filter((x) => x !== id) : [...list, id]);
  };

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-bold sm:text-2xl">Movimiento de productos</h1>
        <p className="text-xs text-surface-muted sm:text-sm">
          Detectá stock estancado para evaluar descuentos o productos de alta demanda para reponer
          stock y ajustar precios.
        </p>
      </div>

      {/* Pestañas */}
      <div className="grid grid-cols-2 gap-2 sm:max-w-lg">
        <button
          type="button"
          onClick={() => setTab("slow")}
          className={`btn text-xs sm:text-sm ${tab === "slow" ? "btn-primary" : "btn-secondary"}`}
        >
          <TrendingDown className="h-4 w-4" />
          Poco movimiento
        </button>
        <button
          type="button"
          onClick={() => setTab("fast")}
          className={`btn text-xs sm:text-sm ${tab === "fast" ? "btn-primary" : "btn-secondary"}`}
        >
          <Flame className="h-4 w-4" />
          Mucho movimiento
        </button>
      </div>

      {tab === "slow" ? (
        <div className="space-y-3">
          <div className="card space-y-3 p-4">
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <select
                value={slowDays}
                onChange={(e) => setSlowDays(Number(e.target.value))}
                className="input-field"
              >
                <option value={60}>Últimos 60 días</option>
                <option value={90}>Últimos 90 días</option>
                <option value={180}>Últimos 180 días</option>
                <option value={365}>Último año (365 días)</option>
              </select>

              <select
                value={slowMaxUnits}
                onChange={(e) => setSlowMaxUnits(Number(e.target.value))}
                className="input-field"
              >
                <option value={0}>0 (sin ventas)</option>
                <option value={2}>Hasta 2 unidades</option>
                <option value={5}>Hasta 5 unidades</option>
              </select>

              <label className="inline-flex cursor-pointer items-center gap-2 text-sm font-medium">
                <input
                  type="checkbox"
                  checked={onlyWithStock}
                  onChange={(e) => setOnlyWithStock(e.target.checked)}
                  className="h-4 w-4 rounded accent-brand-primary"
                />
                Solo con stock (&gt; 0)
              </label>

              <label className="inline-flex cursor-pointer items-center gap-2 text-sm font-medium">
                <input
                  type="checkbox"
                  checked={excludeNeverSold}
                  onChange={(e) => setExcludeNeverSold(e.target.checked)}
                  className="h-4 w-4 rounded accent-brand-primary"
                />
                Ocultar nunca vendidos
              </label>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-2 border-t border-surface-border pt-3">
              <div className="flex flex-wrap items-center gap-2">
                <select
                  value={discountPct}
                  onChange={(e) => setDiscountPct(e.target.value)}
                  className="input-field w-24"
                >
                  {["5", "10", "15", "20", "25", "30", "50"].map((p) => (
                    <option key={p} value={p}>
                      -{p}%
                    </option>
                  ))}
                </select>
                <button
                  type="button"
                  disabled={slowSelected.length === 0}
                  onClick={() => handleAdjustSelected(slowSelected, discountPct, true)}
                  className="btn-warning text-xs"
                >
                  <Percent className="h-4 w-4" />
                  Aplicar descuento ({slowSelected.length})
                </button>
              </div>
              <button
                type="button"
                onClick={() => handleExport(slowItems, "productos_poco_movimiento.csv")}
                className="btn-secondary text-xs"
              >
                <Download className="h-4 w-4" />
                Exportar CSV
              </button>
            </div>
          </div>

          <div className="card overflow-hidden">
            <div className="border-b border-surface-border px-4 py-2 text-xs text-surface-muted">
              {loading
                ? "Consultando..."
                : `${slowItems.length} producto(s) · Ignora altas de los últimos 90 días`}
            </div>
            <div className="divide-y divide-surface-border">
              {slowItems.map((item) => {
                const checked = slowSelected.includes(item.id_producto);
                return (
                  <button
                    key={item.id_producto}
                    type="button"
                    onClick={() => toggle(slowSelected, setSlowSelected, item.id_producto)}
                    className={`flex w-full flex-col gap-1.5 px-4 py-3 text-left sm:flex-row sm:items-center sm:justify-between ${
                      checked ? "bg-brand-warning/15" : "hover:bg-surface-subtle"
                    }`}
                  >
                    <div className="flex min-w-0 items-start gap-2.5">
                      {checked ? (
                        <CheckSquare className="mt-0.5 h-4 w-4 shrink-0 text-brand-warning" />
                      ) : (
                        <Square className="mt-0.5 h-4 w-4 shrink-0 text-surface-muted" />
                      )}
                      <div className="min-w-0">
                        <p className="truncate text-sm font-bold">{item.nombre}</p>
                        <p className="text-xs text-surface-muted">
                          Cód: {item.codigo} · Stock: <strong>{item.stock}</strong> · Vendidas:{" "}
                          {item.unidades_vendidas} · {item.ultima_venta_str}
                        </p>
                        <p className="mt-0.5 text-xs font-medium text-brand-warning">
                          {item.sugerencia}
                        </p>
                      </div>
                    </div>
                    <span className="shrink-0 pl-6 text-sm font-extrabold sm:pl-0">
                      {item.precio_str}
                    </span>
                  </button>
                );
              })}
            </div>
          </div>
        </div>
      ) : (
        <div className="space-y-3">
          <div className="card space-y-3 p-4">
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <select
                value={fastDays}
                onChange={(e) => setFastDays(Number(e.target.value))}
                className="input-field"
              >
                <option value={7}>Últimos 7 días</option>
                <option value={30}>Últimos 30 días</option>
                <option value={60}>Últimos 60 días</option>
                <option value={90}>Últimos 90 días</option>
                <option value={365}>Último año (365 días)</option>
              </select>

              <select
                value={fastMinUnits}
                onChange={(e) => setFastMinUnits(Number(e.target.value))}
                className="input-field"
              >
                <option value={1}>Mínimo 1 unidad</option>
                <option value={5}>Mínimo 5 unidades</option>
                <option value={10}>Mínimo 10 unidades</option>
                <option value={20}>Mínimo 20 unidades</option>
              </select>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-2 border-t border-surface-border pt-3">
              <div className="flex flex-wrap items-center gap-2">
                <select
                  value={increasePct}
                  onChange={(e) => setIncreasePct(e.target.value)}
                  className="input-field w-24"
                >
                  {["5", "10", "15", "20", "25", "30"].map((p) => (
                    <option key={p} value={p}>
                      +{p}%
                    </option>
                  ))}
                </select>
                <button
                  type="button"
                  disabled={fastSelected.length === 0}
                  onClick={() => handleAdjustSelected(fastSelected, increasePct, false)}
                  className="btn-success text-xs"
                >
                  <Percent className="h-4 w-4" />
                  Aplicar aumento ({fastSelected.length})
                </button>
              </div>
              <button
                type="button"
                onClick={() => handleExport(fastItems, "productos_mucho_movimiento.csv")}
                className="btn-secondary text-xs"
              >
                <Download className="h-4 w-4" />
                Exportar CSV
              </button>
            </div>
          </div>

          <div className="card overflow-hidden">
            <div className="border-b border-surface-border px-4 py-2 text-xs text-surface-muted">
              {loading ? "Consultando..." : `${fastItems.length} producto(s) con mayor rotación`}
            </div>
            <div className="divide-y divide-surface-border">
              {fastItems.map((item) => {
                const checked = fastSelected.includes(item.id_producto);
                const critical = item.stock <= 0;
                return (
                  <button
                    key={item.id_producto}
                    type="button"
                    onClick={() => toggle(fastSelected, setFastSelected, item.id_producto)}
                    className={`flex w-full flex-col gap-1.5 px-4 py-3 text-left sm:flex-row sm:items-center sm:justify-between ${
                      checked
                        ? "bg-brand-success/15"
                        : critical
                          ? "bg-brand-danger/10"
                          : "hover:bg-surface-subtle"
                    }`}
                  >
                    <div className="flex min-w-0 items-start gap-2.5">
                      {checked ? (
                        <CheckSquare className="mt-0.5 h-4 w-4 shrink-0 text-brand-success" />
                      ) : (
                        <Square className="mt-0.5 h-4 w-4 shrink-0 text-surface-muted" />
                      )}
                      <div className="min-w-0">
                        <p className="truncate text-sm font-bold">{item.nombre}</p>
                        <p className="text-xs text-surface-muted">
                          Vendidas: <strong>{item.unidades_vendidas} u.</strong> · Ingresos:{" "}
                          <strong>{item.ingresos_str}</strong> · Stock:{" "}
                          <strong className={critical ? "text-brand-danger" : ""}>
                            {item.stock}
                          </strong>
                        </p>
                        <p
                          className={`mt-0.5 text-xs font-medium ${
                            critical ? "text-brand-danger" : "text-brand-info"
                          }`}
                        >
                          {item.sugerencia}
                        </p>
                      </div>
                    </div>
                    <span className="shrink-0 pl-6 text-sm font-extrabold sm:pl-0">
                      {item.precio_str}
                    </span>
                  </button>
                );
              })}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default function ProductMovementPage() {
  return (
    <AdminGate sectionTitle="Movimiento de productos">
      <ProductMovementContent />
    </AdminGate>
  );
}
