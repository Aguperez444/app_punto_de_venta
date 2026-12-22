export interface HealthResponse {
  status: "ok" | "degraded";
  version: string;
  database: string;
}

export interface Product {
  id_producto: number;
  nombre: string;
  codigo: string;
  precio: string;
  precio_str: string;
  detalle: string;
  codigo_de_barras: string;
  stock: number;
  activo: boolean;
  fecha_creacion: string | null;
  fecha_modificacion_precio: string | null;
}

export interface ProductListResponse {
  total: number;
  items: Product[];
}

export interface StaleProduct {
  id_producto: number;
  nombre: string;
  codigo: string;
  precio: string;
  precio_str: string;
  detalle: string;
  stock: number;
  ultima_venta: string | null;
  ultima_venta_str: string;
  dias_sin_venta: number | null;
  fecha_creacion: string | null;
}

export interface ProductMovement {
  id_producto: number;
  nombre: string;
  codigo: string;
  precio: string;
  precio_str: string;
  stock: number;
  unidades_vendidas: number;
  cantidad_ventas: number;
  ingresos: string;
  ingresos_str: string;
  ultima_venta: string | null;
  ultima_venta_str: string;
  dias_sin_venta: number | null;
  fecha_creacion: string | null;
  sugerencia: string;
}

export interface SaleSummary {
  venta_id: number;
  fecha: string;
  fecha_str: string;
  hora_str: string;
  resumen_productos: string;
  cantidad_total: number;
  items_count: number;
  total: string;
  total_str: string;
}

export interface SaleItemDetail {
  producto_id: number;
  producto_nombre: string;
  producto_codigo: string;
  cantidad: number;
  precio_unitario: string;
  precio_unitario_str: string;
  subtotal: string;
  subtotal_str: string;
}

export interface SaleDetail {
  venta_id: number;
  fecha: string;
  fecha_str: string;
  hora_str: string;
  total: string;
  total_str: string;
  items: SaleItemDetail[];
}

export interface CartLine {
  product: Product;
  quantity: number;
}
