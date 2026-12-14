import { render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import App from "../App";

describe("Phase 6 Dashboards & Shortages UI", () => {
  it("renders Pharmacy Dashboard with AI forecast prediction badge and anomaly review buttons", async () => {
    window.localStorage.setItem("medifind_access_token", "fake-owner-jwt");
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation((url: string) => {
        if (url.includes("/auth/me")) {
          return Promise.resolve({
            ok: true,
            json: async () => ({
              id: 3001,
              email: "owner@medifind.org",
              full_name: "Owner",
              role: "pharmacy_owner",
              is_active: true,
              created_at: "2026-12-10T00:00:00Z",
            }),
          });
        }
        if (url.includes("/pharmacies/me/dashboard")) {
          return Promise.resolve({
            ok: true,
            json: async () => ({
              pharmacy: {
                id: 1,
                owner_id: 3001,
                name: "Metro Chemists",
                city: "Bengaluru",
                locality: "Indiranagar",
                latitude: 12.97,
                longitude: 77.64,
                size_tier: "large",
                is_verified: true,
                created_at: "2026-01-01T00:00:00Z",
              },
              total_skus: 120,
              total_units: 2400,
              low_stock_count: 4,
              stale_or_unverified_count: 1,
              pending_reservations_count: 2,
              pending_anomalies_count: 1,
              stock_by_category: [{ category: "Analgesic", sku_count: 20, total_units: 500 }],
              low_stock_items: [],
            }),
          });
        }
        if (url.includes("/ml/forecast")) {
          return Promise.resolve({
            ok: true,
            json: async () => [
              {
                pharmacy_id: 1,
                medicine_id: 10,
                brand_name: "Dolo 650",
                model_name: "LinearRegression",
                history: [{ week_start: "2026-12-01", units: 12, is_prediction: false }],
                predictions: [{ week_start: "2026-12-08", units: 14, is_prediction: true }],
                is_prediction: true,
                disclaimer: "AI prediction",
              },
            ],
          });
        }
        return Promise.resolve({
          ok: true,
          json: async () => [
            {
              id: 5,
              pharmacy_id: 1,
              pharmacy_name: "Metro Chemists",
              medicine_id: 10,
              brand_name: "Dolo 650",
              event_date: "2026-12-09",
              anomaly_score: 0.91,
              rule_flags: "sudden_zero_stock",
              severity: "high",
              review_status: "pending",
              created_at: "2026-12-09T00:00:00Z",
            },
          ],
        });
      })
    );

    window.history.pushState({}, "", "/pharmacy/dashboard");
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText(/Metro Chemists — Operations Dashboard/i)).toBeInTheDocument();
    });
    expect(screen.getByText(/AI Prediction \(LinearRegression\) — Estimate Only/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /^Confirm$/i })).toBeInTheDocument();
    window.localStorage.removeItem("medifind_access_token");
  });

  it("renders Shortages page with risk indicator disclaimer", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => ({
          total: 1,
          is_prediction: true,
          disclaimer: "Shortage risk indicator only — not confirmed unavailability.",
          items: [
            {
              id: 1,
              week_start: "2026-12-03",
              region: "Chennai",
              molecule: "Azithromycin",
              category: "Antibiotic",
              risk_score: 0.65,
              risk_level: "high",
              avg_days_of_cover: 1.5,
              sku_stockout_share: 0.3,
              unavailable_search_share: 0.4,
              is_prediction: true,
            },
          ],
        }),
      })
    );

    window.history.pushState({}, "", "/shortages");
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText("Azithromycin")).toBeInTheDocument();
    });
    expect(screen.getByText(/AI Risk Indicator — Never a Guarantee/i)).toBeInTheDocument();
    expect(screen.getByText(/high \(65%\)/i)).toBeInTheDocument();
  });
});
