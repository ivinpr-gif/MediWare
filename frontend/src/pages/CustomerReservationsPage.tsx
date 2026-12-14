import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Clock, CheckCircle2, XCircle } from "lucide-react";
import { Link } from "react-router-dom";
import { ReservationStatus, reservationsApi } from "../api/client";
import { useAuth } from "../context/AuthContext";

const BADGES: Record<ReservationStatus, { label: string; cls: string }> = {
  requested: {
    label: "Requested (Awaiting Pharmacy Confirmation)",
    cls: "border-amber-200 bg-amber-50 text-amber-800",
  },
  accepted: {
    label: "Accepted (Confirmed by Pharmacy)",
    cls: "border-emerald-200 bg-emerald-50 text-emerald-800",
  },
  completed: {
    label: "Completed",
    cls: "border-teal-200 bg-teal-50 text-teal-800",
  },
  rejected: {
    label: "Rejected / Cancelled",
    cls: "border-red-200 bg-red-50 text-red-800",
  },
  expired: {
    label: "Expired",
    cls: "border-slate-200 bg-slate-100 text-slate-600",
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
      <div className="mx-auto mt-10 max-w-2xl rounded-xl border border-amber-200 bg-amber-50 p-6 text-amber-900">
        Please sign in as a <strong>customer</strong> to view your medicine reservations.
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">My Reservations</h1>
          <p className="text-sm text-slate-600">
            A reservation is only confirmed once the pharmacy accepts your request.
          </p>
        </div>
        <Link
          to="/search"
          className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700"
        >
          Search Medicines
        </Link>
      </div>

      {resQuery.isLoading && <div className="text-sm text-slate-500">Loading reservations...</div>}

      <div className="space-y-4">
        {resQuery.data?.items.map((item) => {
          const badge = BADGES[item.status];
          return (
            <div key={item.id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <h2 className="text-base font-semibold text-slate-900">
                    {item.brand_name}{" "}
                    <span className="text-xs font-normal text-slate-500">
                      ({item.generic_name || ""} {item.strength || ""})
                    </span>
                  </h2>
                  <p className="text-sm text-slate-600">
                    {item.pharmacy_name} • {item.pharmacy_locality}, {item.pharmacy_city}
                    {item.distance_km !== null && item.distance_km !== undefined
                      ? ` • ${item.distance_km} km`
                      : ""}
                  </p>
                </div>

                <span className={`inline-flex items-center gap-1 rounded-full border px-3 py-1 text-xs font-semibold ${badge.cls}`}>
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

              <div className="mt-3 flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-3 text-xs text-slate-600">
                <div>
                  <span className="font-semibold text-slate-800">Qty: {item.quantity}</span>
                  {item.selling_price_inr ? ` • ₹${item.selling_price_inr.toFixed(2)}/pack` : ""}
                  <span className="ml-2 text-slate-500">• {item.confirmation_note}</span>
                </div>

                {item.status === "requested" && (
                  <button
                    type="button"
                    disabled={cancelMutation.isPending}
                    onClick={() => cancelMutation.mutate(item.id)}
                    className="rounded-lg border border-red-200 px-3 py-1 font-semibold text-red-700 hover:bg-red-50"
                  >
                    Cancel Request
                  </button>
                )}
              </div>
            </div>
          );
        })}

        {resQuery.data?.items.length === 0 && (
          <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
            You have no reservation requests yet.
          </div>
        )}
      </div>
    </div>
  );
}
