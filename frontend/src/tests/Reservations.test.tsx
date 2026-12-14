import { render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import App from "../App";

describe("Reservation Workflow UI", () => {
  it("shows Awaiting Pharmacy Confirmation badge on customer reservations", async () => {
    window.localStorage.setItem("medifind_access_token", "fake-jwt");
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation((url: string) => {
        if (url.includes("/auth/me")) {
          return Promise.resolve({
            ok: true,
            json: async () => ({
              id: 1,
              email: "cust@medifind.org",
              full_name: "Asha Customer",
              role: "customer",
              is_active: true,
              created_at: "2026-12-10T00:00:00Z",
            }),
          });
        }
        return Promise.resolve({
          ok: true,
          json: async () => ({
            total: 1,
            items: [
              {
                id: 42,
                customer_id: 1,
                customer_name: "Asha Customer",
                pharmacy_id: 1,
                pharmacy_name: "Metro Chemists",
                pharmacy_locality: "Indiranagar",
                pharmacy_city: "Bengaluru",
                medicine_id: 10,
                brand_name: "Dolo 650 Tablet",
                generic_name: "Paracetamol",
                strength: "650mg",
                selling_price_inr: 30.0,
                quantity: 2,
                status: "requested",
                confirmation_note: "Awaiting pharmacy confirmation — not yet confirmed.",
                distance_km: 1.5,
                requested_at: "2026-12-11T09:00:00Z",
              },
            ],
          }),
        });
      })
    );

    window.history.pushState({}, "", "/reservations");
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText(/Requested \(Awaiting Pharmacy Confirmation\)/i)).toBeInTheDocument();
    });
    expect(screen.getByText("Dolo 650 Tablet")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Cancel Request/i })).toBeInTheDocument();
    window.localStorage.removeItem("medifind_access_token");
  });

  it("renders Accept and Reject buttons for pharmacy owner on pending requests", async () => {
    window.localStorage.setItem("medifind_access_token", "fake-owner-jwt");
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation((url: string) => {
        if (url.includes("/auth/me")) {
          return Promise.resolve({
            ok: true,
            json: async () => ({
              id: 3001,
              email: "owner3001@medifind.org",
              full_name: "Owner",
              role: "pharmacy_owner",
              is_active: true,
              created_at: "2026-12-10T00:00:00Z",
            }),
          });
        }
        return Promise.resolve({
          ok: true,
          json: async () => ({
            total: 1,
            items: [
              {
                id: 99,
                customer_id: 1,
                customer_name: "Asha Customer",
                pharmacy_id: 1,
                pharmacy_name: "Metro Chemists",
                pharmacy_locality: "Indiranagar",
                pharmacy_city: "Bengaluru",
                medicine_id: 10,
                brand_name: "Augmentin 625 Duo Tablet",
                quantity: 1,
                status: "requested",
                confirmation_note: "Awaiting pharmacy confirmation — not yet confirmed.",
                requested_at: "2026-12-11T09:00:00Z",
              },
            ],
          }),
        });
      })
    );

    window.history.pushState({}, "", "/pharmacy/reservations");
    render(<App />);

    await waitFor(() => {
      expect(screen.getByRole("button", { name: /^Accept$/i })).toBeInTheDocument();
    });
    expect(screen.getByRole("button", { name: /^Reject$/i })).toBeInTheDocument();
    window.localStorage.removeItem("medifind_access_token");
  });
});
