"use client";

import React, { useCallback, useEffect, useState } from "react";
import { PlusCircle, Search } from "lucide-react";
import { api } from "@/lib/api";
import type { Product } from "@/lib/types";
import { useToast } from "@/components/AppProviders";
import { Modal } from "@/components/Modal";

export default function NoStockPage() {
  const { showToast } = useToast();

  const [search, setSearch] = useState("");
  const [alphabetical, setAlphabetical] = useState(false);
  const [products, setProducts] = useState<Product[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);

  const [restockTarget, setRestockTarget] = useState<Product | null>(null);
  const [restockQty, setRestockQty] = useState("10");
  const [submitting, setSubmitting] = useState(false);

  const loadNoStock = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.listProducts({
        search: search.trim() || undefined,
        only_no_stock: true,
        alphabetical,
        limit: 300,
      });
      setProducts(res.items);
      setTotal(res.total);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Error al cargar productos sin stock", "error");
    } finally {
      setLoading(false);
    }
  }, [search, alphabetical, showToast]);

  useEffect(() => {
    const t = window.setTimeout(loadNoStock, 220);
    return () => window.clearTimeout(t);
  }, [loadNoStock]);

  const handleQuickRestock = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!restockTarget) return;
    const qty = parseInt(restockQty, 10);
    if (Number.isNaN(qty) || qty <= 0) {
      showToast("Ingrese una cantidad positiva a sumar.", "error");
      return;
    }
    setSubmitting(true);
    try {
      const updated = await api.adjustStock(restockTarget.id_producto, "add", qty);
      showToast(`Stock de "${updated.nombre}" actualizado a ${updated.stock}.`, "success");
      setRestockTarget(null);
      loadNoStock();
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Error al reponer stock", "error");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-bold sm:text-2xl">Productos sin stock</h1>
        <p className="text-xs text-surface-muted sm:text-sm">
          Productos activos con stock 0 o negativo ({total} en total).
        </p>
      </div>

      <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-surface-muted" />
          <input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filtrar productos sin stock..."
            className="input-field pl-9"
          />
        </div>
        <label className="inline-flex cursor-pointer items-center gap-2 text-sm font-medium">
          <input
            type="checkbox"
            checked={alphabetical}
            onChange={(e) => setAlphabetical(e.target.checked)}
            className="h-4 w-4 rounded accent-brand-primary"
          />
          Orden alfabético
        </label>
      </div>

      <div className="card overflow-hidden">
        {loading ? (
          <p className="p-6 text-center text-sm text-surface-muted">Cargando...</p>
        ) : products.length === 0 ? (
          <p className="p-6 text-center text-sm text-surface-muted">
            ¡No hay productos sin stock para este filtro!
          </p>
        ) : (
          <div className="divide-y divide-surface-border">
            {products.map((p) => (
              <div
                key={p.id_producto}
                className="flex items-center justify-between gap-3 px-4 py-3 hover:bg-surface-subtle"
              >
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-bold">{p.nombre}</p>
                  <p className="truncate text-xs text-surface-muted">
                    Cód: {p.codigo}
                    {p.detalle ? ` · ${p.detalle}` : ""} · {p.precio_str}
                  </p>
                </div>
                <div className="flex shrink-0 items-center gap-2">
                  <span className="rounded-full bg-brand-danger/15 px-2.5 py-0.5 text-xs font-bold text-brand-danger">
                    Stock: {p.stock}
                  </span>
                  <button
                    type="button"
                    onClick={() => {
                      setRestockTarget(p);
                      setRestockQty(String(p.stock < 0 ? Math.abs(p.stock) + 5 : 10));
                    }}
                    className="btn-success min-h-[34px] px-3 py-1 text-xs"
                  >
                    <PlusCircle className="h-3.5 w-3.5" />
                    Reponer
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      <Modal
        open={restockTarget !== null}
        title={`Reponer stock: ${restockTarget?.nombre ?? ""}`}
        subtitle={restockTarget ? `Stock actual: ${restockTarget.stock}` : undefined}
        onClose={() => setRestockTarget(null)}
        maxWidthClass="max-w-md"
      >
        <form onSubmit={handleQuickRestock} className="space-y-4">
          <div>
            <label className="mb-1.5 block text-sm font-semibold">Unidades a sumar</label>
            <input
              type="number"
              min={1}
              autoFocus
              required
              value={restockQty}
              onChange={(e) => setRestockQty(e.target.value)}
              className="input-field text-lg font-bold"
            />
          </div>
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setRestockTarget(null)}
              className="btn-secondary"
            >
              Cancelar
            </button>
            <button type="submit" disabled={submitting} className="btn-success">
              {submitting ? "Guardando..." : "Sumar stock"}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
