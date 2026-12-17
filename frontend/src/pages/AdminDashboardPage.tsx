import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Building2, ShieldCheck, TrendingUp, Users } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { dashboardApi } from "../api/client";
import { useAuth } from "../context/AuthContext";

export function AdminDashboardPage() {
  const { user, token } = useAuth();
  const queryClient = useQueryClient();
  const [activeTab, setActiveTab] = useState<"analytics" | "pharmacies" | "users">("analytics");

  const overviewQuery = useQuery({
    queryKey: ["admin-overview"],
    queryFn: () => dashboardApi.getAdminOverview(token!),
    enabled: Boolean(token && user?.role === "admin"),
  });

  const pharmaciesQuery = useQuery({
    queryKey: ["admin-pharmacies"],
    queryFn: () => dashboardApi.listAdminPharmacies(token!),
    enabled: Boolean(token && user?.role === "admin"),
  });

  const usersQuery = useQuery({
    queryKey: ["admin-users"],
    queryFn: () => dashboardApi.listAdminUsers(token!),
    enabled: Boolean(token && user?.role === "admin"),
  });

  const forecastQuery = useQuery({
    queryKey: ["admin-sample-forecast"],
    queryFn: () => dashboardApi.getForecast(token!),
    enabled: Boolean(token && user?.role === "admin"),
  });

  const verifyMutation = useMutation({
    mutationFn: ({ id, nextVal }: { id: number; nextVal: boolean }) =>
      dashboardApi.verifyPharmacy(token!, id, nextVal),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["admin-pharmacies"] });
      queryClient.invalidateQueries({ queryKey: ["admin-overview"] });
    },
  });

  const toggleUserMutation = useMutation({
    mutationFn: ({ id, nextVal }: { id: number; nextVal: boolean }) =>
      dashboardApi.toggleUserActive(token!, id, nextVal),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["admin-users"] });
    },
  });

  if (!user || user.role !== "admin") {
    return (
      <div className="mx-auto mt-10 max-w-2xl rounded-2xl border border-secondary/40 bg-secondary-container p-6 text-on-secondary-container shadow-warm">
        Please sign in as an <strong>admin</strong> to access the Admin Analytics &amp; Management Console.
      </div>
    );
  }

  const ov = overviewQuery.data;

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold text-espresso">
            Admin Intelligence &amp; Operations
          </h1>
          <p className="mt-1 text-sm text-espresso-muted">
            Locality availability, search demand gaps, shortage risk trends, and pharmacy/user management.
          </p>
        </div>

        <div className="flex rounded-full border border-surface-muted bg-surface-card p-1 text-xs font-semibold shadow-sm" role="tablist">
          {(["analytics", "pharmacies", "users"] as const).map((tab) => (
            <button
              key={tab}
              type="button"
              role="tab"
              aria-selected={activeTab === tab}
              onClick={() => setActiveTab(tab)}
              className={`rounded-full px-4 py-1.5 capitalize transition-colors ${
                activeTab === tab
                  ? "bg-primary text-white"
                  : "text-espresso-muted hover:text-espresso"
              }`}
            >
              {tab}
            </button>
          ))}
        </div>
      </div>

      {/* KPI Row */}
      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        <div className="rounded-2xl border border-surface-muted bg-surface-card p-5 shadow-warm">
          <div className="text-xs font-medium text-espresso-muted">Registered Pharmacies</div>
          <div className="mt-1 font-display text-2xl font-bold tabular-nums text-espresso">
            {ov?.total_pharmacies ?? "-"}
          </div>
          <div className="text-xs font-medium tabular-nums text-status-available">
            {ov?.verified_pharmacies ?? 0} verified
          </div>
        </div>
        <div className="rounded-2xl border border-surface-muted bg-surface-card p-5 shadow-warm">
          <div className="text-xs font-medium text-espresso-muted">Platform Users</div>
          <div className="mt-1 font-display text-2xl font-bold tabular-nums text-espresso">
            {ov?.total_users ?? "-"}
          </div>
          <div className="text-xs tabular-nums text-espresso-muted">{ov?.total_searches ?? 0} logged searches</div>
        </div>
        <div className="rounded-2xl border border-surface-muted bg-surface-card p-5 shadow-warm">
          <div className="text-xs font-medium text-espresso-muted">Inventory Listings</div>
          <div className="mt-1 font-display text-2xl font-bold tabular-nums text-espresso">
            {ov?.total_inventory_items ?? "-"}
          </div>
          <div className="text-xs text-espresso-muted">Across all localities</div>
        </div>
        <div className="rounded-2xl border border-status-unavailable/25 bg-status-unavailable-bg p-5 shadow-warm">
          <div className="text-xs font-medium text-status-unavailable">Pending Anomalies</div>
          <div className="mt-1 font-display text-2xl font-bold tabular-nums text-status-unavailable">
            {ov?.pending_anomalies ?? "-"}
          </div>
          <div className="text-xs text-status-unavailable/90">Awaiting pharmacy review</div>
        </div>
      </div>

      {activeTab === "analytics" && (
        <>
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <section className="rounded-2xl border border-surface-muted bg-surface-card p-6 shadow-warm">
              <h2 className="font-display text-base font-bold text-espresso">Availability by Locality</h2>
              <div className="mt-4 h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={ov?.availability_by_locality ?? []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E5E4D3" />
                    <XAxis dataKey="locality" tick={{ fontSize: 10, fill: "#5C4D4A" }} interval={0} angle={-20} textAnchor="end" height={60} />
                    <YAxis tick={{ fontSize: 11, fill: "#5C4D4A" }} />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="stocked_items" name="In Stock" fill="#2E7D4F" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="out_of_stock_items" name="Out of Stock" fill="#B01913" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </section>

            <section className="rounded-2xl border border-surface-muted bg-surface-card p-6 shadow-warm">
              <h2 className="font-display text-base font-bold text-espresso">Commonly Unavailable Searches</h2>
              <div className="mt-4 h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={ov?.commonly_unavailable_medicines ?? []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E5E4D3" />
                    <XAxis dataKey="query" tick={{ fontSize: 10, fill: "#5C4D4A" }} interval={0} angle={-20} textAnchor="end" height={60} />
                    <YAxis tick={{ fontSize: 11, fill: "#5C4D4A" }} />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="unavailable_searches" name="Unavailable Hits" fill="#E6B06C" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="total_searches" name="Total Searches" fill="#2A1512" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </section>
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <section className="rounded-2xl border border-surface-muted bg-surface-card p-6 shadow-warm">
              <h2 className="font-display text-base font-bold text-espresso">Top Searched Medicines</h2>
              <div className="mt-3 overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-surface-muted text-espresso-muted">
                    <tr>
                      <th scope="col" className="py-2 pr-3">Query / Molecule</th>
                      <th scope="col" className="py-2 pr-3">Searches</th>
                      <th scope="col" className="py-2">Unavailable Share</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-surface-muted">
                    {ov?.most_searched_medicines.map((row) => (
                      <tr key={row.query}>
                        <td className="py-2.5 pr-3 font-semibold text-espresso">{row.query}</td>
                        <td className="py-2.5 pr-3 tabular-nums text-espresso">{row.total_searches}</td>
                        <td className="py-2.5 tabular-nums text-espresso-muted">
                          {Math.round(row.unavailable_share * 100)}%
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>

            <section className="rounded-2xl border border-surface-muted bg-surface-card p-6 shadow-warm">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="flex items-center gap-2 font-display text-base font-bold text-espresso">
                  <TrendingUp className="h-5 w-5 text-primary" aria-hidden="true" />
                  Shortage Risk Trends
                </h2>
                <span className="rounded-full bg-secondary-container px-2.5 py-0.5 text-[11px] font-semibold text-on-secondary-container">
                  Predicted Risk Indicator — Not a Guarantee
                </span>
              </div>
              <p className="mt-1 text-xs text-espresso-muted">{ov?.shortage_disclaimer}</p>
              <div className="mt-3 space-y-2 text-xs">
                {ov?.shortage_trends.slice(0, 8).map((s, idx) => (
                  <div
                    key={`${s.region}-${s.molecule}-${idx}`}
                    className="flex items-center justify-between rounded-xl bg-surface-alt px-3.5 py-2.5"
                  >
                    <span className="text-espresso">
                      <strong>{s.molecule}</strong> • <span className="text-espresso-muted">{s.region}</span>
                    </span>
                    <span
                      className={`rounded-full px-2.5 py-0.5 font-semibold uppercase tabular-nums ${
                        s.risk_level === "high"
                          ? "bg-status-unavailable-bg text-status-unavailable"
                          : s.risk_level === "medium"
                          ? "bg-status-verification-bg text-status-verification"
                          : "bg-status-available-bg text-status-available"
                      }`}
                    >
                      {s.risk_level} ({Math.round(s.risk_score * 100)}%)
                    </span>
                  </div>
                ))}
              </div>
            </section>
          </div>

          {forecastQuery.data && forecastQuery.data.length > 0 && (
            <section className="rounded-2xl border border-surface-muted bg-surface-card p-6 shadow-warm">
              <h2 className="font-display text-base font-bold text-espresso">
                Sample Pharmacy AI Demand Forecast ({forecastQuery.data[0].model_name})
              </h2>
              <p className="mt-0.5 text-xs font-medium text-primary">{forecastQuery.data[0].disclaimer}</p>
              <div className="mt-3 grid grid-cols-1 gap-3 md:grid-cols-3">
                {forecastQuery.data.slice(0, 3).map((f) => (
                  <div key={f.medicine_id} className="rounded-xl border border-surface-muted bg-surface-alt p-3.5 text-xs">
                    <div className="font-semibold text-espresso">{f.brand_name}</div>
                    <div className="mt-1 tabular-nums text-espresso-muted">
                      Next 2 weeks (AI prediction):{" "}
                      {f.predictions.map((p) => `${p.week_start}: ${p.units}`).join(" | ")}
                    </div>
                  </div>
                ))}
              </div>
            </section>
          )}
        </>
      )}

      {activeTab === "pharmacies" && (
        <section className="rounded-2xl border border-surface-muted bg-surface-card p-6 shadow-warm">
          <h2 className="flex items-center gap-2 font-display text-base font-bold text-espresso">
            <Building2 className="h-5 w-5 text-primary" aria-hidden="true" />
            Registered Pharmacies ({pharmaciesQuery.data?.length ?? 0})
          </h2>
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-surface-muted text-espresso-muted">
                <tr>
                  <th scope="col" className="py-2 pr-3">Pharmacy</th>
                  <th scope="col" className="py-2 pr-3">Owner</th>
                  <th scope="col" className="py-2 pr-3">Location</th>
                  <th scope="col" className="py-2 pr-3">SKUs</th>
                  <th scope="col" className="py-2 pr-3">Status</th>
                  <th scope="col" className="py-2 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-surface-muted">
                {pharmaciesQuery.data?.map((p) => (
                  <tr key={p.id}>
                    <td className="py-3 pr-3 font-semibold text-espresso">{p.name}</td>
                    <td className="py-3 pr-3 text-espresso-muted">{p.owner_email}</td>
                    <td className="py-3 pr-3 text-espresso">
                      {p.locality}, {p.city}
                    </td>
                    <td className="py-3 pr-3 tabular-nums text-espresso">{p.inventory_count}</td>
                    <td className="py-3 pr-3">
                      {p.is_verified ? (
                        <span className="inline-flex items-center gap-1 rounded-full bg-status-available-bg px-2.5 py-0.5 font-semibold text-status-available">
                          <ShieldCheck className="h-3 w-3" aria-hidden="true" />
                          Verified
                        </span>
                      ) : (
                        <span className="rounded-full bg-status-verification-bg px-2.5 py-0.5 font-semibold text-status-verification">
                          Unverified
                        </span>
                      )}
                    </td>
                    <td className="py-3 text-right">
                      <button
                        type="button"
                        onClick={() => verifyMutation.mutate({ id: p.id, nextVal: !p.is_verified })}
                        className="rounded-full border border-surface-muted bg-surface-alt px-3.5 py-1 font-semibold text-espresso transition-colors hover:bg-secondary-container"
                      >
                        {p.is_verified ? "Unverify" : "Verify"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {activeTab === "users" && (
        <section className="rounded-2xl border border-surface-muted bg-surface-card p-6 shadow-warm">
          <h2 className="flex items-center gap-2 font-display text-base font-bold text-espresso">
            <Users className="h-5 w-5 text-primary" aria-hidden="true" />
            Platform Users ({usersQuery.data?.length ?? 0})
          </h2>
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-surface-muted text-espresso-muted">
                <tr>
                  <th scope="col" className="py-2 pr-3">Name</th>
                  <th scope="col" className="py-2 pr-3">Email</th>
                  <th scope="col" className="py-2 pr-3">Role</th>
                  <th scope="col" className="py-2 pr-3">City</th>
                  <th scope="col" className="py-2 pr-3">Status</th>
                  <th scope="col" className="py-2 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-surface-muted">
                {usersQuery.data?.map((u) => (
                  <tr key={u.id}>
                    <td className="py-3 pr-3 font-semibold text-espresso">{u.full_name}</td>
                    <td className="py-3 pr-3 text-espresso-muted">{u.email}</td>
                    <td className="py-3 pr-3 uppercase text-espresso-muted">{u.role}</td>
                    <td className="py-3 pr-3 text-espresso">{u.city || "-"}</td>
                    <td className="py-3 pr-3">
                      <span
                        className={`rounded-full px-2.5 py-0.5 font-semibold ${
                          u.is_active
                            ? "bg-status-available-bg text-status-available"
                            : "bg-status-unavailable-bg text-status-unavailable"
                        }`}
                      >
                        {u.is_active ? "Active" : "Inactive"}
                      </span>
                    </td>
                    <td className="py-3 text-right">
                      {u.id !== user.id && (
                        <button
                          type="button"
                          onClick={() => toggleUserMutation.mutate({ id: u.id, nextVal: !u.is_active })}
                          className="rounded-full border border-surface-muted bg-surface-alt px-3.5 py-1 font-semibold text-espresso transition-colors hover:bg-secondary-container"
                        >
                          {u.is_active ? "Deactivate" : "Activate"}
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
}
