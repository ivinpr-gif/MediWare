import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Compass, MapPin, Search, Sparkles } from "lucide-react";
import { Link, useSearchParams } from "react-router-dom";
import { searchApi } from "../api/client";

const CITY_CENTERS: Record<string, { lat: number; lng: number }> = {
  Bengaluru: { lat: 12.9716, lng: 77.6412 },
  Chennai: { lat: 13.0827, lng: 80.2707 },
  Hyderabad: { lat: 17.385, lng: 78.4867 },
};

export function SearchPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const initialQ = searchParams.get("q") || "";

  const [inputQuery, setInputQuery] = useState(initialQ);
  const [activeQuery, setActiveQuery] = useState(initialQ);
  const [city, setCity] = useState<string>(searchParams.get("city") || "");
  const [radiusKm, setRadiusKm] = useState<string>(searchParams.get("radius") || "");
  const [sortBy, setSortBy] = useState<"relevance" | "distance" | "price">("relevance");
  const [coords, setCoords] = useState<{ lat: number; lng: number } | undefined>(() => {
    const c = searchParams.get("city");
    return c && CITY_CENTERS[c] ? CITY_CENTERS[c] : undefined;
  });

  const searchQuery = useQuery({
    queryKey: ["medicine-search", activeQuery, city, coords?.lat, coords?.lng, radiusKm, sortBy],
    queryFn: () =>
      searchApi.searchMedicines({
        q: activeQuery,
        city: city || undefined,
        lat: coords?.lat,
        lng: coords?.lng,
        radius_km: radiusKm ? Number(radiusKm) : undefined,
        sort_by: sortBy,
      }),
    enabled: activeQuery.trim().length > 0,
  });

  function runSearch(queryText: string) {
    const trimmed = queryText.trim();
    if (!trimmed) return;
    setInputQuery(trimmed);
    setActiveQuery(trimmed);
    const next = new URLSearchParams();
    next.set("q", trimmed);
    if (city) next.set("city", city);
    if (radiusKm) next.set("radius", radiusKm);
    setSearchParams(next);
  }

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    runSearch(inputQuery);
  }

  function handleCityChange(nextCity: string) {
    setCity(nextCity);
    if (nextCity && CITY_CENTERS[nextCity]) {
      setCoords(CITY_CENTERS[nextCity]);
    } else {
      setCoords(undefined);
    }
  }

  function useBrowserLocation() {
    if (!navigator.geolocation) return;
    navigator.geolocation.getCurrentPosition((pos) => {
      setCity("");
      setCoords({
        lat: Number(pos.coords.latitude.toFixed(6)),
        lng: Number(pos.coords.longitude.toFixed(6)),
      });
    });
  }

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6">
      <div className="rounded-3xl border border-surface-muted bg-surface-card p-6 shadow-warm sm:p-8">
        <h1 className="font-display text-2xl font-bold text-espresso sm:text-3xl">
          Find Medicines Near You
        </h1>
        <p className="mt-1.5 text-sm text-espresso-muted">
          Search by brand name, generic molecule, or strength with typo tolerance and semantic matching.
        </p>

        <form onSubmit={handleSubmit} className="mt-5 space-y-3.5">
          <div className="flex flex-col gap-3 sm:flex-row">
            <div className="relative flex-1">
              <Search
                className="pointer-events-none absolute left-4 top-3 h-4 w-4 text-primary"
                aria-hidden="true"
              />
              <input
                type="search"
                aria-label="Search medicines"
                value={inputQuery}
                onChange={(e) => setInputQuery(e.target.value)}
                placeholder="Try e.g. Paracetmol, Dolo 650, Metformin 500..."
                className="w-full rounded-full border border-outline-warm bg-surface-alt py-2.5 pl-10 pr-4 text-sm text-espresso placeholder:text-espresso-muted/70 focus:border-primary focus:bg-surface-card focus:outline-none focus:ring-2 focus:ring-primary/15"
              />
            </div>
            <button
              type="submit"
              className="rounded-full bg-primary px-7 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-primary-dark"
            >
              Search
            </button>
          </div>

          <div className="flex flex-wrap items-center gap-2.5 text-xs">
            <select
              aria-label="City filter"
              value={city}
              onChange={(e) => handleCityChange(e.target.value)}
              className="rounded-full border border-surface-muted bg-surface-alt px-3.5 py-1.5 font-medium text-espresso focus:border-primary focus:outline-none"
            >
              <option value="">All Cities</option>
              <option value="Bengaluru">Bengaluru</option>
              <option value="Chennai">Chennai</option>
              <option value="Hyderabad">Hyderabad</option>
            </select>

            <button
              type="button"
              onClick={useBrowserLocation}
              className="inline-flex items-center gap-1.5 rounded-full border border-surface-muted bg-surface-alt px-3.5 py-1.5 font-medium text-espresso transition-colors hover:bg-secondary-container"
            >
              <Compass className="h-3.5 w-3.5 text-primary" aria-hidden="true" />
              Use my GPS
            </button>

            <select
              aria-label="Distance radius"
              value={radiusKm}
              onChange={(e) => setRadiusKm(e.target.value)}
              disabled={!coords}
              className="rounded-full border border-surface-muted bg-surface-alt px-3.5 py-1.5 font-medium text-espresso disabled:opacity-50"
            >
              <option value="">Any Distance</option>
              <option value="3">Within 3 km</option>
              <option value="5">Within 5 km</option>
              <option value="10">Within 10 km</option>
              <option value="25">Within 25 km</option>
            </select>

            <select
              aria-label="Sort results by"
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value as "relevance" | "distance" | "price")}
              className="rounded-full border border-surface-muted bg-surface-alt px-3.5 py-1.5 font-medium text-espresso"
            >
              <option value="relevance">Sort: Relevance</option>
              <option value="distance">Sort: Nearest Distance</option>
              <option value="price">Sort: Lowest Price</option>
            </select>
          </div>
        </form>

        {searchQuery.data?.did_you_mean && (
          <div className="mt-4 flex flex-wrap items-center gap-2 rounded-2xl border border-secondary/40 bg-secondary-container px-4 py-2.5 text-sm text-on-secondary-container">
            <Sparkles className="h-4 w-4 text-primary" aria-hidden="true" />
            <span>Did you mean:</span>
            <button
              type="button"
              onClick={() => runSearch(searchQuery.data!.did_you_mean!)}
              className="font-semibold text-primary underline hover:text-primary-dark"
            >
              {searchQuery.data.did_you_mean}
            </button>
          </div>
        )}
      </div>

      {searchQuery.isLoading && (
        <div className="rounded-2xl border border-surface-muted bg-surface-card p-8 text-center text-sm text-espresso-muted shadow-warm">
          Running normalization, fuzzy matching, and semantic ranking...
        </div>
      )}

      {searchQuery.data && (
        <div className="space-y-4">
          <div className="flex items-center justify-between text-xs font-medium text-espresso-muted">
            <span className="tabular-nums">
              Showing {searchQuery.data.results.length} of {searchQuery.data.total_candidates} matched
              catalogue entries
            </span>
          </div>

          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {searchQuery.data.results.map((item) => {
              const qs = new URLSearchParams();
              if (city) qs.set("city", city);
              if (coords) {
                qs.set("lat", String(coords.lat));
                qs.set("lng", String(coords.lng));
              }
              if (radiusKm) qs.set("radius_km", radiusKm);

              return (
                <div
                  key={item.id}
                  className="flex flex-col justify-between rounded-2xl border border-surface-muted bg-surface-card p-5 shadow-warm transition-colors hover:border-primary/30"
                >
                  <div>
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <h2 className="font-display text-base font-bold text-espresso">
                          {item.brand_name}
                        </h2>
                        <p className="mt-0.5 text-xs text-espresso-muted">
                          {item.generic_name || "Generic N/A"} {item.strength || ""} •{" "}
                          {item.dosage_form || "item"} • {item.manufacturer}
                        </p>
                      </div>
                      <span className="shrink-0 rounded-full bg-primary-container px-2.5 py-0.5 text-xs font-semibold tabular-nums text-primary">
                        {Math.round(item.confidence_score * 100)}% ({item.match_stage})
                      </span>
                    </div>

                    <div className="mt-3 flex flex-wrap gap-2 text-xs">
                      {item.category && (
                        <span className="rounded-full bg-surface-alt px-2.5 py-0.5 text-espresso-muted">
                          {item.category}
                        </span>
                      )}
                      {item.available_pharmacies_count > 0 ? (
                        <span className="rounded-full bg-status-available-bg px-2.5 py-0.5 font-semibold tabular-nums text-status-available">
                          {item.available_pharmacies_count} pharmacies in stock
                          {item.min_price_inr ? ` • from ₹${item.min_price_inr.toFixed(2)}` : ""}
                        </span>
                      ) : (
                        <span className="rounded-full bg-surface-alt px-2.5 py-0.5 text-espresso-muted">
                          No live pharmacy stock in filter
                        </span>
                      )}
                      {item.nearest_distance_km !== null && item.nearest_distance_km !== undefined && (
                        <span className="inline-flex items-center gap-1 rounded-full bg-secondary-container px-2.5 py-0.5 font-medium tabular-nums text-on-secondary-container">
                          <MapPin className="h-3 w-3 text-primary" aria-hidden="true" />
                          {item.nearest_distance_km} km away
                        </span>
                      )}
                    </div>
                  </div>

                  <div className="mt-4 border-t border-surface-muted pt-3">
                    <Link
                      to={`/medicines/${item.id}${qs.toString() ? `?${qs.toString()}` : ""}`}
                      className="inline-flex w-full items-center justify-center rounded-full bg-primary px-4 py-2 text-xs font-semibold text-white transition-colors hover:bg-primary-dark"
                    >
                      Check Pharmacy Availability &amp; Map
                    </Link>
                  </div>
                </div>
              );
            })}
          </div>

          {searchQuery.data.results.length === 0 && (
            <div className="rounded-2xl border border-surface-muted bg-surface-card p-8 text-center text-sm text-espresso-muted shadow-warm">
              No matching medicines found for &ldquo;{searchQuery.data.query}&rdquo;.{" "}
              {searchQuery.data.safety_notice}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
