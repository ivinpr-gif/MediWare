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
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-8">
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <h1 className="text-2xl font-bold text-slate-900">Find Medicines Near You</h1>
        <p className="mt-1 text-sm text-slate-600">
          Search by brand name, generic molecule, or strength with typo tolerance and semantic matching.
        </p>

        <form onSubmit={handleSubmit} className="mt-4 space-y-3">
          <div className="flex flex-col gap-3 sm:flex-row">
            <div className="relative flex-1">
              <Search
                className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-slate-400"
                aria-hidden="true"
              />
              <input
                type="search"
                aria-label="Search medicines"
                value={inputQuery}
                onChange={(e) => setInputQuery(e.target.value)}
                placeholder="Try e.g. Paracetmol, Dolo 650, Metformin 500..."
                className="w-full rounded-xl border border-slate-300 py-2.5 pl-9 pr-4 text-sm focus:border-brand-500 focus:outline-none"
              />
            </div>
            <button
              type="submit"
              className="rounded-xl bg-brand-600 px-6 py-2.5 text-sm font-semibold text-white hover:bg-brand-700"
            >
              Search
            </button>
          </div>

          <div className="flex flex-wrap items-center gap-3 text-xs">
            <select
              aria-label="City filter"
              value={city}
              onChange={(e) => handleCityChange(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-slate-700"
            >
              <option value="">All Cities</option>
              <option value="Bengaluru">Bengaluru</option>
              <option value="Chennai">Chennai</option>
              <option value="Hyderabad">Hyderabad</option>
            </select>

            <button
              type="button"
              onClick={useBrowserLocation}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-3 py-1.5 text-slate-700 hover:bg-slate-50"
            >
              <Compass className="h-3.5 w-3.5 text-brand-600" aria-hidden="true" />
              Use my GPS
            </button>

            <select
              aria-label="Distance radius"
              value={radiusKm}
              onChange={(e) => setRadiusKm(e.target.value)}
              disabled={!coords}
              className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-slate-700 disabled:opacity-50"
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
              className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-slate-700"
            >
              <option value="relevance">Sort: Relevance</option>
              <option value="distance">Sort: Nearest Distance</option>
              <option value="price">Sort: Lowest Price</option>
            </select>
          </div>
        </form>

        {searchQuery.data?.did_you_mean && (
          <div className="mt-4 flex flex-wrap items-center gap-2 rounded-lg border border-brand-200 bg-brand-50 px-3.5 py-2 text-sm text-brand-900">
            <Sparkles className="h-4 w-4 text-brand-600" aria-hidden="true" />
            <span>Did you mean:</span>
            <button
              type="button"
              onClick={() => runSearch(searchQuery.data!.did_you_mean!)}
              className="font-semibold text-brand-700 underline hover:text-brand-900"
            >
              {searchQuery.data.did_you_mean}
            </button>
          </div>
        )}
      </div>

      {searchQuery.isLoading && (
        <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
          Running normalization, fuzzy matching, and semantic ranking...
        </div>
      )}

      {searchQuery.data && (
        <div className="space-y-4">
          <div className="flex items-center justify-between text-xs text-slate-600">
            <span>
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
                  className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
                >
                  <div>
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <h2 className="text-base font-semibold text-slate-900">{item.brand_name}</h2>
                        <p className="text-xs text-slate-600">
                          {item.generic_name || "Generic N/A"} {item.strength || ""} •{" "}
                          {item.dosage_form || "item"} • {item.manufacturer}
                        </p>
                      </div>
                      <span className="shrink-0 rounded-full bg-brand-50 px-2.5 py-0.5 text-xs font-semibold text-brand-700">
                        {Math.round(item.confidence_score * 100)}% ({item.match_stage})
                      </span>
                    </div>

                    <div className="mt-3 flex flex-wrap gap-2 text-xs">
                      {item.category && (
                        <span className="rounded bg-slate-100 px-2 py-0.5 text-slate-700">
                          {item.category}
                        </span>
                      )}
                      {item.available_pharmacies_count > 0 ? (
                        <span className="rounded bg-emerald-50 px-2 py-0.5 font-medium text-emerald-700">
                          {item.available_pharmacies_count} pharmacies in stock
                          {item.min_price_inr ? ` • from ₹${item.min_price_inr.toFixed(2)}` : ""}
                        </span>
                      ) : (
                        <span className="rounded bg-slate-100 px-2 py-0.5 text-slate-500">
                          No live pharmacy stock in filter
                        </span>
                      )}
                      {item.nearest_distance_km !== null && item.nearest_distance_km !== undefined && (
                        <span className="inline-flex items-center gap-1 rounded bg-blue-50 px-2 py-0.5 text-blue-700">
                          <MapPin className="h-3 w-3" aria-hidden="true" />
                          {item.nearest_distance_km} km away
                        </span>
                      )}
                    </div>
                  </div>

                  <div className="mt-4 border-t border-slate-100 pt-3">
                    <Link
                      to={`/medicines/${item.id}${qs.toString() ? `?${qs.toString()}` : ""}`}
                      className="inline-flex w-full items-center justify-center rounded-lg bg-brand-600 px-4 py-2 text-xs font-semibold text-white hover:bg-brand-700"
                    >
                      Check Pharmacy Availability &amp; Map
                    </Link>
                  </div>
                </div>
              );
            })}
          </div>

          {searchQuery.data.results.length === 0 && (
            <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-600">
              No matching medicines found for &ldquo;{searchQuery.data.query}&rdquo;.{" "}
              {searchQuery.data.safety_notice}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
