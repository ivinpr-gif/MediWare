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
