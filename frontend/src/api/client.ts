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

export interface SearchCandidate extends MedicineSummary {
  confidence_score: number;
  fuzzy_score: number;
  semantic_score: number;
  match_stage: "exact" | "fuzzy" | "semantic";
  available_pharmacies_count: number;
  min_price_inr?: number | null;
  nearest_distance_km?: number | null;
}

export interface SearchResponse {
  query: string;
  normalized_query: string;
  did_you_mean?: string | null;
  suggestions: string[];
  results: SearchCandidate[];
  total_candidates: number;
  safety_notice: string;
}

export interface AvailabilityListing {
  inventory_item_id: number;
  pharmacy_id: number;
  pharmacy_name: string;
  city: string;
  locality: string;
  address?: string | null;
  latitude: number;
  longitude: number;
  is_pharmacy_verified: boolean;
  quantity: number;
  mrp_inr?: number | null;
  selling_price_inr: number;
  expiry_date?: string | null;
  last_updated: string;
  verification_status: "verified" | "stale" | "unverified";
  distance_km?: number | null;
}

export interface MedicineAvailabilityResponse {
  medicine: MedicineSummary;
  staleness_threshold_hours: number;
  confirmed_available: AvailabilityListing[];
  stale_unverified: AvailabilityListing[];
  out_of_stock: AvailabilityListing[];
  safety_notice: string;
}

export type ReservationStatus = "requested" | "accepted" | "rejected" | "completed" | "expired";

