import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, CheckCheck, X } from "lucide-react";
import { ReservationStatus, reservationsApi } from "../api/client";
import { useAuth } from "../context/AuthContext";

export function PharmacyReservationsPage() {
  const { user, token } = useAuth();
  const queryClient = useQueryClient();
  const [statusFilter, setStatusFilter] = useState<ReservationStatus | "">("");
  const [rejectReason, setRejectReason] = useState("out_of_stock");
  const [actionError, setActionError] = useState<string | null>(null);

  const queueQuery = useQuery({
    queryKey: ["pharmacy-reservations", statusFilter],
    queryFn: () => reservationsApi.listPharmacy(token!, statusFilter || undefined),
    enabled: Boolean(token && user?.role === "pharmacy_owner"),
  });

  const refresh = () => {
    setActionError(null);
    queryClient.invalidateQueries({ queryKey: ["pharmacy-reservations"] });
    queryClient.invalidateQueries({ queryKey: ["my-inventory"] });
    queryClient.invalidateQueries({ queryKey: ["my-movements"] });
  };

  const acceptMutation = useMutation({
    mutationFn: (id: number) => reservationsApi.accept(token!, id),
    onSuccess: refresh,
    onError: (err: Error) => setActionError(err.message),
  });

  const rejectMutation = useMutation({
    mutationFn: (id: number) => reservationsApi.reject(token!, id, rejectReason),
    onSuccess: refresh,
    onError: (err: Error) => setActionError(err.message),
  });

  const completeMutation = useMutation({
    mutationFn: (id: number) => reservationsApi.complete(token!, id),
    onSuccess: refresh,
    onError: (err: Error) => setActionError(err.message),
  });

  if (!user || user.role !== "pharmacy_owner") {
    return (
      <div className="mx-auto mt-10 max-w-2xl rounded-2xl border border-secondary/40 bg-secondary-container p-6 text-on-secondary-container shadow-warm">
        Please sign in as a <strong>pharmacy_owner</strong> to manage pharmacy reservations.
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold text-espresso">
            Incoming Pharmacy Reservations
          </h1>
          <p className="mt-1 text-sm text-espresso-muted">
            Accept pending customer requests to confirm holds, and mark Completed on pickup to update stock.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          <select
            aria-label="Filter reservation status"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value as ReservationStatus | "")}
            className="rounded-full border border-surface-muted bg-surface-card px-3.5 py-2 text-sm text-espresso shadow-sm"
          >
            <option value="">All Statuses</option>
            <option value="requested">Requested (Pending)</option>
            <option value="accepted">Accepted (Confirmed)</option>
            <option value="completed">Completed</option>
            <option value="rejected">Rejected</option>
            <option value="expired">Expired</option>
          </select>

          <input
            type="text"
            aria-label="Default rejection reason"
            value={rejectReason}
            onChange={(e) => setRejectReason(e.target.value)}
            placeholder="Rejection reason"
            className="rounded-full border border-outline-warm bg-surface-card px-3.5 py-2 text-sm text-espresso"
          />
        </div>
      </div>

      {actionError && (
        <div
          role="alert"
          className="rounded-2xl border border-status-unavailable/25 bg-status-unavailable-bg p-3.5 text-sm font-medium text-status-unavailable"
        >
          {actionError}
        </div>
      )}

      <div className="space-y-3">
        {queueQuery.data?.items.map((row) => (
          <div
            key={row.id}
            className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-surface-muted bg-surface-card p-5 shadow-warm"
          >
            <div>
              <div className="flex items-center gap-2">
                <span className="font-display font-bold text-espresso">{row.brand_name}</span>
                <span className="rounded-full bg-surface-alt px-2.5 py-0.5 text-xs font-semibold uppercase text-espresso-muted">
                  {row.status}
                </span>
              </div>
              <p className="mt-1 text-xs tabular-nums text-espresso-muted">
                Customer: <strong className="text-espresso">{row.customer_name}</strong> • Quantity:{" "}
                <strong className="text-espresso">{row.quantity}</strong> • Requested{" "}
                {new Date(row.requested_at).toLocaleString()}
              </p>
              {row.status_detail && (
                <p className="mt-0.5 text-xs text-espresso-muted">Detail: {row.status_detail}</p>
              )}
            </div>

            <div className="flex flex-wrap items-center gap-2">
              {row.status === "requested" && (
                <>
                  <button
                    type="button"
                    onClick={() => acceptMutation.mutate(row.id)}
                    className="inline-flex items-center gap-1 rounded-full bg-status-available px-4 py-1.5 text-xs font-semibold text-white transition-opacity hover:opacity-90"
                  >
                    <Check className="h-3.5 w-3.5" aria-hidden="true" />
                    Accept
                  </button>
                  <button
                    type="button"
                    onClick={() => rejectMutation.mutate(row.id)}
                    className="inline-flex items-center gap-1 rounded-full border border-status-unavailable/30 px-4 py-1.5 text-xs font-semibold text-status-unavailable transition-colors hover:bg-status-unavailable-bg"
                  >
                    <X className="h-3.5 w-3.5" aria-hidden="true" />
                    Reject
                  </button>
                </>
              )}
              {row.status === "accepted" && (
                <button
                  type="button"
                  onClick={() => completeMutation.mutate(row.id)}
                  className="inline-flex items-center gap-1 rounded-full bg-primary px-4 py-1.5 text-xs font-semibold text-white transition-colors hover:bg-primary-dark"
                >
                  <CheckCheck className="h-3.5 w-3.5" aria-hidden="true" />
                  Complete Pickup (Update Stock)
                </button>
              )}
            </div>
          </div>
        ))}

        {queueQuery.data?.items.length === 0 && (
          <div className="rounded-2xl border border-surface-muted bg-surface-card p-8 text-center text-sm text-espresso-muted shadow-warm">
            No reservations match this filter.
          </div>
        )}
      </div>
    </div>
  );
}
