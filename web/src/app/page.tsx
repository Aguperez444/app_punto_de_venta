"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  Minus,
  Plus,
  Search,
  ShoppingCart,
  Trash2,
  X,
} from "lucide-react";
import { api } from "@/lib/api";
import { formatARS, parseDecimal } from "@/lib/format";
import type { Product } from "@/lib/types";
import { useCart, useToast } from "@/components/AppProviders";
import { Modal } from "@/components/Modal";

export default function PosSearchPage() {
  const { showToast } = useToast();
  const cart = useCart();

  const [search, setSearch] = useState("");
  const [alphabetical, setAlphabetical] = useState(false);
  const [products, setProducts] = useState<Product[]>([]);
  const [loading, setLoading] = useState(false);
  const [selectedProduct, setSelectedProduct] = useState<Product | null>(null);
  const [quantity, setQuantity] = useState("1");
  const [submittingSale, setSubmittingSale] = useState(false);
  const [checkoutOpen, setCheckoutOpen] = useState(false);

  const searchInputRef = useRef<HTMLInputElement | null>(null);
  const qtyInputRef = useRef<HTMLInputElement | null>(null);

  const fetchProducts = useCallback(async (term: string, alpha: boolean) => {
    const trimmed = term.trim();
    if (!trimmed) {
      setProducts([]);
      return;
    }
    setLoading(true);
    try {
      const res = await api.listProducts({
        search: trimmed,
        alphabetical: alpha,
        limit: 200,
      });
      setProducts(res.items);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Error al buscar productos", "error");
    } finally {
      setLoading(false);
    }
  }, [showToast]);

  // Búsqueda con debounce de 220ms
  useEffect(() => {
    const timer = window.setTimeout(() => {
      fetchProducts(search, alphabetical);
    }, 220);
    return () => window.clearTimeout(timer);
  }, [search, alphabetical, fetchProducts]);

  // Atajo F2 para abrir checkout del carrito
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "F2" && cart.hasItems) {
        e.preventDefault();
        setCheckoutOpen(true);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [cart.hasItems]);

  const openSaleModal = (product: Product) => {
    setSelectedProduct(product);
    setQuantity("1");
    window.setTimeout(() => {
      qtyInputRef.current?.focus();
      qtyInputRef.current?.select();
    }, 40);
  };

  const handleSearchKeyDown = async (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key !== "Enter") return;
    const trimmed = search.trim();
    if (!trimmed) return;
    e.preventDefault();
    try {
      const byBarcode = await api.getProductByBarcode(trimmed);
      openSaleModal(byBarcode);
      return;
    } catch {
      // Si no coincide por código de barras exacto, abre el primer resultado si hay uno solo
      if (products.length === 1) {
        openSaleModal(products[0]);
      }
    }
  };

  const parsedQty = Math.max(0, parseInt(quantity, 10) || 0);
  const resultingStock = selectedProduct ? selectedProduct.stock - parsedQty : 0;

  const handleDirectSale = async () => {
    if (!selectedProduct) return;
    if (parsedQty <= 0) {
      showToast("La cantidad debe ser un entero mayor a 0.", "error");
      return;
    }
    setSubmittingSale(true);
    try {
      const res = await api.registerSale([
        { product_id: selectedProduct.id_producto, amount: parsedQty },
      ]);
      showToast(`Venta #${res.venta_id} registrada correctamente.`, "success");
      setSelectedProduct(null);
      fetchProducts(search, alphabetical);
      searchInputRef.current?.focus();
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Error al registrar venta", "error");
    } finally {
      setSubmittingSale(false);
    }
  };

  const handleAddToCart = () => {
    if (!selectedProduct) return;
    if (parsedQty <= 0) {
      showToast("La cantidad debe ser un entero mayor a 0.", "error");
      return;
    }
    cart.addItem(selectedProduct, parsedQty);
    showToast(`Añadido al carrito: ${selectedProduct.nombre} × ${parsedQty}`, "info");
    setSelectedProduct(null);
    setSearch("");
    setProducts([]);
    searchInputRef.current?.focus();
  };

  const handleModalFormSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    // Regla dual inteligente: vacío -> venta rápida; con ítems -> añadir al carrito
    if (cart.hasItems) {
      handleAddToCart();
    } else {
      handleDirectSale();
    }
  };

  const handleConfirmCartSale = async () => {
    if (cart.isEmpty) return;
    setSubmittingSale(true);
    try {
      const res = await api.registerSale(
        cart.lines.map((l) => ({ product_id: l.product.id_producto, amount: l.quantity }))
      );
      cart.clearCart();
      setCheckoutOpen(false);
      showToast(`Venta #${res.venta_id} del carrito registrada correctamente.`, "success");
      fetchProducts(search, alphabetical);
      searchInputRef.current?.focus();
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Error al confirmar carrito", "error");
    } finally {
      setSubmittingSale(false);
    }
  };

  return (
    <div className="flex flex-col gap-4">
      {/* Cabecera */}
      <div className="flex flex-col gap-1 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-xl font-bold sm:text-2xl">Búsqueda de productos</h1>
          <p className="text-xs text-surface-muted sm:text-sm">
            {cart.hasItems
              ? "Carrito activo: seleccionar un producto y tocar Enter lo añade al carrito."
              : "Venta rápida: tocá un producto o escaneá el código de barras para vender en 1 paso."}
          </p>
        </div>
        <label className="mt-1 inline-flex cursor-pointer items-center gap-2 text-sm font-medium sm:mt-0">
          <input
            type="checkbox"
            checked={alphabetical}
            onChange={(e) => setAlphabetical(e.target.checked)}
            className="h-4 w-4 rounded accent-brand-primary"
          />
          Orden alfabético
        </label>
      </div>

      {/* Buscador principal */}
      <div className="relative">
        <Search className="pointer-events-none absolute left-3.5 top-1/2 h-5 w-5 -translate-y-1/2 text-surface-muted" />
        <input
          ref={searchInputRef}
          type="search"
          autoFocus
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          onKeyDown={handleSearchKeyDown}
          placeholder="Buscar por nombre, código, detalle o código de barras..."
          className="input-field py-3 pl-11 pr-10 text-base"
        />
        {search && (
          <button
            type="button"
            onClick={() => {
              setSearch("");
              setProducts([]);
              searchInputRef.current?.focus();
            }}
            className="absolute right-3 top-1/2 -translate-y-1/2 rounded p-1 text-surface-muted hover:text-surface-fg"
            aria-label="Limpiar búsqueda"
          >
            <X className="h-4 w-4" />
          </button>
        )}
      </div>

      {/* Resultados: Cards en móvil / Tabla en desktop */}
      <div className="card overflow-hidden">
        <div className="flex items-center justify-between border-b border-surface-border px-4 py-2.5 text-xs text-surface-muted">
          <span>
            {loading
              ? "Buscando..."
              : !search.trim()
                ? "Escribí para buscar en el catálogo o escaneá un código de barras"
                : products.length === 0
                  ? "Sin resultados"
                  : `${products.length} producto(s) encontrado(s)`}
          </span>
        </div>

        {products.length > 0 && (
          <>
            {/* Vista Mobile (< md): tarjetas táctiles */}
            <div className="divide-y divide-surface-border md:hidden">
              {products.map((p) => (
                <button
                  key={p.id_producto}
                  type="button"
                  onClick={() => openSaleModal(p)}
                  className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left transition hover:bg-surface-subtle active:bg-surface-subtle"
                >
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-bold text-surface-fg">{p.nombre}</p>
                    <p className="truncate text-xs text-surface-muted">
                      Cód: {p.codigo}
                      {p.detalle ? ` · ${p.detalle}` : ""}
                    </p>
                  </div>
                  <div className="shrink-0 text-right">
                    <p className="text-sm font-bold text-brand-primary">{p.precio_str}</p>
                    <span
                      className={`inline-block rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                        p.stock <= 0
                          ? "bg-brand-danger/15 text-brand-danger"
                          : "bg-surface-subtle text-surface-muted"
                      }`}
                    >
                      Stock: {p.stock}
                    </span>
                  </div>
                </button>
              ))}
            </div>

            {/* Vista Desktop (md+): tabla densa */}
            <div className="hidden overflow-x-auto md:block">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-surface-border bg-surface-subtle text-xs uppercase text-surface-muted">
                  <tr>
                    <th className="px-4 py-2.5">Producto</th>
                    <th className="px-3 py-2.5 text-center">Código</th>
                    <th className="px-3 py-2.5 text-right">Precio</th>
                    <th className="px-3 py-2.5">Detalle</th>
                    <th className="px-3 py-2.5 text-center">Stock</th>
                    <th className="px-3 py-2.5 text-right">Acción</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-surface-border">
                  {products.map((p) => (
                    <tr
                      key={p.id_producto}
                      onClick={() => openSaleModal(p)}
                      className="cursor-pointer transition hover:bg-surface-subtle"
                    >
                      <td className="px-4 py-2.5 font-semibold">{p.nombre}</td>
                      <td className="px-3 py-2.5 text-center font-mono text-xs">{p.codigo}</td>
                      <td className="px-3 py-2.5 text-right font-bold text-brand-primary">
                        {p.precio_str}
                      </td>
                      <td className="px-3 py-2.5 text-surface-muted">{p.detalle || "—"}</td>
                      <td className="px-3 py-2.5 text-center">
                        <span
                          className={`rounded-full px-2 py-0.5 text-xs font-semibold ${
                            p.stock <= 0
                              ? "bg-brand-danger/15 text-brand-danger"
                              : "bg-surface-subtle text-surface-fg"
                          }`}
                        >
                          {p.stock}
                        </span>
                      </td>
                      <td className="px-3 py-2.5 text-right">
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            openSaleModal(p);
                          }}
                          className="btn-success min-h-[32px] px-3 py-1 text-xs"
                        >
                          {cart.hasItems ? "+ Carrito" : "Vender"}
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

      {/* Panel inferior del carrito: barra resumen + listado vertical con scroll y botón ✕ */}
      <section className="card p-4">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-2.5">
            <ShoppingCart className="h-5 w-5 shrink-0 text-brand-primary" />
            <div className="text-sm font-semibold">
              {cart.isEmpty ? (
                <span className="text-surface-muted">
                  Carrito vacío — Enter en un producto registra venta rápida
                </span>
              ) : (
                <span>
                  Carrito: {cart.itemsCount} producto(s) ({cart.totalUnits} u.) · Total:{" "}
                  <strong className="text-brand-success">{formatARS(cart.totalAmount)}</strong>
                </span>
              )}
            </div>
          </div>

          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              disabled={cart.isEmpty}
              onClick={() => setCheckoutOpen(true)}
              className="btn-success flex-1 sm:flex-none"
            >
              Ver / Finalizar carrito (F2)
            </button>
            <button
              type="button"
              disabled={cart.isEmpty}
              onClick={cart.clearCart}
              className="btn-secondary text-brand-danger"
            >
              <Trash2 className="h-4 w-4" />
              Vaciar
            </button>
          </div>
        </div>

        {/* Listado vertical con scroll (uno debajo del otro con nombre, precio unit., unidades, total y ✕) */}
        {cart.hasItems && (
          <div className="mt-3 border-t border-surface-border pt-3">
            <div className="hidden grid-cols-[1fr_110px_115px_115px_40px] gap-2 px-2 pb-1.5 text-xs font-bold uppercase text-surface-muted sm:grid">
              <span>Producto</span>
              <span className="text-right">Precio unit.</span>
              <span className="text-center">Unidades</span>
              <span className="text-right">Total</span>
              <span />
            </div>

            <div className="max-h-56 divide-y divide-surface-border overflow-y-auto pr-1">
              {cart.lines.map((line) => {
                const subtotal = parseDecimal(line.product.precio) * line.quantity;
                return (
                  <div
                    key={line.product.id_producto}
                    className="grid grid-cols-[1fr_auto] items-center gap-2 py-2.5 sm:grid-cols-[1fr_110px_115px_115px_40px] sm:px-2"
                  >
                    <div className="min-w-0">
                      <p className="truncate text-sm font-bold">{line.product.nombre}</p>
                      <p className="text-xs text-surface-muted sm:hidden">
                        {line.product.precio_str} c/u · {line.quantity} u. ·{" "}
                        <strong className="text-surface-fg">{formatARS(subtotal)}</strong>
                      </p>
                    </div>

                    <span className="hidden text-right text-sm text-surface-muted sm:block">
                      {line.product.precio_str}
                    </span>

                    <div className="hidden items-center justify-center gap-1 sm:flex">
                      <button
                        type="button"
                        onClick={() =>
                          cart.updateQuantity(line.product.id_producto, line.quantity - 1)
                        }
                        className="rounded border border-surface-border p-1 hover:bg-surface-subtle"
                        aria-label="Restar 1"
                      >
                        <Minus className="h-3.5 w-3.5" />
                      </button>
                      <span className="min-w-[34px] text-center text-sm font-semibold">
                        {line.quantity} u.
                      </span>
                      <button
                        type="button"
                        onClick={() =>
                          cart.updateQuantity(line.product.id_producto, line.quantity + 1)
                        }
                        className="rounded border border-surface-border p-1 hover:bg-surface-subtle"
                        aria-label="Sumar 1"
                      >
                        <Plus className="h-3.5 w-3.5" />
                      </button>
                    </div>

                    <span className="hidden text-right text-sm font-bold sm:block">
                      {formatARS(subtotal)}
                    </span>

                    <div className="flex items-center justify-end gap-1.5">
                      <button
                        type="button"
                        onClick={() => cart.removeItem(line.product.id_producto)}
                        className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-brand-danger text-white hover:brightness-110"
                        title="Quitar del carrito"
                        aria-label={`Quitar ${line.product.nombre}`}
                      >
                        <X className="h-4 w-4" />
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        )}
      </section>

      {/* Modal: Registrar venta rápida o añadir al carrito */}
      <Modal
        open={selectedProduct !== null}
        title={
          cart.hasItems
            ? `Añadir al carrito: ${selectedProduct?.nombre ?? ""}`
            : `Registrar venta: ${selectedProduct?.nombre ?? ""}`
        }
        subtitle={
          selectedProduct
            ? `Código: ${selectedProduct.codigo} · Precio: ${selectedProduct.precio_str} · Stock actual: ${selectedProduct.stock}`
            : undefined
        }
        onClose={() => setSelectedProduct(null)}
      >
        {selectedProduct && (
          <form onSubmit={handleModalFormSubmit} className="space-y-4">
            <div>
              <label className="mb-1.5 block text-sm font-semibold">Cantidad</label>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => setQuantity(String(Math.max(1, parsedQty - 1)))}
                  className="btn-secondary px-3"
                >
                  <Minus className="h-4 w-4" />
                </button>
                <input
                  ref={qtyInputRef}
                  type="number"
                  min={1}
                  inputMode="numeric"
                  value={quantity}
                  onChange={(e) => setQuantity(e.target.value)}
                  className="input-field text-center text-lg font-bold"
                />
                <button
                  type="button"
                  onClick={() => setQuantity(String(parsedQty + 1))}
                  className="btn-secondary px-3"
                >
                  <Plus className="h-4 w-4" />
                </button>
              </div>
            </div>

            <div className="flex items-center justify-between rounded-xl bg-surface-subtle px-4 py-3">
              <span className="text-sm text-surface-muted">Subtotal estimado</span>
              <span className="text-lg font-bold text-brand-primary">
                {formatARS(parseDecimal(selectedProduct.precio) * parsedQty)}
              </span>
            </div>

            {resultingStock < 0 && (
              <div className="rounded-xl border border-brand-warning/40 bg-brand-warning/15 px-3.5 py-2.5 text-xs font-medium text-surface-fg">
                Aviso: el stock pasará a <strong>{resultingStock}</strong> (permitido para ventas sin
                stock cargado).
              </div>
            )}

            <div className="grid grid-cols-1 gap-2 pt-2 sm:grid-cols-2">
              {cart.hasItems ? (
                <>
                  <button type="submit" disabled={submittingSale} className="btn-success">
                    Añadir al carrito (Enter)
                  </button>
                  <button
                    type="button"
                    disabled={submittingSale}
                    onClick={handleDirectSale}
                    className="btn-secondary"
                  >
                    Registrar venta directa
                  </button>
                </>
              ) : (
                <>
                  <button type="submit" disabled={submittingSale} className="btn-success">
                    Registrar venta (Enter)
                  </button>
                  <button
                    type="button"
                    disabled={submittingSale}
                    onClick={handleAddToCart}
                    className="btn-info"
                  >
                    Añadir al carrito
                  </button>
                </>
              )}
            </div>
          </form>
        )}
      </Modal>

      {/* Modal: Revisión y confirmación del carrito */}
      <Modal
        open={checkoutOpen}
        title="Carrito de Venta"
        subtitle="Revise los productos, ajuste cantidades o confirme la venta completa."
        onClose={() => setCheckoutOpen(false)}
        maxWidthClass="max-w-2xl"
      >
        {cart.isEmpty ? (
          <p className="py-6 text-center text-sm text-surface-muted">El carrito está vacío.</p>
        ) : (
          <div className="space-y-4">
            <div className="max-h-72 divide-y divide-surface-border overflow-y-auto rounded-xl border border-surface-border">
              {cart.lines.map((line) => (
                <div
                  key={line.product.id_producto}
                  className="flex flex-wrap items-center justify-between gap-2 px-3 py-2.5"
                >
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-bold">{line.product.nombre}</p>
                    <p className="text-xs text-surface-muted">
                      Cód: {line.product.codigo} · Unit: {line.product.precio_str}
                    </p>
                  </div>

                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() =>
                        cart.updateQuantity(line.product.id_producto, line.quantity - 1)
                      }
                      className="rounded-lg border border-surface-border p-1.5 hover:bg-surface-subtle"
                    >
                      <Minus className="h-3.5 w-3.5" />
                    </button>
                    <span className="min-w-[28px] text-center text-sm font-bold">
                      {line.quantity}
                    </span>
                    <button
                      type="button"
                      onClick={() =>
                        cart.updateQuantity(line.product.id_producto, line.quantity + 1)
                      }
                      className="rounded-lg border border-surface-border p-1.5 hover:bg-surface-subtle"
                    >
                      <Plus className="h-3.5 w-3.5" />
                    </button>
                    <span className="min-w-[90px] text-right text-sm font-bold">
                      {formatARS(parseDecimal(line.product.precio) * line.quantity)}
                    </span>
                    <button
                      type="button"
                      onClick={() => cart.removeItem(line.product.id_producto)}
                      className="rounded-lg bg-brand-danger p-1.5 text-white"
                      aria-label="Quitar ítem"
                    >
                      <X className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
              ))}
            </div>

            <div className="flex items-center justify-between rounded-xl bg-surface-subtle px-4 py-3">
              <span className="text-sm font-semibold">Total ({cart.totalUnits} unidades)</span>
              <span className="text-xl font-extrabold text-brand-success">
                {formatARS(cart.totalAmount)}
              </span>
            </div>

            <div className="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
              <button
                type="button"
                onClick={() => setCheckoutOpen(false)}
                className="btn-secondary"
              >
                Seguir agregando
              </button>
              <button
                type="button"
                disabled={submittingSale}
                onClick={handleConfirmCartSale}
                className="btn-success"
              >
                {submittingSale ? "Registrando..." : "Confirmar venta"}
              </button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}
