import type {
  HealthResponse,
  Product,
  ProductListResponse,
  ProductMovement,
  SaleDetail,
  SaleSummary,
  StaleProduct,
} from "./types";

const STORAGE_API_KEY = "app_farmacia_api_key";
const STORAGE_BACKEND_URL = "app_farmacia_backend_url";

export function getStoredClientConfig(): { apiKey: string; backendUrl: string } {
  if (typeof window === "undefined") return { apiKey: "", backendUrl: "" };
  return {
    apiKey: window.localStorage.getItem(STORAGE_API_KEY) || "",
    backendUrl: window.localStorage.getItem(STORAGE_BACKEND_URL) || "",
  };
}

export function saveStoredClientConfig(apiKey: string, backendUrl: string): void {
  if (typeof window === "undefined") return;
  if (apiKey.trim()) {
    window.localStorage.setItem(STORAGE_API_KEY, apiKey.trim());
  } else {
    window.localStorage.removeItem(STORAGE_API_KEY);
  }
  if (backendUrl.trim()) {
    window.localStorage.setItem(STORAGE_BACKEND_URL, backendUrl.trim().replace(/\/+$/, ""));
  } else {
    window.localStorage.removeItem(STORAGE_BACKEND_URL);
  }
}

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function apiRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  const { apiKey, backendUrl } = getStoredClientConfig();
  const headers = new Headers(init.headers);
  if (init.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (apiKey) {
    headers.set("X-API-Key", apiKey);
  }
  if (backendUrl) {
    headers.set("X-Backend-Url", backendUrl);
  }

  const res = await fetch(`/api/proxy/${path.replace(/^\/+/, "")}`, {
    ...init,
    headers,
    cache: "no-store",
  });

  const text = await res.text();
  let parsed: unknown = null;
  if (text) {
    try {
      parsed = JSON.parse(text);
    } catch {
      parsed = { detail: text };
    }
  }

  if (!res.ok) {
    const detail =
      parsed && typeof parsed === "object" && "detail" in parsed
        ? String((parsed as { detail: unknown }).detail)
        : `Error HTTP ${res.status}`;
    throw new ApiError(detail, res.status);
  }

  return parsed as T;
}

function toQuery(params: Record<string, string | number | boolean | undefined | null>): string {
  const sp = new URLSearchParams();
  for (const [key, val] of Object.entries(params)) {
    if (val !== undefined && val !== null && val !== "") {
      sp.set(key, String(val));
    }
  }
  const qs = sp.toString();
  return qs ? `?${qs}` : "";
}

export const api = {
  health: () => apiRequest<HealthResponse>("health"),

  // Auth admin
  authStatus: () => apiRequest<{ configured: boolean }>("auth/status"),
  verifyAdminPassword: (password: string) =>
    apiRequest<{ valid: boolean; configured: boolean }>("auth/verify", {
      method: "POST",
      body: JSON.stringify({ password }),
    }),
  changeAdminPassword: (payload: { current_password?: string; new_password: string }) =>
    apiRequest<{ message: string }>("auth/change", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  // Productos
  listProducts: (params?: {
    search?: string;
    only_no_stock?: boolean;
    alphabetical?: boolean;
    include_inactive?: boolean;
    price_updated_before?: string;
    include_null_price_date?: boolean;
    only_null_price_date?: boolean;
    limit?: number;
    offset?: number;
  }) => apiRequest<ProductListResponse>(`products${toQuery(params || {})}`),

  getProductByBarcode: (barcode: string) =>
    apiRequest<Product>(`products/barcode/${encodeURIComponent(barcode)}`),

  createProduct: (payload: {
    nombre: string;
    codigo: string;
    precio: string;
    detalle?: string;
    codigo_de_barras?: string;
    stock: number;
  }) =>
    apiRequest<Product>("products", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  updateProduct: (
    productId: number,
    payload: {
      nombre: string;
      codigo: string;
      precio: string;
      detalle?: string;
      codigo_de_barras?: string;
      stock: number;
    }
  ) =>
    apiRequest<Product>(`products/${productId}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    }),

  deleteProduct: (productId: number) =>
    apiRequest<{ message: string }>(`products/${productId}`, { method: "DELETE" }),

  restoreProduct: (productId: number) =>
    apiRequest<{ message: string }>(`products/${productId}/restore`, { method: "POST" }),

  deactivateProductsBulk: (productIds: number[]) =>
    apiRequest<{ affected: number; message: string }>("products/deactivate/bulk", {
      method: "POST",
      body: JSON.stringify({ product_ids: productIds }),
    }),

  restoreProductsBulk: (productIds: number[]) =>
    apiRequest<{ affected: number; message: string }>("products/restore/bulk", {
      method: "POST",
      body: JSON.stringify({ product_ids: productIds }),
    }),

  adjustStock: (productId: number, mode: "add" | "subtract" | "set", quantity: number) =>
    apiRequest<Product>(`products/${productId}/stock`, {
      method: "PATCH",
      body: JSON.stringify({ mode, quantity }),
    }),

  adjustStockBulk: (productIds: number[], mode: "add" | "subtract" | "set", quantity: number) =>
    apiRequest<{ affected: number; message: string }>("products/stock/bulk", {
      method: "POST",
      body: JSON.stringify({ product_ids: productIds, mode, quantity }),
    }),

  updatePricesBulk: (payload: {
    product_ids?: number[];
    apply_to_all?: boolean;
    search?: string;
    percent?: string;
    new_price?: string;
    price_updated_before?: string;
    include_null_price_date?: boolean;
    only_null_price_date?: boolean;
  }) =>
    apiRequest<{ message: string }>("products/prices/bulk", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  listStaleProducts: (params?: {
    inactive_days?: number;
    only_never_sold?: boolean;
    exclude_never_sold?: boolean;
    min_age_days?: number;
    limit?: number;
  }) => apiRequest<StaleProduct[]>(`products/stale${toQuery(params || {})}`),

  listSlowMovingProducts: (params?: {
    days?: number;
    min_age_days?: number;
    only_with_stock?: boolean;
    exclude_never_sold?: boolean;
    max_units?: number;
    limit?: number;
  }) => apiRequest<ProductMovement[]>(`products/movement/slow${toQuery(params || {})}`),

  listFastMovingProducts: (params?: {
    days?: number;
    min_units?: number;
    limit?: number;
  }) => apiRequest<ProductMovement[]>(`products/movement/fast${toQuery(params || {})}`),

  // Ventas
  registerSale: (items: { product_id: number; amount: number }[]) =>
    apiRequest<{ venta_id: number; message: string }>("sales", {
      method: "POST",
      body: JSON.stringify({ items }),
    }),

  listSalesByDay: (day: string) =>
    apiRequest<SaleSummary[]>(`sales${toQuery({ day })}`),

  listSalesByMonth: (year: number, month: number) =>
    apiRequest<SaleSummary[]>(`sales${toQuery({ year, month })}`),

  getSaleDetail: (ventaId: number) => apiRequest<SaleDetail>(`sales/${ventaId}`),
};
