import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Clock, CheckCircle2, XCircle } from "lucide-react";
import { Link } from "react-router-dom";
import { ReservationStatus, reservationsApi } from "../api/client";
import { useAuth } from "../context/AuthContext";

const BADGES: Record<ReservationStatus, { label: string; cls: string }> = {
  requested: {
    label: "Requested (Awaiting Pharmacy Confirmation)",
    cls: "border-secondary/40 bg-status-verification-bg text-status-verification",
  },
  accepted: {
    label: "Accepted (Confirmed by Pharmacy)",
    cls: "border-status-available/25 bg-status-available-bg text-status-available",
  },
  completed: {
    label: "Completed",
    cls: "border-status-available/25 bg-status-available-bg text-status-available",
  },
  rejected: {
    label: "Rejected / Cancelled",
    cls: "border-status-unavailable/25 bg-status-unavailable-bg text-status-unavailable",
  },
  expired: {
    label: "Expired",
    cls: "border-surface-muted bg-surface-alt text-espresso-muted",
  },
};

export function CustomerReservationsPage() {
  const { user, token } = useAuth();
  const queryClient = useQueryClient();

  const resQuery = useQuery({
    queryKey: ["my-reservations"],
    queryFn: () => reservationsApi.listMine(token!),
    enabled: Boolean(token && user?.role === "customer"),
  });

  const cancelMutation = useMutation({
    mutationFn: (id: number) => reservationsApi.cancel(token!, id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["my-reservations"] }),
  });

  if (!user || user.role !== "customer") {
    return (
      <div className="mx-auto mt-10 max-w-2xl rounded-2xl border border-secondary/40 bg-secondary-container p-6 text-on-secondary-container shadow-warm">
        Please sign in as a <strong>customer</strong> to view your medicine reservations.
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-8 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold text-espresso">My Reservations</h1>
          <p className="mt-1 text-sm text-espresso-muted">
            A reservation is only confirmed once the pharmacy accepts your request.
          </p>
        </div>
        <Link
          to="/search"
          className="rounded-full bg-primary px-5 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-primary-dark"
        >
          Search Medicines
        </Link>
      </div>

      {resQuery.isLoading && <div className="text-sm text-espresso-muted">Loading reservations...</div>}

      <div className="space-y-4">
        {resQuery.data?.items.map((item) => {
          const badge = BADGES[item.status];
          return (
            <div key={item.id} className="rounded-2xl border border-surface-muted bg-surface-card p-5 shadow-warm">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <h2 className="font-display text-base font-bold text-espresso">
                    {item.brand_name}{" "}
                    <span className="font-body text-xs font-normal text-espresso-muted">
                      ({item.generic_name || ""} {item.strength || ""})
                    </span>
                  </h2>
                  <p className="mt-0.5 text-sm text-espresso-muted">
                    {item.pharmacy_name} • {item.pharmacy_locality}, {item.pharmacy_city}
                    {item.distance_km !== null && item.distance_km !== undefined
                      ? ` • ${item.distance_km} km`
                      : ""}
                  </p>
                </div>

                <span className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold ${badge.cls}`}>
                  {item.status === "accepted" || item.status === "completed" ? (
                    <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                  ) : item.status === "rejected" ? (
                    <XCircle className="h-3.5 w-3.5" aria-hidden="true" />
                  ) : (
                    <Clock className="h-3.5 w-3.5" aria-hidden="true" />
                  )}
                  {badge.label}
                </span>
              </div>

              <div className="mt-3 flex flex-wrap items-center justify-between gap-3 border-t border-surface-muted pt-3 text-xs text-espresso-muted">
                <div className="tabular-nums">
                  <span className="font-semibold text-espresso">Qty: {item.quantity}</span>
                  {item.selling_price_inr ? ` • ₹${item.selling_price_inr.toFixed(2)}/pack` : ""}
                  <span className="ml-2 text-espresso-muted">• {item.confirmation_note}</span>
                </div>

                {item.status === "requested" && (
                  <button
                    type="button"
                    disabled={cancelMutation.isPending}
                    onClick={() => cancelMutation.mutate(item.id)}
                    className="rounded-full border border-status-unavailable/30 px-3.5 py-1 font-semibold text-status-unavailable transition-colors hover:bg-status-unavailable-bg"
                  >
                    Cancel Request
                  </button>
                )}
              </div>
            </div>
          );
        })}

        {resQuery.data?.items.length === 0 && (
          <div className="rounded-2xl border border-surface-muted bg-surface-card p-8 text-center text-sm text-espresso-muted shadow-warm">
            You have no reservation requests yet.
          </div>
        )}
      </div>
    </div>
  );
}
