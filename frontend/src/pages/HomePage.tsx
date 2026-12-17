import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, CheckCircle2, MapPin, Search, ShieldCheck, TrendingUp } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import { authApi } from "../api/client";
import { useAuth } from "../context/AuthContext";

export function HomePage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [heroQuery, setHeroQuery] = useState("");
  const healthQuery = useQuery({
    queryKey: ["health"],
    queryFn: authApi.health,
  });

  function handleHeroSearch(e: React.FormEvent) {
    e.preventDefault();
    const trimmed = heroQuery.trim();
    navigate(trimmed ? `/search?q=${encodeURIComponent(trimmed)}` : "/search");
  }

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
      <div className="rounded-3xl border border-surface-muted bg-surface-card p-8 shadow-warm sm:p-10">
        <div className="flex flex-wrap items-start justify-between gap-6">
          <div className="max-w-2xl">
            <span className="inline-flex items-center gap-2 rounded-full bg-secondary-container px-3.5 py-1 text-xs font-semibold text-on-secondary-container">
              <span className="h-2 w-2 rounded-full bg-primary" aria-hidden="true" />
              AI-Powered Availability &amp; Shortage Intelligence
            </span>
            <h1 className="mt-4 font-display text-3xl font-extrabold tracking-tight text-espresso sm:text-4xl">
              MediWare — Verified Medicine Availability &amp; Shortage Intelligence
            </h1>
            <p className="mt-3 text-base leading-relaxed text-espresso-muted">
              Connecting patients with nearby pharmacies using verified stock timestamps, typo-tolerant
              semantic search, and AI-powered demand &amp; local shortage risk indicators.
            </p>
          </div>

          <div className="rounded-2xl border border-surface-muted bg-surface-alt px-4 py-3 text-sm">
            <div className="text-xs font-semibold uppercase tracking-wider text-espresso-muted">
              Backend API Status
            </div>
            {healthQuery.isLoading ? (
              <span className="mt-1 inline-block text-espresso-muted">Checking...</span>
            ) : healthQuery.isError ? (
              <span className="mt-1 inline-flex items-center gap-1.5 rounded-full bg-status-unavailable-bg px-2.5 py-0.5 text-xs font-semibold text-status-unavailable">
                Offline
              </span>
            ) : (
              <span className="mt-1 inline-flex items-center gap-1.5 rounded-full bg-status-available-bg px-2.5 py-0.5 text-xs font-semibold text-status-available">
                <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                Connected ({healthQuery.data?.database})
              </span>
            )}
          </div>
        </div>

        <form onSubmit={handleHeroSearch} className="mt-7 max-w-2xl">
          <div className="flex flex-col gap-2 rounded-3xl border border-surface-muted bg-surface-alt p-2 shadow-sm sm:flex-row sm:items-center sm:rounded-full">
            <div className="flex flex-1 items-center gap-2.5 px-3">
              <Search className="h-4 w-4 shrink-0 text-primary" aria-hidden="true" />
              <input
                type="search"
                value={heroQuery}
                onChange={(e) => setHeroQuery(e.target.value)}
                placeholder="Search brand or generic medicine (e.g., Paracetamol, Dolo 650)"
                aria-label="Quick medicine search"
                className="w-full bg-transparent py-2 text-sm text-espresso placeholder:text-espresso-muted/70 focus:outline-none"
              />
            </div>
            <button
              type="submit"
              className="inline-flex items-center justify-center gap-2 rounded-full bg-primary px-6 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-primary-dark"
            >
              Find Stock
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>
        </form>

        {user ? (
          <div className="mt-6 rounded-2xl border border-surface-muted bg-secondary-container/70 p-5">
            <h2 className="font-display text-base font-bold text-espresso">
              Signed in as {user.full_name} ({user.role})
            </h2>
            <p className="mt-1 text-sm text-espresso-muted">
              Email: {user.email}
              {user.city ? ` • City: ${user.city}` : ""}
              {user.pharmacy ? ` • Pharmacy: ${user.pharmacy.name} (${user.pharmacy.locality})` : ""}
            </p>
          </div>
        ) : (
          <div className="mt-6 flex flex-wrap gap-3">
            <Link
              to="/search"
              className="rounded-full bg-primary px-5 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-primary-dark"
            >
              Search Medicines
            </Link>
            <Link
              to="/register"
              className="rounded-full border border-primary/40 bg-surface-card px-5 py-2.5 text-sm font-semibold text-primary transition-colors hover:bg-primary-container"
            >
              Get Started
            </Link>
            <Link
              to="/login"
              className="rounded-full border border-surface-muted bg-surface-alt px-5 py-2.5 text-sm font-semibold text-espresso transition-colors hover:bg-secondary-container"
            >
              Sign in
            </Link>
          </div>
        )}
      </div>

      <div className="mt-8 grid grid-cols-1 gap-6 md:grid-cols-3">
        <div className="rounded-2xl border border-surface-muted bg-surface-card p-6 shadow-warm">
          <div className="inline-flex rounded-2xl bg-primary-container p-3 text-primary">
            <MapPin className="h-6 w-6" aria-hidden="true" />
          </div>
          <h3 className="mt-4 font-display text-lg font-bold text-espresso">
            Verified Nearby Availability
          </h3>
          <p className="mt-1.5 text-sm leading-relaxed text-espresso-muted">
            Separates freshly synced stock from stale or unverified listings with distance and price sorting.
          </p>
        </div>
        <div className="rounded-2xl border border-surface-muted bg-surface-card p-6 shadow-warm">
          <div className="inline-flex rounded-2xl bg-secondary-container p-3 text-on-secondary-container">
            <ShieldCheck className="h-6 w-6" aria-hidden="true" />
          </div>
          <h3 className="mt-4 font-display text-lg font-bold text-espresso">
            Pharmacy-Confirmed Reservations
          </h3>
          <p className="mt-1.5 text-sm leading-relaxed text-espresso-muted">
            Reservations remain pending until explicitly accepted by the pharmacist; stock updates on completion.
          </p>
        </div>
        <div className="rounded-2xl border border-surface-muted bg-surface-card p-6 shadow-warm">
          <div className="inline-flex rounded-2xl bg-status-available-bg p-3 text-status-available">
            <TrendingUp className="h-6 w-6" aria-hidden="true" />
          </div>
          <h3 className="mt-4 font-display text-lg font-bold text-espresso">
            AI Shortage &amp; Anomaly Signals
          </h3>
          <p className="mt-1.5 text-sm leading-relaxed text-espresso-muted">
            Time-series demand forecasts, IsolationForest stock anomaly alerts, and regional risk indicators.
          </p>
        </div>
      </div>
    </div>
  );
}
