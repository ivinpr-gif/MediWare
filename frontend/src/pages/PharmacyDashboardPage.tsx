import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, BarChart3, Check, RefreshCw, TrendingUp, X } from "lucide-react";
import { Link } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { dashboardApi } from "../api/client";
import { useAuth } from "../context/AuthContext";

export function PharmacyDashboardPage() {
  const { user, token } = useAuth();
  const queryClient = useQueryClient();
  const [selectedMedIdx, setSelectedMedIdx] = useState(0);

  const dashQuery = useQuery({
    queryKey: ["pharmacy-dashboard"],
    queryFn: () => dashboardApi.getPharmacyDashboard(token!),
    enabled: Boolean(token && user?.role === "pharmacy_owner"),
  });

  const forecastQuery = useQuery({
    queryKey: ["pharmacy-forecast"],
    queryFn: () => dashboardApi.getForecast(token!),
    enabled: Boolean(token && user?.role === "pharmacy_owner"),
  });

  const anomaliesQuery = useQuery({
    queryKey: ["pharmacy-anomalies"],
    queryFn: () => dashboardApi.listAnomalies(token!, "pending"),
    enabled: Boolean(token && user?.role === "pharmacy_owner"),
  });

  const scanMutation = useMutation({
    mutationFn: () => dashboardApi.scanAnomalies(token!),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["pharmacy-anomalies"] });
      queryClient.invalidateQueries({ queryKey: ["pharmacy-dashboard"] });
    },
  });

  const reviewMutation = useMutation({
    mutationFn: ({ id, status }: { id: number; status: "confirmed" | "dismissed" }) =>
      dashboardApi.reviewAnomaly(token!, id, status),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["pharmacy-anomalies"] });
      queryClient.invalidateQueries({ queryKey: ["pharmacy-dashboard"] });
    },
  });

  if (!user || user.role !== "pharmacy_owner") {
    return (
      <div className="mx-auto mt-10 max-w-2xl rounded-xl border border-amber-200 bg-amber-50 p-6 text-amber-900">
        Please sign in as a <strong>pharmacy_owner</strong> to access the Pharmacy Dashboard.
      </div>
    );
  }

  const dash = dashQuery.data;
  const forecasts = forecastQuery.data ?? [];
  const activeForecast = forecasts[selectedMedIdx] ?? forecasts[0];
  const forecastChartData = activeForecast
    ? [
        ...activeForecast.history.map((h) => ({
          week: h.week_start,
          historical: h.units,
          predicted: null as number | null,
        })),
        ...activeForecast.predictions.map((p) => ({
          week: p.week_start,
          historical: null as number | null,
          predicted: p.units,
        })),
      ]
    : [];

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            {dash?.pharmacy.name ?? "Pharmacy"} — Operations Dashboard
          </h1>
          <p className="text-sm text-slate-600">
            Live stock health, AI demand forecasts, and stock anomaly review alerts.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link
            to="/pharmacy/inventory"
            className="rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            Manage Inventory
          </Link>
          <Link
            to="/pharmacy/reservations"
            className="rounded-lg bg-brand-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-brand-700"
          >
            Reservation Queue ({dash?.pending_reservations_count ?? 0})
          </Link>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="text-xs font-medium text-slate-500">Tracked SKUs</div>
          <div className="mt-1 text-2xl font-bold text-slate-900">{dash?.total_skus ?? "-"}</div>
          <div className="text-xs text-slate-500">{dash?.total_units ?? 0} total packs</div>
        </div>
        <div className="rounded-xl border border-amber-200 bg-amber-50/40 p-4 shadow-sm">
          <div className="text-xs font-medium text-amber-800">Low Stock (&le;10)</div>
          <div className="mt-1 text-2xl font-bold text-amber-900">{dash?.low_stock_count ?? "-"}</div>
          <div className="text-xs text-amber-700">Needs restock review</div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="text-xs font-medium text-slate-500">Pending Reservations</div>
          <div className="mt-1 text-2xl font-bold text-brand-700">
            {dash?.pending_reservations_count ?? "-"}
          </div>
          <div className="text-xs text-slate-500">Awaiting your confirmation</div>
        </div>
        <div className="rounded-xl border border-red-200 bg-red-50/40 p-4 shadow-sm">
          <div className="text-xs font-medium text-red-800">Pending Anomalies</div>
          <div className="mt-1 text-2xl font-bold text-red-900">
            {dash?.pending_anomalies_count ?? "-"}
          </div>
          <div className="text-xs text-red-700">Flagged by ML + rules</div>
        </div>
      </div>

      {/* Charts Grid */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="flex items-center gap-2 text-base font-semibold text-slate-900">
            <BarChart3 className="h-5 w-5 text-brand-600" aria-hidden="true" />
            Stock Units by Category
          </h2>
          <div className="mt-4 h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={dash?.stock_by_category ?? []}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="category" tick={{ fontSize: 10 }} interval={0} angle={-15} textAnchor="end" height={55} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="total_units" name="Units" fill="#0d9488" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>

        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="flex items-center gap-2 text-base font-semibold text-slate-900">
                <TrendingUp className="h-5 w-5 text-brand-600" aria-hidden="true" />
                Weekly Demand Forecast
              </h2>
              <span className="inline-block rounded bg-indigo-50 px-2 py-0.5 text-[11px] font-semibold text-indigo-700">
                AI Prediction ({activeForecast?.model_name ?? "ML"}) — Estimate Only, Not a Guarantee
              </span>
            </div>
            {forecasts.length > 0 && (
              <select
                aria-label="Select medicine for forecast"
                value={selectedMedIdx}
                onChange={(e) => setSelectedMedIdx(Number(e.target.value))}
                className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs"
              >
                {forecasts.map((f, idx) => (
                  <option key={f.medicine_id} value={idx}>
                    {f.brand_name}
                  </option>
                ))}
              </select>
            )}
          </div>

          <div className="mt-4 h-60 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={forecastChartData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="week" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <Line type="monotone" dataKey="historical" name="Historical Units" stroke="#0f172a" strokeWidth={2} />
                <Line
                  type="monotone"
                  dataKey="predicted"
                  name="Predicted Units (AI)"
                  stroke="#0d9488"
                  strokeDasharray="5 5"
                  strokeWidth={2}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </section>
      </div>

      {/* Low Stock Watchlist + Anomaly Queue */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="text-base font-semibold text-slate-900">Low Stock Watchlist</h2>
          <div className="mt-3 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 text-slate-500">
                <tr>
                  <th scope="col" className="py-2 pr-3">Medicine</th>
                  <th scope="col" className="py-2 pr-3">Qty</th>
                  <th scope="col" className="py-2">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {dash?.low_stock_items.map((item) => (
                  <tr key={item.id}>
                    <td className="py-2 pr-3 font-medium text-slate-800">{item.brand_name}</td>
                    <td className="py-2 pr-3 font-semibold text-amber-700">{item.quantity}</td>
                    <td className="py-2 uppercase text-slate-500">{item.verification_status}</td>
                  </tr>
                ))}
                {dash?.low_stock_items.length === 0 && (
                  <tr>
                    <td colSpan={3} className="py-4 text-center text-slate-500">
                      No low-stock alerts right now.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </section>

        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between gap-2">
            <h2 className="flex items-center gap-2 text-base font-semibold text-slate-900">
              <AlertTriangle className="h-5 w-5 text-red-600" aria-hidden="true" />
              Anomaly Alerts Queue ({anomaliesQuery.data?.length ?? 0})
            </h2>
            <button
              type="button"
              onClick={() => scanMutation.mutate()}
              disabled={scanMutation.isPending}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-3 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
              {scanMutation.isPending ? "Scanning..." : "Run Scan"}
            </button>
          </div>

          <div className="mt-3 space-y-2.5">
            {anomaliesQuery.data?.slice(0, 6).map((alert) => (
              <div
                key={alert.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-100 bg-slate-50 p-3 text-xs"
              >
                <div>
                  <div className="font-semibold text-slate-900">
                    {alert.brand_name} ({alert.event_date})
                  </div>
                  <div className="text-slate-600">
                    Flags: <strong>{alert.rule_flags || "outlier"}</strong> • Severity:{" "}
                    <span className="uppercase font-semibold">{alert.severity}</span>
                  </div>
                </div>
                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    onClick={() => reviewMutation.mutate({ id: alert.id, status: "confirmed" })}
                    className="inline-flex items-center gap-1 rounded bg-emerald-600 px-2.5 py-1 font-semibold text-white hover:bg-emerald-700"
                  >
                    <Check className="h-3 w-3" aria-hidden="true" />
                    Confirm
                  </button>
                  <button
                    type="button"
                    onClick={() => reviewMutation.mutate({ id: alert.id, status: "dismissed" })}
                    className="inline-flex items-center gap-1 rounded border border-slate-300 bg-white px-2.5 py-1 font-semibold text-slate-700 hover:bg-slate-100"
                  >
                    <X className="h-3 w-3" aria-hidden="true" />
                    Dismiss
                  </button>
                </div>
              </div>
            ))}
            {anomaliesQuery.data?.length === 0 && (
              <p className="py-4 text-center text-xs text-slate-500">
                No pending anomaly alerts for review.
              </p>
            )}
          </div>
        </section>
      </div>
    </div>
  );
}
