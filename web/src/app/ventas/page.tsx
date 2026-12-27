"use client";

import React, { useCallback, useEffect, useState } from "react";
import { ChevronLeft, ChevronRight, Download, Eye } from "lucide-react";
import { api } from "@/lib/api";
import {
  downloadCsv,
  formatARS,
  parseDecimal,
  toInputDateValue,
  toInputMonthValue,
} from "@/lib/format";
import type { SaleDetail, SaleSummary } from "@/lib/types";
import { useToast } from "@/components/AppProviders";
import { Modal } from "@/components/Modal";

export default function SalesListPage() {
  const { showToast } = useToast();

  const [mode, setMode] = useState<"day" | "month">("day");
  const [selectedDate, setSelectedDate] = useState<Date>(() => new Date());
  const [sales, setSales] = useState<SaleSummary[]>([]);
  const [loading, setLoading] = useState(false);
  const [detail, setDetail] = useState<SaleDetail | null>(null);
  const [loadingDetail, setLoadingDetail] = useState(false);

  const loadSales = useCallback(async () => {
    setLoading(true);
    try {
      const data =
        mode === "day"
          ? await api.listSalesByDay(toInputDateValue(selectedDate))
          : await api.listSalesByMonth(selectedDate.getFullYear(), selectedDate.getMonth() + 1);
      setSales(data);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Error al cargar ventas", "error");
    } finally {
      setLoading(false);
    }
  }, [mode, selectedDate, showToast]);

  useEffect(() => {
    loadSales();
  }, [loadSales]);

  const shiftPeriod = useCallback(
    (delta: number) => {
      setSelectedDate((prev) => {
        const next = new Date(prev);
        if (mode === "day") {
          next.setDate(next.getDate() + delta);
        } else {
          next.setDate(1);
          next.setMonth(next.getMonth() + delta);
        }
        return next;
      });
    },
    [mode]
  );

  // Flechas izquierda / derecha para navegar día o mes (igual que Tkinter)
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement | null)?.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || detail) return;
      if (e.key === "ArrowLeft") {
        e.preventDefault();
        shiftPeriod(-1);
      } else if (e.key === "ArrowRight") {
        e.preventDefault();
        shiftPeriod(1);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [shiftPeriod, detail]);

  const totalAmount = sales.reduce((acc, s) => acc + parseDecimal(s.total), 0);

  const openDetail = async (ventaId: number) => {
    setLoadingDetail(true);
    try {
      const res = await api.getSaleDetail(ventaId);
      setDetail(res);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Error al obtener detalle", "error");
    } finally {
      setLoadingDetail(false);
    }
  };

  const handleExportCsv = () => {
    if (sales.length === 0) {
      showToast("No hay ventas en este período para exportar.", "info");
      return;
    }
    const suffix =
      mode === "day" ? toInputDateValue(selectedDate) : toInputMonthValue(selectedDate);
    downloadCsv(
      `ventas_${suffix}.csv`,
      ["ID Venta", "Fecha", "Hora", "Productos", "Unidades", "Total"],
      sales.map((s) => [
        s.venta_id,
        s.fecha_str,
        s.hora_str,
        s.resumen_productos,
        s.cantidad_total,
        s.total_str,
      ])
    );
    showToast("CSV exportado correctamente.", "success");
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-xl font-bold sm:text-2xl">Listado de ventas</h1>
          <p className="text-xs text-surface-muted sm:text-sm">
            Usá los botones o las flechas ← / → para cambiar de {mode === "day" ? "día" : "mes"}.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <div className="inline-flex rounded-lg border border-surface-border bg-surface-card p-1">
            <button
              type="button"
              onClick={() => setMode("day")}
              className={`rounded-md px-3 py-1.5 text-xs font-bold transition ${
                mode === "day" ? "bg-brand-primary text-white" : "text-surface-muted"
              }`}
            >
              Por día
            </button>
            <button
              type="button"
              onClick={() => setMode("month")}
              className={`rounded-md px-3 py-1.5 text-xs font-bold transition ${
                mode === "month" ? "bg-brand-primary text-white" : "text-surface-muted"
              }`}
            >
              Por mes
            </button>
          </div>

          <button type="button" onClick={handleExportCsv} className="btn-secondary">
            <Download className="h-4 w-4" />
            Exportar CSV
          </button>
        </div>
      </div>

      {/* Controles de fecha: Día/Mes anterior y siguiente */}
      <div className="card flex flex-col items-stretch justify-between gap-3 p-3 sm:flex-row sm:items-center">
        <button type="button" onClick={() => shiftPeriod(-1)} className="btn-info">
          <ChevronLeft className="h-4 w-4" />
          {mode === "day" ? "Día anterior" : "Mes anterior"}
        </button>

        <div className="flex items-center justify-center gap-2">
          {mode === "day" ? (
            <input
              type="date"
              value={toInputDateValue(selectedDate)}
              onChange={(e) => {
                if (!e.target.value) return;
                const [y, m, d] = e.target.value.split("-").map(Number);
                setSelectedDate(new Date(y, m - 1, d));
              }}
              className="input-field w-auto text-center font-semibold"
            />
          ) : (
            <input
              type="month"
              value={toInputMonthValue(selectedDate)}
              onChange={(e) => {
                if (!e.target.value) return;
                const [y, m] = e.target.value.split("-").map(Number);
                setSelectedDate(new Date(y, m - 1, 1));
              }}
              className="input-field w-auto text-center font-semibold"
            />
          )}
          <button
            type="button"
            onClick={() => setSelectedDate(new Date())}
            className="btn-secondary px-3 text-xs"
          >
            Hoy
          </button>
        </div>

        <button type="button" onClick={() => shiftPeriod(1)} className="btn-info">
          {mode === "day" ? "Día siguiente" : "Mes siguiente"}
          <ChevronRight className="h-4 w-4" />
        </button>
      </div>

      {/* Resumen de totales */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
        <div className="card p-4">
          <p className="text-xs text-surface-muted">
            {mode === "day" ? "Total del día" : "Total del mes"}
          </p>
          <p className="mt-1 text-xl font-extrabold text-brand-success sm:text-2xl">
            {formatARS(totalAmount)}
          </p>
        </div>
        <div className="card p-4">
          <p className="text-xs text-surface-muted">Ventas registradas</p>
          <p className="mt-1 text-xl font-extrabold sm:text-2xl">{sales.length}</p>
        </div>
        <div className="card col-span-2 p-4 sm:col-span-1">
          <p className="text-xs text-surface-muted">Unidades vendidas</p>
          <p className="mt-1 text-xl font-extrabold sm:text-2xl">
            {sales.reduce((acc, s) => acc + s.cantidad_total, 0)}
          </p>
        </div>
      </div>

      {/* Listado responsive */}
      <div className="card overflow-hidden">
        {loading ? (
          <p className="p-6 text-center text-sm text-surface-muted">Cargando ventas...</p>
        ) : sales.length === 0 ? (
          <p className="p-6 text-center text-sm text-surface-muted">
            No se registraron ventas para este período.
          </p>
        ) : (
          <>
            {/* Mobile cards */}
            <div className="divide-y divide-surface-border md:hidden">
              {sales.map((s) => (
                <button
                  key={s.venta_id}
                  type="button"
                  onClick={() => openDetail(s.venta_id)}
                  className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left hover:bg-surface-subtle"
                >
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-bold">{s.resumen_productos}</p>
                    <p className="text-xs text-surface-muted">
                      #{s.venta_id} · {s.fecha_str} {s.hora_str} · {s.cantidad_total} u.
                    </p>
                  </div>
                  <div className="shrink-0 text-right">
                    <p className="text-sm font-bold text-brand-success">{s.total_str}</p>
                    <span className="text-[11px] font-medium text-brand-info">Ver detalle</span>
                  </div>
                </button>
              ))}
            </div>

            {/* Desktop table */}
            <div className="hidden overflow-x-auto md:block">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-surface-border bg-surface-subtle text-xs uppercase text-surface-muted">
                  <tr>
                    <th className="px-4 py-2.5">Venta</th>
                    <th className="px-3 py-2.5">Productos</th>
                    <th className="px-3 py-2.5 text-center">Unidades</th>
                    <th className="px-3 py-2.5 text-center">Fecha y hora</th>
                    <th className="px-3 py-2.5 text-right">Total</th>
                    <th className="px-3 py-2.5 text-right">Detalle</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-surface-border">
                  {sales.map((s) => (
                    <tr
                      key={s.venta_id}
                      onClick={() => openDetail(s.venta_id)}
                      className="cursor-pointer hover:bg-surface-subtle"
                    >
                      <td className="px-4 py-2.5 font-mono text-xs font-bold">#{s.venta_id}</td>
                      <td className="px-3 py-2.5 font-medium">{s.resumen_productos}</td>
                      <td className="px-3 py-2.5 text-center">{s.cantidad_total}</td>
                      <td className="px-3 py-2.5 text-center text-xs text-surface-muted">
                        {s.fecha_str} {s.hora_str}
                      </td>
                      <td className="px-3 py-2.5 text-right font-bold text-brand-success">
                        {s.total_str}
                      </td>
                      <td className="px-3 py-2.5 text-right">
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            openDetail(s.venta_id);
                          }}
                          className="btn-info min-h-[32px] px-3 py-1 text-xs"
                        >
                          <Eye className="h-3.5 w-3.5" />
                          Ver
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </div>

      {/* Modal detalle de venta */}
      <Modal
        open={detail !== null || loadingDetail}
        title={detail ? `Detalle de Venta #${detail.venta_id}` : "Cargando detalle..."}
        subtitle={detail ? `Fecha: ${detail.fecha_str} · Hora: ${detail.hora_str}` : undefined}
        onClose={() => setDetail(null)}
        maxWidthClass="max-w-2xl"
      >
        {detail && (
          <div className="space-y-4">
            <div className="overflow-x-auto rounded-xl border border-surface-border">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-surface-border bg-surface-subtle text-xs uppercase text-surface-muted">
                  <tr>
                    <th className="px-3 py-2">Producto</th>
                    <th className="px-2 py-2 text-center">Cant.</th>
                    <th className="px-2 py-2 text-right">Precio unit.</th>
                    <th className="px-3 py-2 text-right">Subtotal</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-surface-border">
                  {detail.items.map((item, idx) => (
                    <tr key={`${item.producto_id}-${idx}`}>
                      <td className="px-3 py-2">
                        <p className="font-semibold">{item.producto_nombre}</p>
                        <p className="text-xs text-surface-muted">{item.producto_codigo}</p>
                      </td>
                      <td className="px-2 py-2 text-center font-semibold">{item.cantidad}</td>
                      <td className="px-2 py-2 text-right text-surface-muted">
                        {item.precio_unitario_str}
                      </td>
                      <td className="px-3 py-2 text-right font-bold">{item.subtotal_str}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="flex items-center justify-between rounded-xl bg-surface-subtle px-4 py-3">
              <span className="text-sm font-semibold">Total de la venta</span>
              <span className="text-xl font-extrabold text-brand-success">{detail.total_str}</span>
            </div>

            <div className="flex justify-end">
              <button type="button" onClick={() => setDetail(null)} className="btn-secondary">
                Cerrar
              </button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}
