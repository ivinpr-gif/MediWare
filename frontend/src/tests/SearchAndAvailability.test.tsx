import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import App from "../App";

vi.mock("../components/AvailabilityMap", () => ({
  AvailabilityMap: () => <div data-testid="availability-map">Mocked Leaflet Map</div>,
}));

describe("Customer Search & Availability UI", () => {
  it("shows Did-You-Mean suggestion on typo query and renders ranked candidates", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => ({
          query: "Paracetmol",
          normalized_query: "paracetmol",
          did_you_mean: "paracetamol",
          suggestions: ["paracetamol"],
          total_candidates: 1,
          safety_notice: "Please consult a doctor or pharmacist before using any alternative.",
          results: [
            {
              id: 1,
              brand_name: "Dolo 650 Tablet",
              generic_name: "Paracetamol",
              strength: "650mg",
              dosage_form: "tablet",
              manufacturer: "Micro Labs",
              category: "Analgesic / Antipyretic",
              is_discontinued: false,
              confidence_score: 0.94,
              fuzzy_score: 95,
              semantic_score: 0.89,
              match_stage: "fuzzy",
              available_pharmacies_count: 5,
              min_price_inr: 29.5,
              nearest_distance_km: 1.4,
            },
          ],
        }),
      })
    );

    window.history.pushState({}, "", "/search");
    render(<App />);

    const input = screen.getByLabelText(/Search medicines/i);
    fireEvent.change(input, { target: { value: "Paracetmol" } });
    fireEvent.click(screen.getByRole("button", { name: /^Search$/i }));

    await waitFor(() => {
      expect(screen.getByText(/Did you mean:/i)).toBeInTheDocument();
    });
    expect(screen.getByRole("button", { name: "paracetamol" })).toBeInTheDocument();
    expect(screen.getByText("Dolo 650 Tablet")).toBeInTheDocument();
    expect(screen.getByText(/94% \(fuzzy\)/i)).toBeInTheDocument();
  });

  it("separates Confirmed Available, Stale / Unverified, and Out of Stock listings", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => ({
          medicine: {
            id: 1,
            brand_name: "Dolo 650 Tablet",
            generic_name: "Paracetamol",
            strength: "650mg",
            dosage_form: "tablet",
            manufacturer: "Micro Labs",
            is_discontinued: false,
          },
          staleness_threshold_hours: 48,
          safety_notice: "Please consult a doctor or pharmacist before using any alternative.",
          confirmed_available: [
            {
              inventory_item_id: 10,
              pharmacy_id: 1,
              pharmacy_name: "Metro Chemists",
              city: "Bengaluru",
              locality: "Indiranagar",
              latitude: 12.97,
              longitude: 77.64,
              is_pharmacy_verified: true,
              quantity: 20,
              selling_price_inr: 30.0,
              last_updated: "2026-12-10T18:00:00Z",
              verification_status: "verified",
              distance_km: 1.2,
            },
          ],
          stale_unverified: [
            {
              inventory_item_id: 11,
              pharmacy_id: 2,
              pharmacy_name: "Old Update Medicals",
              city: "Bengaluru",
              locality: "Koramangala",
              latitude: 12.93,
              longitude: 77.62,
              is_pharmacy_verified: false,
              quantity: 5,
              selling_price_inr: 31.0,
              last_updated: "2026-12-01T10:00:00Z",
              verification_status: "stale",
              distance_km: 4.1,
            },
          ],
          out_of_stock: [
            {
              inventory_item_id: 12,
              pharmacy_id: 3,
              pharmacy_name: "Zero Pharmacy",
              city: "Bengaluru",
              locality: "HSR",
              latitude: 12.91,
              longitude: 77.64,
              is_pharmacy_verified: true,
              quantity: 0,
              selling_price_inr: 32.0,
              last_updated: "2026-12-10T18:00:00Z",
              verification_status: "verified",
              distance_km: 6.0,
            },
          ],
        }),
      })
    );

    window.history.pushState({}, "", "/medicines/1");
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText(/Confirmed Available \(1\)/i)).toBeInTheDocument();
    });
    expect(screen.getByText(/Stale \/ Unverified \(1\)/i)).toBeInTheDocument();
    expect(screen.getByText(/Out of Stock \(1\)/i)).toBeInTheDocument();
    expect(screen.getByTestId("availability-map")).toBeInTheDocument();
    expect(screen.getByText("Metro Chemists")).toBeInTheDocument();
    expect(screen.getByText("Old Update Medicals")).toBeInTheDocument();
    expect(screen.getByText("Zero Pharmacy")).toBeInTheDocument();
  });
});
