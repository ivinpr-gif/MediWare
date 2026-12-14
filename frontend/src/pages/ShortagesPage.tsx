import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { AlertCircle } from "lucide-react";
import { dashboardApi } from "../api/client";

export function ShortagesPage() {
  const [region, setRegion] = useState("");
  const [riskLevel, setRiskLevel] = useState("");

  const query = useQuery({
    queryKey: ["public-shortages", region, riskLevel],
    queryFn: () => dashboardApi.getShortages(region || undefined, riskLevel || undefined),
  });

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-8">
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-slate-900">Local Shortage Risk Intelligence</h1>
            <p className="mt-1 text-sm text-slate-600">
              Regional molecule shortage risk scores derived from stockout rates, days of cover, and search pressure.
            </p>
          </div>
          <span className="rounded-full bg-amber-50 px-3 py-1 text-xs font-semibold text-amber-800">
            AI Risk Indicator — Never a Guarantee
          </span>
        </div>

        {query.data?.disclaimer && (
          <div role="note" className="mt-4 flex items-center gap-2 rounded-lg bg-slate-50 px-3 py-2 text-xs text-slate-700">
            <AlertCircle className="h-4 w-4 shrink-0 text-amber-600" aria-hidden="true" />
            <span>{query.data.disclaimer}</span>
          </div>
        )}

        <div className="mt-4 flex flex-wrap gap-3 text-xs">
          <select
            aria-label="Filter by city region"
            value={region}
            onChange={(e) => setRegion(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm"
          >
            <option value="">All Regions</option>
            <option value="Bengaluru">Bengaluru</option>
            <option value="Chennai">Chennai</option>
            <option value="Hyderabad">Hyderabad</option>
          </select>

          <select
            aria-label="Filter by risk level"
            value={riskLevel}
            onChange={(e) => setRiskLevel(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm"
          >
            <option value="">All Risk Levels</option>
            <option value="high">High Risk</option>
            <option value="medium">Medium Risk</option>
            <option value="low">Low Risk</option>
          </select>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
        {query.data?.items.map((item) => (
          <div key={item.id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex items-start justify-between gap-2">
              <div>
                <h2 className="text-base font-semibold text-slate-900">{item.molecule}</h2>
                <p className="text-xs text-slate-500">
                  {item.region} • {item.category || "General"}
                </p>
              </div>
              <span
                className={`rounded-full px-2.5 py-0.5 text-xs font-semibold uppercase ${
                  item.risk_level === "high"
                    ? "bg-red-100 text-red-800"
                    : item.risk_level === "medium"
                    ? "bg-amber-100 text-amber-800"
                    : "bg-emerald-100 text-emerald-800"
                }`}
              >
                {item.risk_level} ({Math.round(item.risk_score * 100)}%)
              </span>
            </div>

            <div className="mt-3 grid grid-cols-3 gap-2 border-t border-slate-100 pt-3 text-center text-xs">
              <div>
                <div className="text-slate-500">Days Cover</div>
                <div className="font-semibold text-slate-900">{item.avg_days_of_cover?.toFixed(1) ?? "-"}</div>
              </div>
              <div>
                <div className="text-slate-500">Stockout</div>
                <div className="font-semibold text-slate-900">
                  {item.sku_stockout_share !== null && item.sku_stockout_share !== undefined
                    ? `${Math.round(item.sku_stockout_share * 100)}%`
                    : "-"}
                </div>
              </div>
              <div>
                <div className="text-slate-500">Unavail Search</div>
                <div className="font-semibold text-slate-900">
                  {item.unavailable_search_share !== null && item.unavailable_search_share !== undefined
                    ? `${Math.round(item.unavailable_search_share * 100)}%`
                    : "-"}
                </div>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