export interface ReservationItem {
  id: number;
  customer_id: number;
  customer_name: string;
  pharmacy_id: number;
  pharmacy_name: string;
  pharmacy_locality: string;
  pharmacy_city: string;
  medicine_id: number;
  brand_name: string;
  generic_name?: string | null;
  strength?: string | null;
  selling_price_inr?: number | null;
  quantity: number;
  status: ReservationStatus;
  status_detail?: string | null;
  confirmation_note: string;
  distance_km?: number | null;
  requested_at: string;
  responded_at?: string | null;
  completed_at?: string | null;
  expires_at?: string | null;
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

export const searchApi = {
  searchMedicines: (params: {
    q: string;
    city?: string;
    lat?: number;
    lng?: number;
    radius_km?: number;
    sort_by?: "relevance" | "distance" | "price";
  }) => {
    const qs = new URLSearchParams();
    qs.set("q", params.q);
    if (params.city) qs.set("city", params.city);
    if (params.lat !== undefined) qs.set("lat", String(params.lat));
    if (params.lng !== undefined) qs.set("lng", String(params.lng));
    if (params.radius_km !== undefined) qs.set("radius_km", String(params.radius_km));
    if (params.sort_by) qs.set("sort_by", params.sort_by);
    return apiRequest<SearchResponse>(`/search/medicines?${qs.toString()}`);
  },
  getAvailability: (
    medicineId: number,
    params: {
      city?: string;
      lat?: number;
      lng?: number;
      radius_km?: number;
      sort_by?: "distance" | "price";
    }
  ) => {
    const qs = new URLSearchParams();
    if (params.city) qs.set("city", params.city);
    if (params.lat !== undefined) qs.set("lat", String(params.lat));
    if (params.lng !== undefined) qs.set("lng", String(params.lng));
    if (params.radius_km !== undefined) qs.set("radius_km", String(params.radius_km));
    if (params.sort_by) qs.set("sort_by", params.sort_by);
    const query = qs.toString();
    return apiRequest<MedicineAvailabilityResponse>(
      `/medicines/${medicineId}/availability${query ? `?${query}` : ""}`
    );
  },
};

export const reservationsApi = {
  create: (
    token: string,
    payload: {
      pharmacy_id: number;
      medicine_id: number;
      quantity: number;
      customer_lat?: number;
      customer_lng?: number;
    }
  ) =>
    apiRequest<ReservationItem>(
      "/reservations",
      { method: "POST", body: JSON.stringify(payload) },
      token
    ),
  listMine: (token: string, status?: ReservationStatus) =>
    apiRequest<{ items: ReservationItem[]; total: number }>(
      `/reservations/me${status ? `?status=${status}` : ""}`,
      {},
      token
    ),
  listPharmacy: (token: string, status?: ReservationStatus) =>
    apiRequest<{ items: ReservationItem[]; total: number }>(
      `/reservations/pharmacy${status ? `?status=${status}` : ""}`,
      {},
      token
    ),
  accept: (token: string, id: number) =>
    apiRequest<ReservationItem>(`/reservations/${id}/accept`, { method: "PATCH" }, token),
  reject: (token: string, id: number, reason: string) =>
    apiRequest<ReservationItem>(
      `/reservations/${id}/reject`,
      { method: "PATCH", body: JSON.stringify({ reason }) },
      token
    ),
  complete: (token: string, id: number) =>
    apiRequest<ReservationItem>(`/reservations/${id}/complete`, { method: "PATCH" }, token),
  cancel: (token: string, id: number) =>
    apiRequest<ReservationItem>(`/reservations/${id}/cancel`, { method: "PATCH" }, token),
};

export interface PharmacyDashboardData {
  pharmacy: PharmacyProfile;
  total_skus: number;
  total_units: number;
  low_stock_count: number;
  stale_or_unverified_count: number;
  pending_reservations_count: number;
  pending_anomalies_count: number;
  stock_by_category: Array<{ category: string; sku_count: number; total_units: number }>;
  low_stock_items: Array<{
    id: number;
    medicine_id: number;
    brand_name: string;
    generic_name?: string | null;
    quantity: number;
    selling_price_inr: number;
    verification_status: string;
    last_updated: string;
  }>;
}

export interface ForecastSeries {
  pharmacy_id: number;
  medicine_id: number;
  brand_name: string;
  generic_name?: string | null;
  model_name: string;
  history: Array<{ week_start: string; units: number; is_prediction: boolean }>;
  predictions: Array<{ week_start: string; units: number; is_prediction: boolean }>;
  is_prediction: boolean;
  disclaimer: string;
}

export interface AnomalyAlertItem {
  id: number;
  pharmacy_id: number;
  pharmacy_name: string;
  medicine_id: number;
  brand_name: string;
  event_date: string;
  anomaly_score: number;
  rule_flags?: string | null;
  severity: "low" | "medium" | "high";
  review_status: "pending" | "confirmed" | "dismissed";
  notes?: string | null;
  created_at: string;
}

export interface ShortageRiskItem {
  id: number;
  week_start: string;
  region: string;
  molecule: string;
  category?: string | null;
  risk_score: number;
  risk_level: "low" | "medium" | "high";
  avg_days_of_cover?: number | null;
  sku_stockout_share?: number | null;
  unavailable_search_share?: number | null;
  is_prediction: boolean;
}

export interface AdminOverviewData {
  total_users: number;
  total_pharmacies: number;
  verified_pharmacies: number;
  total_inventory_items: number;
  total_searches: number;
  pending_anomalies: number;
  availability_by_locality: Array<{
    city: string;
    locality: string;
    pharmacy_count: number;
    stocked_items: number;
    out_of_stock_items: number;
    confirmed_ratio: number;
  }>;
  most_searched_medicines: Array<{
    query: string;
    total_searches: number;
    unavailable_searches: number;
    unavailable_share: number;
  }>;
  commonly_unavailable_medicines: Array<{
    query: string;
    total_searches: number;
    unavailable_searches: number;
    unavailable_share: number;
  }>;
  shortage_trends: Array<{
    region: string;
    molecule: string;
    category?: string | null;
    risk_score: number;
    risk_level: "low" | "medium" | "high";
    week_start: string;
    is_prediction: boolean;
  }>;
  shortage_disclaimer: string;
}

export interface AdminPharmacyRow {
  id: number;
  name: string;
  owner_email: string;
  city: string;
  locality: string;
  size_tier: string;
  is_verified: boolean;
  inventory_count: number;
  created_at: string;
}

export interface AdminUserRow {
  id: number;
  email: string;
  full_name: string;
  role: UserRole;
  city?: string | null;
  is_active: boolean;
  created_at: string;
}

export const dashboardApi = {
  getPharmacyDashboard: (token: string) =>
    apiRequest<PharmacyDashboardData>("/pharmacies/me/dashboard", {}, token),
  getForecast: (token: string, pharmacyId?: number) =>
    apiRequest<ForecastSeries[]>(
      `/ml/forecast?horizon_weeks=2${pharmacyId ? `&pharmacy_id=${pharmacyId}` : ""}`,
      {},
      token
    ),
  listAnomalies: (token: string, statusFilter?: "pending" | "confirmed" | "dismissed") =>
    apiRequest<AnomalyAlertItem[]>(
      `/ml/anomalies?limit=30${statusFilter ? `&review_status=${statusFilter}` : ""}`,
      {},
      token
    ),
  scanAnomalies: (token: string) =>
    apiRequest<{ alerts_created: number }>("/ml/anomalies/scan", { method: "POST" }, token),
  reviewAnomaly: (token: string, id: number, reviewStatus: "confirmed" | "dismissed", notes?: string) =>
    apiRequest<AnomalyAlertItem>(
      `/ml/anomalies/${id}/review`,
      { method: "PATCH", body: JSON.stringify({ review_status: reviewStatus, notes }) },
      token
    ),
  getShortages: (region?: string, riskLevel?: string) => {
    const qs = new URLSearchParams();
    if (region) qs.set("region", region);
    if (riskLevel) qs.set("risk_level", riskLevel);
    const q = qs.toString();
    return apiRequest<{ items: ShortageRiskItem[]; total: number; is_prediction: boolean; disclaimer: string }>(
      `/ml/shortages${q ? `?${q}` : ""}`
    );
  },
  getAdminOverview: (token: string) => apiRequest<AdminOverviewData>("/admin/overview", {}, token),
  listAdminPharmacies: (token: string) => apiRequest<AdminPharmacyRow[]>("/admin/pharmacies", {}, token),
  verifyPharmacy: (token: string, id: number, isVerified: boolean) =>
    apiRequest<PharmacyProfile>(
      `/admin/pharmacies/${id}/verify?is_verified=${isVerified}`,
      { method: "PATCH" },
      token
    ),
  listAdminUsers: (token: string) => apiRequest<AdminUserRow[]>("/admin/users", {}, token),
  toggleUserActive: (token: string, id: number, isActive: boolean) =>
    apiRequest<AdminUserRow>(
      `/admin/users/${id}/active?is_active=${isActive}`,
      { method: "PATCH" },
      token
    ),
  getMlMetrics: (token: string) => apiRequest<Record<string, unknown>>("/ml/metrics", {}, token),
};
