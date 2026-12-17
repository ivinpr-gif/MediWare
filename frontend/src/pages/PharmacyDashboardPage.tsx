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
      <div className="mx-auto mt-10 max-w-2xl rounded-2xl border border-secondary/40 bg-secondary-container p-6 text-on-secondary-container shadow-warm">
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
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold text-espresso">
            {dash?.pharmacy.name ?? "Pharmacy"} — Operations Dashboard
          </h1>
          <p className="mt-1 text-sm text-espresso-muted">
            Live stock health, AI demand forecasts, and stock anomaly review alerts.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link
            to="/pharmacy/inventory"
            className="rounded-full border border-surface-muted bg-surface-card px-4 py-2 text-xs font-semibold text-espresso shadow-sm transition-colors hover:bg-secondary-container"
          >
            Manage Inventory
          </Link>
          <Link
            to="/pharmacy/reservations"
            className="rounded-full bg-primary px-4 py-2 text-xs font-semibold text-white transition-colors hover:bg-primary-dark"
          >
            Reservation Queue ({dash?.pending_reservations_count ?? 0})
          </Link>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        <div className="rounded-2xl border border-surface-muted bg-surface-card p-5 shadow-warm">
          <div className="text-xs font-medium text-espresso-muted">Tracked SKUs</div>
          <div className="mt-1 font-display text-2xl font-bold tabular-nums text-espresso">
            {dash?.total_skus ?? "-"}
          </div>
          <div className="text-xs tabular-nums text-espresso-muted">{dash?.total_units ?? 0} total packs</div>
        </div>
        <div className="rounded-2xl border border-secondary/40 bg-status-verification-bg p-5 shadow-warm">
          <div className="text-xs font-medium text-status-verification">Low Stock (&le;10)</div>
          <div className="mt-1 font-display text-2xl font-bold tabular-nums text-status-verification">
            {dash?.low_stock_count ?? "-"}
          </div>
          <div className="text-xs text-status-verification/90">Needs restock review</div>
        </div>
        <div className="rounded-2xl border border-surface-muted bg-surface-card p-5 shadow-warm">
          <div className="text-xs font-medium text-espresso-muted">Pending Reservations</div>
          <div className="mt-1 font-display text-2xl font-bold tabular-nums text-primary">
            {dash?.pending_reservations_count ?? "-"}
          </div>
          <div className="text-xs text-espresso-muted">Awaiting your confirmation</div>
        </div>
        <div className="rounded-2xl border border-status-unavailable/25 bg-status-unavailable-bg p-5 shadow-warm">
          <div className="text-xs font-medium text-status-unavailable">Pending Anomalies</div>
          <div className="mt-1 font-display text-2xl font-bold tabular-nums text-status-unavailable">
            {dash?.pending_anomalies_count ?? "-"}
          </div>
          <div className="text-xs text-status-unavailable/90">Flagged by ML + rules</div>
        </div>
      </div>

      {/* Charts Grid */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <section className="rounded-2xl border border-surface-muted bg-surface-card p-6 shadow-warm">
          <h2 className="flex items-center gap-2 font-display text-base font-bold text-espresso">
            <BarChart3 className="h-5 w-5 text-primary" aria-hidden="true" />
            Stock Units by Category
          </h2>
          <div className="mt-4 h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={dash?.stock_by_category ?? []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E4D3" />
                <XAxis dataKey="category" tick={{ fontSize: 10, fill: "#5C4D4A" }} interval={0} angle={-15} textAnchor="end" height={55} />
                <YAxis tick={{ fontSize: 11, fill: "#5C4D4A" }} />
                <Tooltip />
                <Bar dataKey="total_units" name="Units" fill="#B01913" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>

        <section className="rounded-2xl border border-surface-muted bg-surface-card p-6 shadow-warm">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="flex items-center gap-2 font-display text-base font-bold text-espresso">
                <TrendingUp className="h-5 w-5 text-primary" aria-hidden="true" />
                Weekly Demand Forecast
              </h2>
              <span className="mt-1 inline-block rounded-full bg-secondary-container px-2.5 py-0.5 text-[11px] font-semibold text-on-secondary-container">
                AI Prediction ({activeForecast?.model_name ?? "ML"}) — Estimate Only, Not a Guarantee
              </span>
            </div>
            {forecasts.length > 0 && (
              <select
                aria-label="Select medicine for forecast"
                value={selectedMedIdx}
                onChange={(e) => setSelectedMedIdx(Number(e.target.value))}
                className="rounded-full border border-surface-muted bg-surface-alt px-3 py-1.5 text-xs font-medium text-espresso"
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
                <CartesianGrid strokeDasharray="3 3" stroke="#E5E4D3" />
                <XAxis dataKey="week" tick={{ fontSize: 10, fill: "#5C4D4A" }} />
                <YAxis tick={{ fontSize: 11, fill: "#5C4D4A" }} />
                <Tooltip />
                <Legend />
                <Line type="monotone" dataKey="historical" name="Historical Units" stroke="#2A1512" strokeWidth={2} />
                <Line
                  type="monotone"
                  dataKey="predicted"
                  name="Predicted Units (AI)"
                  stroke="#B01913"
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
        <section className="rounded-2xl border border-surface-muted bg-surface-card p-6 shadow-warm">
          <h2 className="font-display text-base font-bold text-espresso">Low Stock Watchlist</h2>
          <div className="mt-3 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-surface-muted text-espresso-muted">
                <tr>
                  <th scope="col" className="py-2 pr-3">Medicine</th>
                  <th scope="col" className="py-2 pr-3">Qty</th>
                  <th scope="col" className="py-2">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-surface-muted">
                {dash?.low_stock_items.map((item) => (
                  <tr key={item.id}>
                    <td className="py-2.5 pr-3 font-semibold text-espresso">{item.brand_name}</td>
                    <td className="py-2.5 pr-3 font-semibold tabular-nums text-status-verification">{item.quantity}</td>
                    <td className="py-2.5 uppercase text-espresso-muted">{item.verification_status}</td>
                  </tr>
                ))}
                {dash?.low_stock_items.length === 0 && (
                  <tr>
                    <td colSpan={3} className="py-4 text-center text-espresso-muted">
                      No low-stock alerts right now.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </section>

        <section className="rounded-2xl border border-surface-muted bg-surface-card p-6 shadow-warm">
          <div className="flex items-center justify-between gap-2">
            <h2 className="flex items-center gap-2 font-display text-base font-bold text-espresso">
              <AlertTriangle className="h-5 w-5 text-primary" aria-hidden="true" />
              Anomaly Alerts Queue ({anomaliesQuery.data?.length ?? 0})
            </h2>
            <button
              type="button"
              onClick={() => scanMutation.mutate()}
              disabled={scanMutation.isPending}
              className="inline-flex items-center gap-1.5 rounded-full border border-surface-muted bg-surface-alt px-3.5 py-1.5 text-xs font-semibold text-espresso transition-colors hover:bg-secondary-container"
            >
              <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
              {scanMutation.isPending ? "Scanning..." : "Run Scan"}
            </button>
          </div>

          <div className="mt-3 space-y-2.5">
            {anomaliesQuery.data?.slice(0, 6).map((alert) => (
              <div
                key={alert.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-surface-muted bg-surface-alt p-3.5 text-xs"
              >
                <div>
                  <div className="font-semibold text-espresso">
                    {alert.brand_name} ({alert.event_date})
                  </div>
                  <div className="mt-0.5 text-espresso-muted">
                    Flags: <strong className="text-espresso">{alert.rule_flags || "outlier"}</strong> • Severity:{" "}
                    <span className="font-semibold uppercase text-primary">{alert.severity}</span>
                  </div>
                </div>
                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    onClick={() => reviewMutation.mutate({ id: alert.id, status: "confirmed" })}
                    className="inline-flex items-center gap-1 rounded-full bg-status-available px-3 py-1 font-semibold text-white transition-opacity hover:opacity-90"
                  >
                    <Check className="h-3 w-3" aria-hidden="true" />
                    Confirm
                  </button>
                  <button
                    type="button"
                    onClick={() => reviewMutation.mutate({ id: alert.id, status: "dismissed" })}
                    className="inline-flex items-center gap-1 rounded-full border border-surface-muted bg-surface-card px-3 py-1 font-semibold text-espresso hover:bg-secondary-container"
                  >
                    <X className="h-3 w-3" aria-hidden="true" />
                    Dismiss
                  </button>
                </div>
              </div>
            ))}
            {anomaliesQuery.data?.length === 0 && (
              <p className="py-4 text-center text-xs text-espresso-muted">
                No pending anomaly alerts for review.
              </p>
            )}
          </div>
        </section>
      </div>
    </div>
  );
}
