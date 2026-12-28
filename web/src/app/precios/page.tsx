"use client";

import React, { useCallback, useEffect, useState } from "react";
import { BadgeDollarSign, CheckSquare, Search, Square } from "lucide-react";
import { api } from "@/lib/api";
import { formatARS, formatDateShort, toInputDateValue } from "@/lib/format";
import type { Product } from "@/lib/types";
import { AdminGate } from "@/components/AdminGate";
import { useToast } from "@/components/AppProviders";
import { Modal } from "@/components/Modal";

const PERCENT_PRESETS = [
  "0.5", "1", "1.5", "2", "3", "5", "7", "10", "15", "20", "25", "50", "-10", "-20", "custom",
];

type DateFilterMode = "all" | "30" | "60" | "90" | "180" | "only_null" | "custom_date";

function EditPricesContent() {
  const { showToast } = useToast();

  const [search, setSearch] = useState("");
  const [alphabetical, setAlphabetical] = useState(false);
  const [dateMode, setDateMode] = useState<DateFilterMode>("all");
  const [includeNull, setIncludeNull] = useState(true);
  const [customDate, setCustomDate] = useState(() => {
    const d = new Date();
    d.setDate(d.getDate() - 30);
    return toInputDateValue(d);
  });

  const [products, setProducts] = useState<Product[]>([]);
  const [totalFiltered, setTotalFiltered] = useState(0);
  const [loading, setLoading] = useState(false);
  const [selectedIds, setSelectedIds] = useState<number[]>([]);

  const [percentPreset, setPercentPreset] = useState("10");
  const [customPercent, setCustomPercent] = useState("");
  const [confirmBulkOpen, setConfirmBulkOpen] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  // Edición individual / seleccionados
  const [manualModalOpen, setManualModalOpen] = useState(false);
  const [manualPrice, setManualPrice] = useState("");
  const [manualPercent, setManualPercent] = useState("10");

  const effectivePercentStr = (
    percentPreset === "custom" ? customPercent : percentPreset
  )
    .trim()
    .replace(",", ".");
  const parsedPercent = Number(effectivePercentStr);
  const isPercentValid =
    effectivePercentStr !== "" && Number.isFinite(parsedPercent) && parsedPercent > -100;

  const buildDateFilterPayload = useCallback(() => {
    if (dateMode === "all") return {};
    if (dateMode === "only_null") return { only_null_price_date: true };
    if (dateMode === "custom_date") {
      if (!customDate) return {};
      return {
        price_updated_before: `${customDate}T00:00:00`,
        include_null_price_date: includeNull,
      };
    }
    const days = Number(dateMode);
    const cutoff = new Date();
    cutoff.setDate(cutoff.getDate() - days);
    return {
      price_updated_before: cutoff.toISOString().slice(0, 19),
      include_null_price_date: includeNull,
    };
  }, [dateMode, customDate, includeNull]);

  const loadProducts = useCallback(async () => {
    setLoading(true);
    try {
      const dateParams = buildDateFilterPayload();
      const res = await api.listProducts({
        search: search.trim() || undefined,
        alphabetical,
        ...dateParams,
        limit: 300,
      });
      setProducts(res.items);
      setTotalFiltered(res.total);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Error al cargar productos", "error");
    } finally {
      setLoading(false);
    }
  }, [search, alphabetical, buildDateFilterPayload, showToast]);

  useEffect(() => {
    const t = window.setTimeout(loadProducts, 220);
    return () => window.clearTimeout(t);
  }, [loadProducts]);

  const isAnyFilterActive = dateMode !== "all" || search.trim() !== "";

  const filterDescription = (() => {
    const parts: string[] = [];
    if (dateMode === "only_null") parts.push("Solo sin fecha registrada (legacy)");
    else if (dateMode === "custom_date")
      parts.push(`Anteriores al ${customDate}${includeNull ? " (incluye sin fecha)" : ""}`);
    else if (dateMode !== "all")
      parts.push(`Sin modificar hace > ${dateMode} días${includeNull ? " (incluye sin fecha)" : ""}`);
    if (search.trim()) parts.push(`búsqueda "${search.trim()}"`);
    return parts.length > 0 ? parts.join(" · ") : "Sin filtro (todos los productos activos)";
  })();

  const handleBulkConfirm = async () => {
    if (!isPercentValid) return;
    setSubmitting(true);
    try {
      const dateParams = buildDateFilterPayload();
      const res = await api.updatePricesBulk({
        apply_to_all: true,
        search: search.trim() || undefined,
        percent: effectivePercentStr,
        ...dateParams,
      });
      showToast(res.message, "success");
      setConfirmBulkOpen(false);
      setSelectedIds([]);
      loadProducts();
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Error al actualizar precios", "error");
    } finally {
      setSubmitting(false);
    }
  };

  const handleManualFixedPrice = async (e: React.FormEvent) => {
    e.preventDefault();
    if (selectedIds.length === 0 || !manualPrice.trim()) return;
    setSubmitting(true);
    try {
      const res = await api.updatePricesBulk({
        product_ids: selectedIds,
        new_price: manualPrice.trim(),
      });
      showToast(res.message, "success");
      setManualModalOpen(false);
      setSelectedIds([]);
      loadProducts();
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Precio inválido", "error");
    } finally {
      setSubmitting(false);
    }
  };

  const handleManualPercent = async () => {
    if (selectedIds.length === 0 || !manualPercent.trim()) return;
    setSubmitting(true);
    try {
      const res = await api.updatePricesBulk({
        product_ids: selectedIds,
        percent: manualPercent.trim().replace(",", "."),
      });
      showToast(res.message, "success");
      setManualModalOpen(false);
      setSelectedIds([]);
      loadProducts();
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Porcentaje inválido", "error");
    } finally {
      setSubmitting(false);
    }
  };

  const toggleSelect = (id: number) => {
    setSelectedIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  };

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-bold sm:text-2xl">Actualización de precios</h1>
        <p className="text-xs text-surface-muted sm:text-sm">
          Filtrá por fecha de última modificación de precio para aumentar solo los productos que
          corresponde, o dejá sin filtro para actualizar todo el catálogo.
        </p>
      </div>

      {/* Panel de filtro por fecha + aumento masivo */}
      <div className="card space-y-3 p-4">
        <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
          <div>
            <label className="mb-1 block text-xs font-bold uppercase text-surface-muted">
              Última modif. de precio
            </label>
            <select
              value={dateMode}
              onChange={(e) => setDateMode(e.target.value as DateFilterMode)}
              className="input-field"
            >
              <option value="all">Sin filtro (todos los productos)</option>
              <option value="30">Sin modificar hace &gt; 30 días</option>
              <option value="60">Sin modificar hace &gt; 60 días</option>
              <option value="90">Sin modificar hace &gt; 90 días</option>
              <option value="180">Sin modificar hace &gt; 180 días</option>
              <option value="only_null">Solo sin fecha registrada (legacy)</option>
              <option value="custom_date">Anteriores a fecha específica...</option>
            </select>
          </div>

          {dateMode === "custom_date" && (
            <div>
              <label className="mb-1 block text-xs font-bold uppercase text-surface-muted">
                Anteriores al día
              </label>
              <input
                type="date"
                value={customDate}
                onChange={(e) => setCustomDate(e.target.value)}
                className="input-field"
              />
            </div>
          )}

          {dateMode !== "all" && dateMode !== "only_null" && (
            <div className="flex items-end pb-2">
              <label className="inline-flex cursor-pointer items-center gap-2 text-sm font-medium">
                <input
                  type="checkbox"
                  checked={includeNull}
                  onChange={(e) => setIncludeNull(e.target.checked)}
                  className="h-4 w-4 rounded accent-brand-primary"
                />
                Incluir sin fecha (legacy)
              </label>
            </div>
          )}
        </div>

        <div className="flex flex-col gap-3 border-t border-surface-border pt-3 lg:flex-row lg:items-end lg:justify-between">
          <div className="flex flex-wrap items-end gap-2">
            <div>
              <label className="mb-1 block text-xs font-bold uppercase text-surface-muted">
                Porcentaje (%)
              </label>
              <select
                value={percentPreset}
                onChange={(e) => setPercentPreset(e.target.value)}
                className="input-field w-36"
              >
                {PERCENT_PRESETS.map((p) => (
                  <option key={p} value={p}>
                    {p === "custom" ? "Personalizado" : `${p}%`}
                  </option>
                ))}
              </select>
            </div>

            {percentPreset === "custom" && (
              <div>
                <label className="mb-1 block text-xs font-bold uppercase text-surface-muted">
                  Valor %
                </label>
                <input
                  type="text"
                  value={customPercent}
                  onChange={(e) => setCustomPercent(e.target.value)}
                  placeholder="Ej: 12,5"
                  className="input-field w-28"
                />
              </div>
            )}

            <p className="pb-2.5 text-xs italic text-surface-muted">
              {isPercentValid
                ? `Ej: $1.000,00 → ${formatARS(1000 * (1 + parsedPercent / 100))}`
                : "Ingrese un % > -100"}
            </p>
          </div>

          <div className="flex flex-wrap gap-2">
            {selectedIds.length > 0 && (
              <button
                type="button"
                onClick={() => {
                  setManualPrice("");
                  setManualModalOpen(true);
                }}
                className="btn-info"
              >
                Editar seleccionados ({selectedIds.length})
              </button>
            )}
            <button
              type="button"
              disabled={!isPercentValid || totalFiltered === 0}
              onClick={() => setConfirmBulkOpen(true)}
              className="btn-warning"
            >
              <BadgeDollarSign className="h-4 w-4" />
              {isAnyFilterActive
                ? `Aplicar ${effectivePercentStr || "..."}% a ${totalFiltered} filtrados`
                : `Aplicar ${effectivePercentStr || "..."}% a todos (${totalFiltered})`}
            </button>
          </div>
        </div>
      </div>

      {/* Búsqueda por texto + orden */}
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-surface-muted" />
          <input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filtrar por nombre, código o detalle..."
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

      {/* Listado responsive con columna Últ. modif. precio */}
      <div className="card overflow-hidden">
        <div className="border-b border-surface-border px-4 py-2 text-xs text-surface-muted">
          {loading ? "Cargando..." : `${totalFiltered} producto(s) coinciden con el filtro`}
        </div>

        {products.length > 0 && (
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
                        Cód: {p.codigo} · Últ. modif.:{" "}
                        <strong>{formatDateShort(p.fecha_modificacion_precio)}</strong>
                      </p>
                    </div>
                  </button>

                  <div className="flex shrink-0 items-center gap-2">
                    <span className="text-sm font-extrabold text-brand-primary">
                      {p.precio_str}
                    </span>
                    <button
                      type="button"
                      onClick={() => {
                        setSelectedIds([p.id_producto]);
                        setManualPrice(p.precio);
                        setManualModalOpen(true);
                      }}
                      className="btn-secondary min-h-[34px] px-3 py-1 text-xs"
                    >
                      Editar
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Modal confirmar bulk filtrado */}
      <Modal
        open={confirmBulkOpen}
        title="Confirmar actualización masiva"
        onClose={() => setConfirmBulkOpen(false)}
        maxWidthClass="max-w-md"
      >
        <p className="text-sm font-semibold">
          ¿Aplicar un <strong>{effectivePercentStr}%</strong> a{" "}
          {isAnyFilterActive
            ? `los ${totalFiltered} producto(s) filtrados`
            : `TODOS los productos activos (${totalFiltered})`}
          ?
        </p>
        <p className="mt-2 rounded-lg bg-surface-subtle p-3 text-xs text-surface-muted">
          <strong>Alcance:</strong> {filterDescription}
        </p>
        <div className="mt-5 flex justify-end gap-2">
          <button
            type="button"
            onClick={() => setConfirmBulkOpen(false)}
            className="btn-secondary"
          >
            Cancelar
          </button>
          <button
            type="button"
            disabled={submitting}
            onClick={handleBulkConfirm}
            className="btn-warning"
          >
            {submitting ? "Aplicando..." : "Confirmar"}
          </button>
        </div>
      </Modal>

      {/* Modal edición manual / porcentaje sobre seleccionados */}
      <Modal
        open={manualModalOpen}
        title={`Editar precio (${selectedIds.length} seleccionado${selectedIds.length === 1 ? "" : "s"})`}
        onClose={() => setManualModalOpen(false)}
        maxWidthClass="max-w-md"
      >
        <div className="space-y-5">
          <form onSubmit={handleManualFixedPrice} className="space-y-3">
            <label className="block text-sm font-semibold">Fijar precio exacto ($)</label>
            <div className="flex gap-2">
              <input
                type="text"
                inputMode="decimal"
                value={manualPrice}
                onChange={(e) => setManualPrice(e.target.value)}
                placeholder="Ej: 2450,00"
                className="input-field flex-1"
              />
              <button type="submit" disabled={submitting} className="btn-success">
                Guardar
              </button>
            </div>
          </form>

          <div className="border-t border-surface-border pt-4">
            <label className="mb-2 block text-sm font-semibold">
              O aplicar porcentaje a seleccionados (%)
            </label>
            <div className="flex gap-2">
              <input
                type="text"
                inputMode="decimal"
                value={manualPercent}
                onChange={(e) => setManualPercent(e.target.value)}
                placeholder="Ej: 15 o -10"
                className="input-field flex-1"
              />
              <button
                type="button"
                disabled={submitting}
                onClick={handleManualPercent}
                className="btn-warning"
              >
                Aplicar %
              </button>
            </div>
          </div>
        </div>
      </Modal>
    </div>
  );
}

export default function EditPricesPage() {
  return (
    <AdminGate sectionTitle="Actualización de precios">
      <EditPricesContent />
    </AdminGate>
  );
}
