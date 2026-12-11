export type UserRole = "customer" | "pharmacy_owner" | "admin";

export interface PharmacyProfile {
  id: number;
  owner_id: number;
  name: string;
  city: string;
  locality: string;
  address?: string | null;
  latitude: number;
  longitude: number;
  size_tier: "small" | "medium" | "large";
  is_verified: boolean;
  created_at: string;
}

export interface UserProfile {
  id: number;
  email: string;
  full_name: string;
  role: UserRole;
  city?: string | null;
  locality?: string | null;
  latitude?: number | null;
  longitude?: number | null;
  is_active: boolean;
  created_at: string;
  pharmacy?: PharmacyProfile | null;
}

export interface AuthResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  user: UserProfile;
}

export interface RegisterPayload {
  email: string;
  password: string;
  full_name: string;
  role: "customer" | "pharmacy_owner";
  city?: string;
  locality?: string;
  latitude?: number;
  longitude?: number;
  pharmacy?: {
    name: string;
    city: string;
    locality: string;
    address?: string;
    latitude: number;
    longitude: number;
    size_tier: "small" | "medium" | "large";
  };
}

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
  token?: string | null
): Promise<T> {
  const headers = new Headers(options.headers || {});
  if (!headers.has("Content-Type") && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const err = await response.json();
      if (err?.detail) {
        message = typeof err.detail === "string" ? err.detail : JSON.stringify(err.detail);
      }
    } catch {
      // keep fallback message
    }
    throw new Error(message);
  }
  return response.json() as Promise<T>;
}

export interface MedicineSummary {
  id: number;
  source_product_id?: number | null;
  brand_name: string;
  generic_name?: string | null;
  strength?: string | null;
  dosage_form?: string | null;
  pack_size?: number | null;
  pack_unit?: string | null;
  category?: string | null;
  manufacturer: string;
  mrp_inr?: number | null;
  composition?: string | null;
  is_discontinued: boolean;
}

export interface InventoryItem {
  id: number;
  pharmacy_id: number;
  medicine_id: number;
  pharmacy_name: string;
  city: string;
  locality: string;
  latitude: number;
  longitude: number;
  quantity: number;
  mrp_inr?: number | null;
  selling_price_inr: number;
  expiry_date?: string | null;
  last_updated: string;
  verification_status: "verified" | "stale" | "unverified";
  medicine: MedicineSummary;
}

export interface StockMovement {
  id: number;
  pharmacy_id: number;
  medicine_id: number;
  brand_name: string;
  movement_type: string;
  quantity_delta: number;
  opening_stock: number;
  closing_stock: number;
  source?: string | null;
  recorded_at: string;
}

export interface BulkCsvResponse {
  created: number;
  updated: number;
  skipped: number;
  errors: Array<{ row_number: number; identifier: string; error: string }>;
}

export const authApi = {
  health: () => apiRequest<{ status: string; app: string; database: string }>("/health"),
  login: (email: string, password: string) =>
    apiRequest<AuthResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  register: (payload: RegisterPayload) =>
    apiRequest<AuthResponse>("/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  me: (token: string) => apiRequest<UserProfile>("/auth/me", {}, token),
};

export const inventoryApi = {
  searchCatalog: (q: string) =>
    apiRequest<{ items: MedicineSummary[]; total: number; safety_notice: string }>(
      `/medicines?q=${encodeURIComponent(q)}&limit=15`
    ),
  listInventory: (token: string, q = "", lowStockOnly = false) => {
    const params = new URLSearchParams();
    if (q.trim()) params.set("q", q.trim());
    if (lowStockOnly) params.set("low_stock_threshold", "10");
    const qs = params.toString();
    return apiRequest<{ items: InventoryItem[]; total: number }>(
      `/pharmacies/me/inventory${qs ? `?${qs}` : ""}`,
      {},
      token
    );
  },
  upsertItem: (
    token: string,
    payload: { medicine_id: number; quantity: number; selling_price_inr: number; expiry_date?: string | null }
  ) =>
    apiRequest<InventoryItem>(
      "/pharmacies/me/inventory",
      { method: "POST", body: JSON.stringify(payload) },
      token
    ),
  updateItem: (
    token: string,
    itemId: number,
    payload: { quantity?: number; selling_price_inr?: number; expiry_date?: string | null }
  ) =>
    apiRequest<InventoryItem>(
      `/pharmacies/me/inventory/${itemId}`,
      { method: "PATCH", body: JSON.stringify(payload) },
      token
    ),
  deleteItem: async (token: string, itemId: number) => {
    const response = await fetch(`${API_BASE}/pharmacies/me/inventory/${itemId}`, {
      method: "DELETE",
      headers: { Authorization: `Bearer ${token}` },
    });
    if (!response.ok) throw new Error(`Failed to delete item (${response.status})`);
  },
  bulkUploadCsv: (token: string, file: File) => {
    const form = new FormData();
    form.append("file", file);
    return apiRequest<BulkCsvResponse>(
      "/pharmacies/me/inventory/bulk-csv",
      { method: "POST", body: form },
      token
    );
  },
  listMovements: (token: string) =>
    apiRequest<StockMovement[]>("/pharmacies/me/stock-movements?limit=20", {}, token),
};
