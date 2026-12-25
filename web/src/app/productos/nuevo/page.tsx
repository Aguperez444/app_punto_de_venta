"use client";

import React, { useRef, useState } from "react";
import { PackagePlus } from "lucide-react";
import { api } from "@/lib/api";
import { useToast } from "@/components/AppProviders";

export default function AddProductPage() {
  const { showToast } = useToast();
  const nombreRef = useRef<HTMLInputElement | null>(null);

  const [nombre, setNombre] = useState("");
  const [codigo, setCodigo] = useState("");
  const [precio, setPrecio] = useState("");
  const [stock, setStock] = useState("0");
  const [detalle, setDetalle] = useState("");
  const [codigoDeBarras, setCodigoDeBarras] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!nombre.trim() || !codigo.trim() || !precio.trim()) {
      showToast("Nombre, código y precio son obligatorios.", "error");
      return;
    }
    const parsedStock = parseInt(stock, 10);
    if (Number.isNaN(parsedStock)) {
      showToast("El stock debe ser un número entero (puede ser negativo o 0).", "error");
      return;
    }

    setSubmitting(true);
    try {
      const created = await api.createProduct({
        nombre: nombre.trim(),
        codigo: codigo.trim(),
        precio: precio.trim(),
        detalle: detalle.trim(),
        codigo_de_barras: codigoDeBarras.trim(),
        stock: parsedStock,
      });
      showToast(`Producto "${created.nombre}" guardado (ID #${created.id_producto}).`, "success");
      setNombre("");
      setCodigo("");
      setPrecio("");
      setStock("0");
      setDetalle("");
      setCodigoDeBarras("");
      nombreRef.current?.focus();
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Error al guardar producto", "error");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-2xl space-y-4">
      <div>
        <h1 className="text-xl font-bold sm:text-2xl">Añadir nuevos productos</h1>
        <p className="text-xs text-surface-muted sm:text-sm">
          Presioná Enter en cualquier campo para guardar. La fecha de creación y última modificación
          de precio se registran automáticamente.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="card space-y-4 p-4 sm:p-6">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div className="sm:col-span-2">
            <label className="mb-1.5 block text-sm font-semibold">Nombre *</label>
            <input
              ref={nombreRef}
              type="text"
              required
              autoFocus
              value={nombre}
              onChange={(e) => setNombre(e.target.value)}
              placeholder="Ej: Ibuprofeno 400mg"
              className="input-field"
            />
          </div>

          <div>
            <label className="mb-1.5 block text-sm font-semibold">Código *</label>
            <input
              type="text"
              required
              value={codigo}
              onChange={(e) => setCodigo(e.target.value)}
              placeholder="Ej: IBU400"
              className="input-field"
            />
          </div>

          <div>
            <label className="mb-1.5 block text-sm font-semibold">Precio *</label>
            <input
              type="text"
              required
              inputMode="decimal"
              value={precio}
              onChange={(e) => setPrecio(e.target.value)}
              placeholder="Ej: 1500,50"
              className="input-field"
            />
          </div>

          <div>
            <label className="mb-1.5 block text-sm font-semibold">Stock inicial *</label>
            <input
              type="number"
              required
              value={stock}
              onChange={(e) => setStock(e.target.value)}
              className="input-field"
            />
          </div>

          <div>
            <label className="mb-1.5 block text-sm font-semibold">Código de barras</label>
            <input
              type="text"
              value={codigoDeBarras}
              onChange={(e) => setCodigoDeBarras(e.target.value)}
              placeholder="Opcional"
              className="input-field"
            />
          </div>

          <div className="sm:col-span-2">
            <label className="mb-1.5 block text-sm font-semibold">Detalle / Presentación</label>
            <input
              type="text"
              value={detalle}
              onChange={(e) => setDetalle(e.target.value)}
              placeholder="Ej: Caja x 10 comprimidos (opcional)"
              className="input-field"
            />
          </div>
        </div>

        <div className="flex flex-col-reverse gap-2 pt-2 sm:flex-row sm:justify-end">
          <button
            type="button"
            onClick={() => {
              setNombre("");
              setCodigo("");
              setPrecio("");
              setStock("0");
              setDetalle("");
              setCodigoDeBarras("");
              nombreRef.current?.focus();
            }}
            className="btn-secondary"
          >
            Limpiar
          </button>
          <button type="submit" disabled={submitting} className="btn-success">
            <PackagePlus className="h-4 w-4" />
            {submitting ? "Guardando..." : "Guardar producto"}
          </button>
        </div>
      </form>
    </div>
  );
}
