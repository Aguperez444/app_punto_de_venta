"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Boxes, CheckSquare, Search, Square } from "lucide-react";
import { api } from "@/lib/api";
import type { Product } from "@/lib/types";
import { useToast } from "@/components/AppProviders";
import { Modal } from "@/components/Modal";

export default function AddStockPage() {
  const { showToast } = useToast();

  const [search, setSearch] = useState("");
  const [alphabetical, setAlphabetical] = useState(false);
  const [products, setProducts] = useState<Product[]>([]);
  const [loading, setLoading] = useState(false);
  const [selectedIds, setSelectedIds] = useState<number[]>([]);

  const [modalOpen, setModalOpen] = useState(false);
  const [mode, setMode] = useState<"add" | "subtract" | "set">("add");
  const [quantity, setQuantity] = useState("1");
  const [submitting, setSubmitting] = useState(false);

  const loadProducts = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.listProducts({
        search: search.trim() || undefined,
        alphabetical,
        limit: 250,
      });
      setProducts(res.items);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Error al cargar productos", "error");
    } finally {
      setLoading(false);
    }
  }, [search, alphabetical, showToast]);

  useEffect(() => {
    const t = window.setTimeout(loadProducts, 220);
    return () => window.clearTimeout(t);
  }, [loadProducts]);

  const toggleSelect = (id: number) => {
    setSelectedIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  };

  const openForIds = (ids: number[]) => {
    setSelectedIds(ids);
    setMode("add");
    setQuantity("1");
    setModalOpen(true);
  };

  const handleConfirmStock = async (e: React.FormEvent) => {
    e.preventDefault();
    if (selectedIds.length === 0) return;
    const qty = parseInt(quantity, 10);
    if (Number.isNaN(qty)) {
      showToast("Ingrese una cantidad entera válida.", "error");
      return;
    }
    if ((mode === "add" || mode === "subtract") && qty <= 0) {
      showToast("La cantidad a sumar o restar debe ser mayor a 0.", "error");
      return;
    }

    setSubmitting(true);
    try {
      const res = await api.adjustStockBulk(selectedIds, mode, qty);
      showToast(res.message, "success");
      setModalOpen(false);
      setSelectedIds([]);
      loadProducts();
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Error al ajustar stock", "error");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-xl font-bold sm:text-2xl">Añadir / Ajustar Stock</h1>
          <p className="text-xs text-surface-muted sm:text-sm">
            Seleccioná uno o varios productos para sumar, restar o fijar el stock exacto (admite
            valores negativos).
          </p>
        </div>

        <button
          type="button"
          disabled={selectedIds.length === 0}
          onClick={() => openForIds(selectedIds)}
          className="btn-primary"
        >
          <Boxes className="h-4 w-4" />
          Ajustar stock ({selectedIds.length})
        </button>
      </div>

      <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-surface-muted" />
          <input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filtrar productos..."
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
          <p className="p-6 text-center text-sm text-surface-muted">Cargando catálogo...</p>
        ) : products.length === 0 ? (
          <p className="p-6 text-center text-sm text-surface-muted">Sin resultados.</p>
        ) : (
          <div className="divide-y divide-surface-border">
            {products.map((p) => {
              const checked = selectedIds.includes(p.id_producto);
              return (
                <div
                  key={p.id_producto}
                  className={`flex items-center justify-between gap-3 px-4 py-3 transition ${
                    checked ? "bg-brand-primary/10" : "hover:bg-surface-subtle"
                  }`}
                >
                  <button
                    type="button"
                    onClick={() => toggleSelect(p.id_producto)}
                    className="flex min-w-0 flex-1 items-center gap-3 text-left"
                  >
                    {checked ? (
                      <CheckSquare className="h-5 w-5 shrink-0 text-brand-primary" />
                    ) : (
                      <Square className="h-5 w-5 shrink-0 text-surface-muted" />
                    )}
                    <div className="min-w-0">
                      <p className="truncate text-sm font-bold">{p.nombre}</p>
                      <p className="truncate text-xs text-surface-muted">
                        Cód: {p.codigo}
                        {p.detalle ? ` · ${p.detalle}` : ""} · {p.precio_str}
                      </p>
                    </div>
                  </button>

                  <div className="flex shrink-0 items-center gap-2">
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-xs font-bold ${
                        p.stock <= 0
                          ? "bg-brand-danger/15 text-brand-danger"
                          : "bg-surface-subtle text-surface-fg"
                      }`}
                    >
                      Stock: {p.stock}
                    </span>
                    <button
                      type="button"
                      onClick={() => openForIds([p.id_producto])}
                      className="btn-secondary min-h-[34px] px-3 py-1 text-xs"
                    >
                      Ajustar
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      <Modal
        open={modalOpen}
        title={`Ajustar stock (${selectedIds.length} producto${selectedIds.length === 1 ? "" : "s"})`}
        onClose={() => setModalOpen(false)}
      >
        <form onSubmit={handleConfirmStock} className="space-y-4">
          <div className="grid grid-cols-3 gap-2">
            {(
              [
                { id: "add", label: "Sumar", cls: "bg-brand-success text-white" },
                { id: "subtract", label: "Restar", cls: "bg-brand-warning text-white" },
                { id: "set", label: "Fijar exacto", cls: "bg-brand-info text-white" },
              ] as const
            ).map((opt) => (
              <button
                key={opt.id}
                type="button"
                onClick={() => setMode(opt.id)}
                className={`rounded-lg border px-3 py-2.5 text-xs font-bold transition ${
                  mode === opt.id
                    ? `${opt.cls} border-transparent`
                    : "border-surface-border bg-surface-subtle text-surface-fg"
                }`}
              >
                {opt.label}
              </button>
            ))}
          </div>

          <div>
            <label className="mb-1.5 block text-sm font-semibold">
              {mode === "add"
                ? "Cantidad a sumar"
                : mode === "subtract"
                  ? "Cantidad a restar (permite resultado negativo)"
                  : "Nuevo stock exacto (permite negativo o 0)"}
            </label>
            <input
              type="number"
              autoFocus
              required
              value={quantity}
              onChange={(e) => setQuantity(e.target.value)}
              className="input-field text-lg font-bold"
            />
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setModalOpen(false)} className="btn-secondary">
              Cancelar
            </button>
            <button
              type="submit"
              disabled={submitting}
              className={
                mode === "add" ? "btn-success" : mode === "subtract" ? "btn-warning" : "btn-info"
              }
            >
              {submitting
                ? "Guardando..."
                : mode === "add"
                  ? "Sumar stock"
                  : mode === "subtract"
                    ? "Restar stock"
                    : "Fijar stock"}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
