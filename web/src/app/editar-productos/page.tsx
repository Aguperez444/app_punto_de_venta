"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Archive, Pencil, RotateCcw, Search } from "lucide-react";
import { api } from "@/lib/api";
import type { Product } from "@/lib/types";
import { AdminGate } from "@/components/AdminGate";
import { useToast } from "@/components/AppProviders";
import { Modal } from "@/components/Modal";

function EditProductsContent() {
  const { showToast } = useToast();

  const [search, setSearch] = useState("");
  const [alphabetical, setAlphabetical] = useState(false);
  const [includeInactive, setIncludeInactive] = useState(false);
  const [products, setProducts] = useState<Product[]>([]);
  const [loading, setLoading] = useState(false);

  const [editing, setEditing] = useState<Product | null>(null);
  const [form, setForm] = useState({
    nombre: "",
    codigo: "",
    precio: "",
    stock: "0",
    detalle: "",
    codigo_de_barras: "",
  });
  const [saving, setSaving] = useState(false);

  const loadProducts = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.listProducts({
        search: search.trim() || undefined,
        alphabetical,
        include_inactive: includeInactive,
        limit: 300,
      });
      setProducts(res.items);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Error al cargar productos", "error");
    } finally {
      setLoading(false);
    }
  }, [search, alphabetical, includeInactive, showToast]);

  useEffect(() => {
    const t = window.setTimeout(loadProducts, 220);
    return () => window.clearTimeout(t);
  }, [loadProducts]);

  const openEdit = (p: Product) => {
    setEditing(p);
    setForm({
      nombre: p.nombre,
      codigo: p.codigo,
      precio: p.precio,
      stock: String(p.stock),
      detalle: p.detalle || "",
      codigo_de_barras: p.codigo_de_barras || "",
    });
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editing) return;
    const stockVal = parseInt(form.stock, 10);
    if (Number.isNaN(stockVal)) {
      showToast("El stock debe ser un entero válido.", "error");
      return;
    }
    setSaving(true);
    try {
      await api.updateProduct(editing.id_producto, {
        nombre: form.nombre.trim(),
        codigo: form.codigo.trim(),
        precio: form.precio.trim(),
        stock: stockVal,
        detalle: form.detalle.trim(),
        codigo_de_barras: form.codigo_de_barras.trim(),
      });
      showToast("Producto actualizado correctamente.", "success");
      setEditing(null);
      loadProducts();
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Error al guardar cambios", "error");
    } finally {
      setSaving(false);
    }
  };

  const handleArchiveToggle = async (p: Product) => {
    try {
      if (p.activo) {
        if (!window.confirm(`¿Archivar "${p.nombre}"? El historial de ventas se mantiene intacto.`)) {
          return;
        }
        await api.deleteProduct(p.id_producto);
        showToast("Producto archivado correctamente.", "success");
      } else {
        await api.restoreProduct(p.id_producto);
        showToast("Producto reactivado correctamente.", "success");
      }
      setEditing(null);
      loadProducts();
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Error al cambiar estado", "error");
    }
  };

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-bold sm:text-2xl">Editar productos</h1>
        <p className="text-xs text-surface-muted sm:text-sm">
          Modificá datos del catálogo, archivá o reactivá productos preservando el historial de
          ventas.
        </p>
      </div>

      <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-surface-muted" />
          <input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Buscar producto..."
            className="input-field pl-9"
          />
        </div>
        <div className="flex flex-wrap gap-4">
          <label className="inline-flex cursor-pointer items-center gap-2 text-sm font-medium">
            <input
              type="checkbox"
              checked={alphabetical}
              onChange={(e) => setAlphabetical(e.target.checked)}
              className="h-4 w-4 rounded accent-brand-primary"
            />
            Alfabético
          </label>
          <label className="inline-flex cursor-pointer items-center gap-2 text-sm font-medium">
            <input
              type="checkbox"
              checked={includeInactive}
              onChange={(e) => setIncludeInactive(e.target.checked)}
              className="h-4 w-4 rounded accent-brand-primary"
            />
            Mostrar archivados
          </label>
        </div>
      </div>

      <div className="card overflow-hidden">
        {loading ? (
          <p className="p-6 text-center text-sm text-surface-muted">Cargando...</p>
        ) : products.length === 0 ? (
          <p className="p-6 text-center text-sm text-surface-muted">Sin resultados.</p>
        ) : (
          <div className="divide-y divide-surface-border">
            {products.map((p) => (
              <div
                key={p.id_producto}
                className={`flex items-center justify-between gap-3 px-4 py-3 ${
                  !p.activo ? "bg-surface-subtle/60 opacity-75" : "hover:bg-surface-subtle"
                }`}
              >
                <div className="min-w-0 flex-1">
                  <div className="flex items-center gap-2">
                    <p className="truncate text-sm font-bold">{p.nombre}</p>
                    {!p.activo && (
                      <span className="rounded bg-surface-border px-1.5 py-0.5 text-[10px] font-bold uppercase">
                        Archivado
                      </span>
                    )}
                  </div>
                  <p className="truncate text-xs text-surface-muted">
                    Cód: {p.codigo} · {p.precio_str} · Stock: {p.stock}
                    {p.detalle ? ` · ${p.detalle}` : ""}
                  </p>
                </div>

                <div className="flex shrink-0 items-center gap-1.5">
                  <button
                    type="button"
                    onClick={() => openEdit(p)}
                    className="btn-primary min-h-[34px] px-3 py-1 text-xs"
                  >
                    <Pencil className="h-3.5 w-3.5" />
                    Editar
                  </button>
                  <button
                    type="button"
                    onClick={() => handleArchiveToggle(p)}
                    className={`min-h-[34px] px-2.5 py-1 text-xs ${
                      p.activo ? "btn-danger" : "btn-success"
                    }`}
                    title={p.activo ? "Archivar" : "Reactivar"}
                  >
                    {p.activo ? (
                      <Archive className="h-3.5 w-3.5" />
                    ) : (
                      <RotateCcw className="h-3.5 w-3.5" />
                    )}
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      <Modal
        open={editing !== null}
        title={`Editar producto #${editing?.id_producto ?? ""}`}
        onClose={() => setEditing(null)}
      >
        {editing && (
          <form onSubmit={handleSave} className="space-y-3">
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div className="sm:col-span-2">
                <label className="mb-1 block text-xs font-bold uppercase text-surface-muted">
                  Nombre *
                </label>
                <input
                  type="text"
                  required
                  value={form.nombre}
                  onChange={(e) => setForm({ ...form, nombre: e.target.value })}
                  className="input-field"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-bold uppercase text-surface-muted">
                  Código *
                </label>
                <input
                  type="text"
                  required
                  value={form.codigo}
                  onChange={(e) => setForm({ ...form, codigo: e.target.value })}
                  className="input-field"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-bold uppercase text-surface-muted">
                  Precio *
                </label>
                <input
                  type="text"
                  required
                  value={form.precio}
                  onChange={(e) => setForm({ ...form, precio: e.target.value })}
                  className="input-field"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-bold uppercase text-surface-muted">
                  Stock *
                </label>
                <input
                  type="number"
                  required
                  value={form.stock}
                  onChange={(e) => setForm({ ...form, stock: e.target.value })}
                  className="input-field"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-bold uppercase text-surface-muted">
                  Código de barras
                </label>
                <input
                  type="text"
                  value={form.codigo_de_barras}
                  onChange={(e) => setForm({ ...form, codigo_de_barras: e.target.value })}
                  className="input-field"
                />
              </div>
              <div className="sm:col-span-2">
                <label className="mb-1 block text-xs font-bold uppercase text-surface-muted">
                  Detalle
                </label>
                <input
                  type="text"
                  value={form.detalle}
                  onChange={(e) => setForm({ ...form, detalle: e.target.value })}
                  className="input-field"
                />
              </div>
            </div>

            <div className="flex flex-col-reverse gap-2 pt-3 sm:flex-row sm:justify-between">
              <button
                type="button"
                onClick={() => handleArchiveToggle(editing)}
                className={editing.activo ? "btn-danger" : "btn-success"}
              >
                {editing.activo ? "Archivar producto" : "Reactivar producto"}
              </button>
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => setEditing(null)}
                  className="btn-secondary flex-1 sm:flex-none"
                >
                  Cancelar
                </button>
                <button
                  type="submit"
                  disabled={saving}
                  className="btn-success flex-1 sm:flex-none"
                >
                  {saving ? "Guardando..." : "Guardar"}
                </button>
              </div>
            </div>
          </form>
        )}
      </Modal>
    </div>
  );
}

export default function EditProductsPage() {
  return (
    <AdminGate sectionTitle="Editar productos">
      <EditProductsContent />
    </AdminGate>
  );
}
