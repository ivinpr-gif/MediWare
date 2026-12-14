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
      <div className="mx-auto mt-10 max-w-2xl rounded-xl border border-amber-200 bg-amber-50 p-6 text-amber-900">
        Please sign in as an <strong>admin</strong> to access the Admin Analytics &amp; Management Console.
      </div>
    );
  }

  const ov = overviewQuery.data;

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Admin Intelligence &amp; Operations</h1>
          <p className="text-sm text-slate-600">
            Locality availability, search demand gaps, shortage risk trends, and pharmacy/user management.
          </p>
        </div>

        <div className="flex rounded-xl border border-slate-200 bg-white p-1 text-xs font-semibold" role="tablist">
          {(["analytics", "pharmacies", "users"] as const).map((tab) => (
            <button
              key={tab}
              type="button"
              role="tab"
              aria-selected={activeTab === tab}
              onClick={() => setActiveTab(tab)}
              className={`rounded-lg px-3.5 py-1.5 capitalize ${
                activeTab === tab ? "bg-brand-600 text-white" : "text-slate-600 hover:bg-slate-50"
              }`}
            >
              {tab}
            </button>
          ))}
        </div>
      </div>

      {/* KPI Row */}
      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="text-xs text-slate-500">Registered Pharmacies</div>
          <div className="mt-1 text-2xl font-bold text-slate-900">{ov?.total_pharmacies ?? "-"}</div>
          <div className="text-xs text-emerald-700">{ov?.verified_pharmacies ?? 0} verified</div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="text-xs text-slate-500">Platform Users</div>
          <div className="mt-1 text-2xl font-bold text-slate-900">{ov?.total_users ?? "-"}</div>
          <div className="text-xs text-slate-500">{ov?.total_searches ?? 0} logged searches</div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="text-xs text-slate-500">Inventory Listings</div>
          <div className="mt-1 text-2xl font-bold text-slate-900">{ov?.total_inventory_items ?? "-"}</div>
          <div className="text-xs text-slate-500">Across all localities</div>
        </div>
        <div className="rounded-xl border border-red-200 bg-red-50/40 p-4 shadow-sm">
          <div className="text-xs text-red-800">Pending Anomalies</div>
          <div className="mt-1 text-2xl font-bold text-red-900">{ov?.pending_anomalies ?? "-"}</div>
          <div className="text-xs text-red-700">Awaiting pharmacy review</div>
        </div>
      </div>

      {activeTab === "analytics" && (
        <>
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <h2 className="text-base font-semibold text-slate-900">Availability by Locality</h2>
              <div className="mt-4 h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={ov?.availability_by_locality ?? []}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="locality" tick={{ fontSize: 10 }} interval={0} angle={-20} textAnchor="end" height={60} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="stocked_items" name="In Stock" fill="#0d9488" />
                    <Bar dataKey="out_of_stock_items" name="Out of Stock" fill="#ef4444" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </section>

            <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <h2 className="text-base font-semibold text-slate-900">Commonly Unavailable Searches</h2>
              <div className="mt-4 h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={ov?.commonly_unavailable_medicines ?? []}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="query" tick={{ fontSize: 10 }} interval={0} angle={-20} textAnchor="end" height={60} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="unavailable_searches" name="Unavailable Hits" fill="#f59e0b" />
                    <Bar dataKey="total_searches" name="Total Searches" fill="#3b82f6" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </section>
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <h2 className="text-base font-semibold text-slate-900">Top Searched Medicines</h2>
              <div className="mt-3 overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-slate-200 text-slate-500">
                    <tr>
                      <th scope="col" className="py-2 pr-3">Query / Molecule</th>
                      <th scope="col" className="py-2 pr-3">Searches</th>
                      <th scope="col" className="py-2">Unavailable Share</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {ov?.most_searched_medicines.map((row) => (
                      <tr key={row.query}>
                        <td className="py-2 pr-3 font-medium text-slate-900">{row.query}</td>
                        <td className="py-2 pr-3">{row.total_searches}</td>
                        <td className="py-2">{Math.round(row.unavailable_share * 100)}%</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>

            <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="flex items-center gap-2 text-base font-semibold text-slate-900">
                  <TrendingUp className="h-5 w-5 text-brand-600" aria-hidden="true" />
                  Shortage Risk Trends
                </h2>
                <span className="rounded bg-amber-50 px-2 py-0.5 text-[11px] font-semibold text-amber-800">
                  Predicted Risk Indicator — Not a Guarantee
                </span>
              </div>
              <p className="mt-1 text-xs text-slate-500">{ov?.shortage_disclaimer}</p>
              <div className="mt-3 space-y-2 text-xs">
                {ov?.shortage_trends.slice(0, 8).map((s, idx) => (
                  <div
                    key={`${s.region}-${s.molecule}-${idx}`}
                    className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-2"
                  >
                    <span>
                      <strong>{s.molecule}</strong> • {s.region}
                    </span>
                    <span
                      className={`rounded-full px-2.5 py-0.5 font-semibold uppercase ${
                        s.risk_level === "high"
                          ? "bg-red-100 text-red-800"
                          : s.risk_level === "medium"
                          ? "bg-amber-100 text-amber-800"
                          : "bg-emerald-100 text-emerald-800"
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
            <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <h2 className="text-base font-semibold text-slate-900">
                Sample Pharmacy AI Demand Forecast ({forecastQuery.data[0].model_name})
              </h2>
              <p className="text-xs text-indigo-700">{forecastQuery.data[0].disclaimer}</p>
              <div className="mt-3 grid grid-cols-1 gap-3 md:grid-cols-3">
                {forecastQuery.data.slice(0, 3).map((f) => (
                  <div key={f.medicine_id} className="rounded-lg border border-slate-100 bg-slate-50 p-3 text-xs">
                    <div className="font-semibold text-slate-900">{f.brand_name}</div>
                    <div className="mt-1 text-slate-600">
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
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="flex items-center gap-2 text-base font-semibold text-slate-900">
            <Building2 className="h-5 w-5 text-brand-600" aria-hidden="true" />
            Registered Pharmacies ({pharmaciesQuery.data?.length ?? 0})
          </h2>
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 text-slate-500">
                <tr>
                  <th scope="col" className="py-2 pr-3">Pharmacy</th>
                  <th scope="col" className="py-2 pr-3">Owner</th>
                  <th scope="col" className="py-2 pr-3">Location</th>
                  <th scope="col" className="py-2 pr-3">SKUs</th>
                  <th scope="col" className="py-2 pr-3">Status</th>
                  <th scope="col" className="py-2 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {pharmaciesQuery.data?.map((p) => (
                  <tr key={p.id}>
                    <td className="py-2.5 pr-3 font-medium text-slate-900">{p.name}</td>
                    <td className="py-2.5 pr-3 text-slate-600">{p.owner_email}</td>
                    <td className="py-2.5 pr-3">
                      {p.locality}, {p.city}
                    </td>
                    <td className="py-2.5 pr-3">{p.inventory_count}</td>
                    <td className="py-2.5 pr-3">
                      {p.is_verified ? (
                        <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2 py-0.5 font-semibold text-emerald-700">
                          <ShieldCheck className="h-3 w-3" aria-hidden="true" />
                          Verified
                        </span>
                      ) : (
                        <span className="rounded-full bg-amber-50 px-2 py-0.5 font-semibold text-amber-700">
                          Unverified
                        </span>
                      )}
                    </td>
                    <td className="py-2.5 text-right">
                      <button
                        type="button"
                        onClick={() => verifyMutation.mutate({ id: p.id, nextVal: !p.is_verified })}
                        className="rounded-lg border border-slate-300 px-3 py-1 font-semibold text-slate-700 hover:bg-slate-50"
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
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="flex items-center gap-2 text-base font-semibold text-slate-900">
            <Users className="h-5 w-5 text-brand-600" aria-hidden="true" />
            Platform Users ({usersQuery.data?.length ?? 0})
          </h2>
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 text-slate-500">
                <tr>
                  <th scope="col" className="py-2 pr-3">Name</th>
                  <th scope="col" className="py-2 pr-3">Email</th>
                  <th scope="col" className="py-2 pr-3">Role</th>
                  <th scope="col" className="py-2 pr-3">City</th>
                  <th scope="col" className="py-2 pr-3">Status</th>
                  <th scope="col" className="py-2 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {usersQuery.data?.map((u) => (
                  <tr key={u.id}>
                    <td className="py-2.5 pr-3 font-medium text-slate-900">{u.full_name}</td>
                    <td className="py-2.5 pr-3 text-slate-600">{u.email}</td>
                    <td className="py-2.5 pr-3 uppercase text-slate-600">{u.role}</td>
                    <td className="py-2.5 pr-3">{u.city || "-"}</td>
                    <td className="py-2.5 pr-3">
                      <span
                        className={`rounded-full px-2 py-0.5 font-semibold ${
                          u.is_active ? "bg-emerald-50 text-emerald-700" : "bg-red-50 text-red-700"
                        }`}
                      >
                        {u.is_active ? "Active" : "Inactive"}
                      </span>
                    </td>
                    <td className="py-2.5 text-right">
                      {u.id !== user.id && (
                        <button
                          type="button"
                          onClick={() => toggleUserMutation.mutate({ id: u.id, nextVal: !u.is_active })}
                          className="rounded-lg border border-slate-300 px-3 py-1 font-semibold text-slate-700 hover:bg-slate-50"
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
