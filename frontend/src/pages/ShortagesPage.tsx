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
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6">
      <div className="rounded-3xl border border-surface-muted bg-surface-card p-6 shadow-warm sm:p-8">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="font-display text-2xl font-bold text-espresso sm:text-3xl">
              Local Shortage Risk Intelligence
            </h1>
            <p className="mt-1.5 text-sm text-espresso-muted">
              Regional molecule shortage risk scores derived from stockout rates, days of cover, and search pressure.
            </p>
          </div>
          <span className="rounded-full bg-secondary-container px-3.5 py-1 text-xs font-semibold text-on-secondary-container">
            AI Risk Indicator — Never a Guarantee
          </span>
        </div>

        {query.data?.disclaimer && (
          <div
            role="note"
            className="mt-4 flex items-center gap-2 rounded-2xl border border-surface-muted bg-surface-alt px-4 py-2.5 text-xs text-espresso-muted"
          >
            <AlertCircle className="h-4 w-4 shrink-0 text-primary" aria-hidden="true" />
            <span>{query.data.disclaimer}</span>
          </div>
        )}

        <div className="mt-4 flex flex-wrap gap-3 text-xs">
          <select
            aria-label="Filter by city region"
            value={region}
            onChange={(e) => setRegion(e.target.value)}
            className="rounded-full border border-surface-muted bg-surface-alt px-4 py-2 text-sm font-medium text-espresso"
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
            className="rounded-full border border-surface-muted bg-surface-alt px-4 py-2 text-sm font-medium text-espresso"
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
          <div key={item.id} className="rounded-2xl border border-surface-muted bg-surface-card p-5 shadow-warm">
            <div className="flex items-start justify-between gap-2">
              <div>
                <h2 className="font-display text-base font-bold text-espresso">{item.molecule}</h2>
                <p className="mt-0.5 text-xs text-espresso-muted">
                  {item.region} • {item.category || "General"}
                </p>
              </div>
              <span
                className={`shrink-0 whitespace-nowrap rounded-full px-2.5 py-0.5 text-xs font-semibold uppercase tabular-nums ${
                  item.risk_level === "high"
                    ? "bg-status-unavailable-bg text-status-unavailable"
                    : item.risk_level === "medium"
                    ? "bg-status-verification-bg text-status-verification"
                    : "bg-status-available-bg text-status-available"
                }`}
              >
                {item.risk_level} ({Math.round(item.risk_score * 100)}%)
              </span>
            </div>

            <div className="mt-4 grid grid-cols-3 gap-2 border-t border-surface-muted pt-3 text-center text-xs tabular-nums">
              <div>
                <div className="text-espresso-muted">Days Cover</div>
                <div className="mt-0.5 font-semibold text-espresso">{item.avg_days_of_cover?.toFixed(1) ?? "-"}</div>
              </div>
              <div>
                <div className="text-espresso-muted">Stockout</div>
                <div className="mt-0.5 font-semibold text-espresso">
                  {item.sku_stockout_share !== null && item.sku_stockout_share !== undefined
                    ? `${Math.round(item.sku_stockout_share * 100)}%`
                    : "-"}
                </div>
              </div>
              <div>
                <div className="text-espresso-muted">Unavail Search</div>
                <div className="mt-0.5 font-semibold text-espresso">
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
