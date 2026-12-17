import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, CheckCircle2, Clock, MapPin, XCircle } from "lucide-react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { AvailabilityListing, reservationsApi, searchApi } from "../api/client";
import { AvailabilityMap } from "../components/AvailabilityMap";
import { useAuth } from "../context/AuthContext";

function AvailabilityListSection({
  title,
  subtitle,
  items,
  badgeClass,
  icon,
  canRequest,
  onRequest,
  requestPending,
}: {
  title: string;
  subtitle: string;
  items: AvailabilityListing[];
  badgeClass: string;
  icon: React.ReactNode;
  canRequest: boolean;
  onRequest?: (pharmacyId: number, qty: number) => void;
  requestPending: boolean;
}) {
  const [quantities, setQuantities] = useState<Record<number, number>>({});

  return (
    <section className="rounded-2xl border border-surface-muted bg-surface-card p-5 shadow-warm sm:p-6">
      <div className="flex items-center justify-between gap-2">
        <div>
          <h2 className="flex items-center gap-2 font-display text-base font-bold text-espresso">
            {icon}
            {title} ({items.length})
          </h2>
          <p className="mt-0.5 text-xs text-espresso-muted">{subtitle}</p>
        </div>
      </div>

      {items.length === 0 ? (
        <p className="mt-3 text-xs text-espresso-muted">No pharmacies in this category.</p>
      ) : (
        <div className="mt-4 divide-y divide-surface-muted">
          {items.map((row) => {
            const qty = quantities[row.pharmacy_id] ?? 1;
            return (
              <div
                key={row.inventory_item_id}
                className="flex flex-wrap items-center justify-between gap-3 py-3.5 text-sm"
              >
                <div>
                  <div className="font-semibold text-espresso">{row.pharmacy_name}</div>
                  <div className="mt-0.5 flex flex-wrap items-center gap-2 text-xs text-espresso-muted">
                    <span>
                      {row.locality}, {row.city}
                    </span>
                    {row.distance_km !== null && row.distance_km !== undefined && (
                      <span className="inline-flex items-center gap-0.5 font-medium tabular-nums text-primary">
                        <MapPin className="h-3 w-3" aria-hidden="true" />
                        {row.distance_km} km
                      </span>
                    )}
                    <span>Updated: {new Date(row.last_updated).toLocaleString()}</span>
                  </div>
                </div>

                <div className="flex flex-wrap items-center gap-3">
                  <div className="text-right tabular-nums">
                    <div className="font-semibold text-espresso">₹{row.selling_price_inr.toFixed(2)}</div>
                    <div className="text-xs text-espresso-muted">Stock: {row.quantity}</div>
                  </div>
                  <span className={`rounded-full border px-2.5 py-0.5 text-xs font-semibold ${badgeClass}`}>
                    {row.verification_status}
                  </span>

                  {canRequest && onRequest && row.quantity > 0 && (
                    <div className="flex items-center gap-1.5">
                      <input
                        type="number"
                        aria-label={`Quantity for ${row.pharmacy_name}`}
                        min={1}
                        max={Math.min(50, row.quantity)}
                        value={qty}
                        onChange={(e) =>
                          setQuantities((prev) => ({
                            ...prev,
                            [row.pharmacy_id]: Math.max(1, Number(e.target.value) || 1),
                          }))
                        }
                        className="w-14 rounded-xl border border-outline-warm bg-surface-alt px-2 py-1 text-xs tabular-nums text-espresso"
                      />
                      <button
                        type="button"
                        disabled={requestPending}
                        onClick={() => onRequest(row.pharmacy_id, qty)}
                        className="rounded-full bg-primary px-3.5 py-1.5 text-xs font-semibold text-white transition-colors hover:bg-primary-dark disabled:opacity-60"
                      >
                        Request Hold
                      </button>
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </section>
  );
}

export function MedicineDetailPage() {
  const { medicineId } = useParams();
  const [searchParams] = useSearchParams();
  const [sortBy, setSortBy] = useState<"distance" | "price">("distance");
  const { user, token } = useAuth();
  const queryClient = useQueryClient();
  const [resFeedback, setResFeedback] = useState<string | null>(null);
  const [resError, setResError] = useState<string | null>(null);

  const city = searchParams.get("city") || undefined;
  const lat = searchParams.get("lat") ? Number(searchParams.get("lat")) : undefined;
  const lng = searchParams.get("lng") ? Number(searchParams.get("lng")) : undefined;
  const radiusKm = searchParams.get("radius_km") ? Number(searchParams.get("radius_km")) : undefined;

  const availQuery = useQuery({
    queryKey: ["medicine-availability", medicineId, city, lat, lng, radiusKm, sortBy],
    queryFn: () =>
      searchApi.getAvailability(Number(medicineId), {
        city,
        lat,
        lng,
        radius_km: radiusKm,
        sort_by: sortBy,
      }),
    enabled: Boolean(medicineId),
  });

  const reserveMutation = useMutation({
    mutationFn: ({ pharmacyId, qty }: { pharmacyId: number; qty: number }) =>
      reservationsApi.create(token!, {
        pharmacy_id: pharmacyId,
        medicine_id: Number(medicineId),
        quantity: qty,
        customer_lat: lat,
        customer_lng: lng,
      }),
    onSuccess: (created) => {
      setResError(null);
      setResFeedback(
        `Request #${created.id} sent to ${created.pharmacy_name} (${created.confirmation_note})`
      );
      queryClient.invalidateQueries({ queryKey: ["my-reservations"] });
    },
    onError: (err: Error) => {
      setResFeedback(null);
      setResError(err.message);
    },
  });

  if (availQuery.isLoading) {
    return (
      <div className="mx-auto max-w-6xl px-4 py-10 text-sm text-espresso-muted">
        Loading pharmacy availability...
      </div>
    );
  }

  if (availQuery.isError || !availQuery.data) {
    return (
      <div className="mx-auto max-w-6xl px-4 py-10 text-sm font-medium text-status-unavailable">
        Could not load availability for this medicine.
      </div>
    );
  }

  const { medicine, confirmed_available, stale_unverified, out_of_stock, staleness_threshold_hours, safety_notice } =
    availQuery.data;
  const allListings = [...confirmed_available, ...stale_unverified, ...out_of_stock];
  const isCustomer = user?.role === "customer" && Boolean(token);

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6">
      <div className="flex flex-wrap items-start justify-between gap-4 rounded-3xl border border-surface-muted bg-surface-card p-6 shadow-warm sm:p-8">
        <div>
          <Link to="/search" className="text-xs font-semibold text-primary hover:underline">
            &larr; Back to search
          </Link>
          <h1 className="mt-2 font-display text-2xl font-bold text-espresso">{medicine.brand_name}</h1>
          <p className="mt-1 text-sm text-espresso-muted">
            Generic: <strong className="text-espresso">{medicine.generic_name || "N/A"}</strong>{" "}
            {medicine.strength || ""} • {medicine.dosage_form || "item"} • {medicine.manufacturer}
          </p>
          <p className="mt-2 text-xs text-espresso-muted">{safety_notice}</p>
          <p className="mt-2 inline-block rounded-xl bg-secondary-container px-3 py-1.5 text-xs font-semibold text-on-secondary-container">
            Note: Submitting a reservation request does NOT confirm stock until the pharmacy accepts it.
          </p>
          {!isCustomer && (
            <p className="mt-2 text-xs text-espresso-muted">
              <Link to="/login" className="font-semibold text-primary underline">
                Sign in as a Customer
              </Link>{" "}
              to request a hold at a pharmacy.
            </p>
          )}
        </div>

        <div>
          <label htmlFor="avail-sort" className="block text-xs font-medium text-espresso-muted">
            Sort pharmacies by
          </label>
          <select
            id="avail-sort"
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value as "distance" | "price")}
            className="mt-1 rounded-full border border-surface-muted bg-surface-alt px-3.5 py-1.5 text-sm font-medium text-espresso"
          >
            <option value="distance">Nearest Distance</option>
            <option value="price">Lowest Price</option>
          </select>
        </div>
      </div>

      {resFeedback && (
        <div
          role="status"
          className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-status-available/25 bg-status-available-bg p-4 text-sm font-medium text-status-available"
        >
          <span>{resFeedback}</span>
          <Link to="/reservations" className="font-semibold underline">
            View My Reservations &rarr;
          </Link>
        </div>
      )}

      {resError && (
        <div
          role="alert"
          className="rounded-2xl border border-status-unavailable/25 bg-status-unavailable-bg p-4 text-sm font-medium text-status-unavailable"
        >
          {resError}
        </div>
      )}

      <AvailabilityMap
        listings={allListings}
        customerLat={lat}
        customerLng={lng}
        radiusKm={radiusKm}
      />

      <AvailabilityListSection
        title="Confirmed Available"
        subtitle={`Stock updated within the last ${staleness_threshold_hours} hours`}
        items={confirmed_available}
        badgeClass="border-status-available/25 bg-status-available-bg text-status-available"
        icon={<CheckCircle2 className="h-5 w-5 text-status-available" aria-hidden="true" />}
        canRequest={isCustomer}
        onRequest={(pharmacyId, qty) => reserveMutation.mutate({ pharmacyId, qty })}
        requestPending={reserveMutation.isPending}
      />

      <AvailabilityListSection
        title="Stale / Unverified"
        subtitle={`Older than ${staleness_threshold_hours} hours — please confirm with the pharmacy before visiting`}
        items={stale_unverified}
        badgeClass="border-secondary/40 bg-status-verification-bg text-status-verification"
        icon={<Clock className="h-5 w-5 text-status-verification" aria-hidden="true" />}
        canRequest={isCustomer}
        onRequest={(pharmacyId, qty) => reserveMutation.mutate({ pharmacyId, qty })}
        requestPending={reserveMutation.isPending}
      />

      <AvailabilityListSection
        title="Out of Stock"
        subtitle="Currently reported at zero quantity"
        items={out_of_stock}
        badgeClass="border-status-unavailable/25 bg-status-unavailable-bg text-status-unavailable"
        icon={<XCircle className="h-5 w-5 text-status-unavailable" aria-hidden="true" />}
        canRequest={false}
        requestPending={false}
      />

      {confirmed_available.length === 0 && stale_unverified.length === 0 && (
        <div className="flex items-center gap-2 rounded-2xl border border-secondary/40 bg-status-verification-bg p-4 text-sm font-medium text-status-verification">
          <AlertTriangle className="h-5 w-5 shrink-0 text-primary" aria-hidden="true" />
          <span>No nearby stock found. {safety_notice}</span>
        </div>
      )}
    </div>
  );
}
