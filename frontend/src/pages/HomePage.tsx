import { useQuery } from "@tanstack/react-query";
import { CheckCircle2, MapPin, ShieldCheck, TrendingUp } from "lucide-react";
import { Link } from "react-router-dom";
import { authApi } from "../api/client";
import { useAuth } from "../context/AuthContext";

export function HomePage() {
  const { user } = useAuth();
  const healthQuery = useQuery({
    queryKey: ["health"],
    queryFn: authApi.health,
  });

  return (
    <div className="mx-auto max-w-6xl px-4 py-10">
      <div className="rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <span className="inline-flex items-center gap-1.5 rounded-full bg-brand-50 px-3 py-1 text-xs font-semibold text-brand-700">
              AI-Powered Availability &amp; Shortage Intelligence
            </span>
            <h1 className="mt-3 text-3xl font-bold tracking-tight text-slate-900">
              MediWare — Verified Medicine Availability &amp; Shortage Intelligence
            </h1>
            <p className="mt-2 max-w-2xl text-slate-600">
              Connecting patients with nearby pharmacies using verified stock timestamps, typo-tolerant
              semantic search, and AI-powered demand &amp; local shortage risk indicators.
            </p>
          </div>

          <div className="rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm">
            <div className="font-semibold text-slate-700">Backend API Status</div>
            {healthQuery.isLoading ? (
              <span className="text-slate-500">Checking...</span>
            ) : healthQuery.isError ? (
              <span className="text-red-600">Offline</span>
            ) : (
              <span className="inline-flex items-center gap-1.5 font-medium text-emerald-700">
                <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                Connected ({healthQuery.data?.database})
              </span>
            )}
          </div>
        </div>

        {user ? (
          <div className="mt-6 rounded-xl border border-brand-100 bg-brand-50/50 p-5">
            <h2 className="text-base font-semibold text-brand-900">
              Signed in as {user.full_name} ({user.role})
            </h2>
            <p className="mt-1 text-sm text-slate-700">
              Email: {user.email}
              {user.city ? ` • City: ${user.city}` : ""}
              {user.pharmacy ? ` • Pharmacy: ${user.pharmacy.name} (${user.pharmacy.locality})` : ""}
            </p>
          </div>
        ) : (
          <div className="mt-6 flex flex-wrap gap-3">
            <Link
              to="/search"
              className="rounded-lg bg-brand-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-brand-700"
            >
              Search Medicines
            </Link>
            <Link
              to="/register"
              className="rounded-lg border border-brand-600 bg-white px-5 py-2.5 text-sm font-semibold text-brand-700 hover:bg-brand-50"
            >
              Get Started
            </Link>
            <Link
              to="/login"
              className="rounded-lg border border-slate-300 bg-white px-5 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50"
            >
              Sign in
            </Link>
          </div>
        )}
      </div>

      <div className="mt-8 grid grid-cols-1 gap-6 md:grid-cols-3">
        <div className="rounded-xl border border-slate-200 bg-white p-6">
          <MapPin className="h-6 w-6 text-brand-600" aria-hidden="true" />
          <h3 className="mt-3 font-semibold text-slate-900">Verified Nearby Availability</h3>
          <p className="mt-1 text-sm text-slate-600">
            Separates freshly synced stock from stale or unverified listings with distance and price sorting.
          </p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-6">
          <ShieldCheck className="h-6 w-6 text-brand-600" aria-hidden="true" />
          <h3 className="mt-3 font-semibold text-slate-900">Pharmacy-Confirmed Reservations</h3>
          <p className="mt-1 text-sm text-slate-600">
            Reservations remain pending until explicitly accepted by the pharmacist; stock updates on completion.
          </p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-6">
          <TrendingUp className="h-6 w-6 text-brand-600" aria-hidden="true" />
          <h3 className="mt-3 font-semibold text-slate-900">AI Shortage &amp; Anomaly Signals</h3>
          <p className="mt-1 text-sm text-slate-600">
            Time-series demand forecasts, IsolationForest stock anomaly alerts, and regional risk indicators.
          </p>
        </div>
      </div>
    </div>
  );
}
