import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { PackagePlus, Trash2, UploadCloud, History, AlertCircle } from "lucide-react";
import { BulkCsvResponse, InventoryItem, MedicineSummary, inventoryApi } from "../api/client";
import { useAuth } from "../context/AuthContext";

const STATUS_STYLES: Record<InventoryItem["verification_status"], string> = {
  verified: "bg-emerald-50 text-emerald-700 border-emerald-200",
  stale: "bg-amber-50 text-amber-700 border-amber-200",
  unverified: "bg-red-50 text-red-700 border-red-200",
};

export function PharmacyInventoryPage() {
  const { user, token } = useAuth();
  const queryClient = useQueryClient();

  const [filterText, setFilterText] = useState("");
  const [lowStockOnly, setLowStockOnly] = useState(false);

  const [catalogQuery, setCatalogQuery] = useState("");
  const [selectedMed, setSelectedMed] = useState<MedicineSummary | null>(null);
  const [quantity, setQuantity] = useState("20");
  const [price, setPrice] = useState("");
  const [expiryDate, setExpiryDate] = useState("");
  const [csvResult, setCsvResult] = useState<BulkCsvResponse | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  const inventoryQuery = useQuery({
    queryKey: ["my-inventory", filterText, lowStockOnly],
    queryFn: () => inventoryApi.listInventory(token!, filterText, lowStockOnly),
    enabled: Boolean(token && user?.role === "pharmacy_owner"),
  });

  const movementsQuery = useQuery({
    queryKey: ["my-movements"],
    queryFn: () => inventoryApi.listMovements(token!),
    enabled: Boolean(token && user?.role === "pharmacy_owner"),
  });

  const catalogQueryRes = useQuery({
    queryKey: ["catalog-lookup", catalogQuery],
    queryFn: () => inventoryApi.searchCatalog(catalogQuery),
    enabled: catalogQuery.trim().length >= 2,
  });

  const upsertMutation = useMutation({
    mutationFn: () =>
      inventoryApi.upsertItem(token!, {
        medicine_id: selectedMed!.id,
        quantity: parseInt(quantity, 10),
        selling_price_inr: parseFloat(price),
        expiry_date: expiryDate || null,
      }),
    onSuccess: () => {
      setActionError(null);
      setSelectedMed(null);
      setCatalogQuery("");
      setPrice("");
      setExpiryDate("");
      queryClient.invalidateQueries({ queryKey: ["my-inventory"] });
      queryClient.invalidateQueries({ queryKey: ["my-movements"] });
    },
    onError: (err: Error) => setActionError(err.message),
  });

  const quickAdjustMutation = useMutation({
    mutationFn: ({ id, nextQty }: { id: number; nextQty: number }) =>
      inventoryApi.updateItem(token!, id, { quantity: Math.max(0, nextQty) }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["my-inventory"] });
      queryClient.invalidateQueries({ queryKey: ["my-movements"] });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id: number) => inventoryApi.deleteItem(token!, id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["my-inventory"] });
      queryClient.invalidateQueries({ queryKey: ["my-movements"] });
    },
  });

  const csvMutation = useMutation({
    mutationFn: (file: File) => inventoryApi.bulkUploadCsv(token!, file),
    onSuccess: (res) => {
      setCsvResult(res);
      setActionError(null);
      queryClient.invalidateQueries({ queryKey: ["my-inventory"] });
      queryClient.invalidateQueries({ queryKey: ["my-movements"] });
    },
    onError: (err: Error) => setActionError(err.message),
  });

  if (!user || user.role !== "pharmacy_owner") {
    return (
      <div className="mx-auto mt-10 max-w-2xl rounded-xl border border-amber-200 bg-amber-50 p-6 text-amber-900">
        Please sign in as a <strong>pharmacy_owner</strong> to manage pharmacy inventory.
      </div>
    );
  }

  function handleAddSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!selectedMed) {
      setActionError("Select a medicine from the catalogue first.");
      return;
    }
    upsertMutation.mutate();
  }

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Pharmacy Inventory Management</h1>
          <p className="text-sm text-slate-600">
            {user.pharmacy
              ? `${user.pharmacy.name} • ${user.pharmacy.locality}, ${user.pharmacy.city}`
              : "Manage stock levels, prices, expiry dates, and CSV bulk uploads."}
          </p>
        </div>
      </div>

      {actionError && (
        <div role="alert" className="flex items-center gap-2 rounded-lg bg-red-50 p-3 text-sm text-red-700">
          <AlertCircle className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span>{actionError}</span>
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <form onSubmit={handleAddSubmit} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="flex items-center gap-2 text-base font-semibold text-slate-900">
            <PackagePlus className="h-5 w-5 text-brand-600" aria-hidden="true" />
            Add or Restock Medicine
          </h2>

          <div className="mt-4 space-y-3">
            <div>
              <label htmlFor="catalog-search" className="block text-xs font-medium text-slate-700">
                Search Catalogue (brand or generic)
              </label>
              <input
                id="catalog-search"
                type="text"
                value={catalogQuery}
                onChange={(e) => setCatalogQuery(e.target.value)}
                placeholder="Type e.g. Dolo 650 or Paracetamol..."
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              {catalogQueryRes.data && catalogQueryRes.data.items.length > 0 && !selectedMed && (
                <ul className="mt-1 max-h-40 overflow-y-auto rounded-lg border border-slate-200 bg-white shadow">
                  {catalogQueryRes.data.items.map((med) => (
                    <li key={med.id}>
                      <button
                        type="button"
                        onClick={() => {
                          setSelectedMed(med);
                          setCatalogQuery(med.brand_name);
                          if (med.mrp_inr && !price) setPrice(String(med.mrp_inr));
                        }}
                        className="w-full px-3 py-2 text-left text-xs hover:bg-brand-50"
                      >
                        <span className="font-semibold text-slate-900">{med.brand_name}</span>{" "}
                        <span className="text-slate-500">
                          ({med.generic_name || "N/A"} {med.strength || ""}) • MRP ₹{med.mrp_inr ?? "-"}
                        </span>
                      </button>
                    </li>
                  ))}
                </ul>
              )}
              {selectedMed && (
                <div className="mt-1 flex items-center justify-between rounded bg-brand-50 px-2.5 py-1 text-xs text-brand-900">
                  <span>
                    Selected: <strong>{selectedMed.brand_name}</strong> ({selectedMed.category})
                  </span>
                  <button
                    type="button"
                    onClick={() => setSelectedMed(null)}
                    className="font-semibold text-brand-700 underline"
                  >
                    Change
                  </button>
                </div>
              )}
            </div>

            <div className="grid grid-cols-3 gap-3">
              <div>
                <label htmlFor="inv-qty" className="block text-xs font-medium text-slate-700">
                  Quantity
                </label>
                <input
                  id="inv-qty"
                  type="number"
                  min={0}
                  required
                  value={quantity}
                  onChange={(e) => setQuantity(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
                />
              </div>
              <div>
                <label htmlFor="inv-price" className="block text-xs font-medium text-slate-700">
                  Selling Price (INR)
                </label>
                <input
                  id="inv-price"
                  type="number"
                  step="0.01"
                  min="0.01"
                  required
                  value={price}
                  onChange={(e) => setPrice(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
                />
              </div>
              <div>
                <label htmlFor="inv-expiry" className="block text-xs font-medium text-slate-700">
                  Expiry (optional)
                </label>
                <input
                  id="inv-expiry"
                  type="date"
                  value={expiryDate}
                  onChange={(e) => setExpiryDate(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={upsertMutation.isPending}
              className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-60"
            >
              {upsertMutation.isPending ? "Saving..." : "Save Stock Item"}
            </button>
          </div>
        </form>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="flex items-center gap-2 text-base font-semibold text-slate-900">
            <UploadCloud className="h-5 w-5 text-brand-600" aria-hidden="true" />
            Bulk CSV Upload
          </h2>
          <p className="mt-1 text-xs text-slate-600">
            Required columns: <code>source_product_id</code> (or <code>medicine_id</code> /{" "}
            <code>brand_name</code>), <code>quantity</code>, <code>selling_price_inr</code>, and optional{" "}
            <code>expiry_date</code>.
          </p>

          <label className="mt-4 flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-300 p-6 text-center hover:border-brand-500">
            <span className="text-sm font-medium text-slate-700">Choose inventory CSV file</span>
            <input
              type="file"
              accept=".csv,text/csv"
              className="hidden"
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) csvMutation.mutate(f);
              }}
            />
          </label>

          {csvResult && (
            <div className="mt-4 rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
              <div className="font-semibold text-slate-900">
                Upload complete: {csvResult.created} created, {csvResult.updated} updated,{" "}
                {csvResult.skipped} skipped
              </div>
              {csvResult.errors.length > 0 && (
                <ul className="mt-2 list-disc pl-4 text-red-700">
                  {csvResult.errors.slice(0, 5).map((err) => (
                    <li key={err.row_number}>
                      Row {err.row_number} ({err.identifier}): {err.error}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-base font-semibold text-slate-900">
            Current Inventory ({inventoryQuery.data?.total ?? 0})
          </h2>
          <div className="flex items-center gap-3">
            <input
              type="search"
              value={filterText}
              onChange={(e) => setFilterText(e.target.value)}
              placeholder="Filter stocked medicines..."
              className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
            />
            <label className="flex items-center gap-1.5 text-xs font-medium text-slate-700">
              <input
                type="checkbox"
                checked={lowStockOnly}
                onChange={(e) => setLowStockOnly(e.target.checked)}
              />
              Low stock (&le;10)
            </label>
          </div>
        </div>

        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 text-xs uppercase text-slate-500">
              <tr>
                <th className="py-2 pr-4">Medicine</th>
                <th className="py-2 pr-4">Category</th>
                <th className="py-2 pr-4">Qty</th>
                <th className="py-2 pr-4">Price</th>
                <th className="py-2 pr-4">Status</th>
                <th className="py-2 pr-4">Updated</th>
                <th className="py-2 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {inventoryQuery.data?.items.map((item) => (
                <tr key={item.id}>
                  <td className="py-2.5 pr-4">
                    <div className="font-medium text-slate-900">{item.medicine.brand_name}</div>
                    <div className="text-xs text-slate-500">
                      {item.medicine.generic_name || "-"} {item.medicine.strength || ""}
                    </div>
                  </td>
                  <td className="py-2.5 pr-4 text-xs text-slate-600">{item.medicine.category || "-"}</td>
                  <td className="py-2.5 pr-4 font-semibold">{item.quantity}</td>
                  <td className="py-2.5 pr-4">₹{item.selling_price_inr.toFixed(2)}</td>
                  <td className="py-2.5 pr-4">
                    <span
                      className={`inline-block rounded-full border px-2 py-0.5 text-xs font-medium ${
                        STATUS_STYLES[item.verification_status]
                      }`}
                    >
                      {item.verification_status}
                    </span>
                  </td>
                  <td className="py-2.5 pr-4 text-xs text-slate-500">
                    {new Date(item.last_updated).toLocaleDateString()}
                  </td>
                  <td className="py-2.5 text-right">
                    <div className="inline-flex items-center gap-1.5">
                      <button
                        type="button"
                        onClick={() => quickAdjustMutation.mutate({ id: item.id, nextQty: item.quantity + 5 })}
                        className="rounded border border-slate-200 px-2 py-0.5 text-xs hover:bg-slate-50"
                      >
                        +5
                      </button>
                      <button
                        type="button"
                        onClick={() => quickAdjustMutation.mutate({ id: item.id, nextQty: item.quantity - 1 })}
                        className="rounded border border-slate-200 px-2 py-0.5 text-xs hover:bg-slate-50"
                      >
                        -1
                      </button>
                      <button
                        type="button"
                        aria-label={`Delete ${item.medicine.brand_name}`}
                        onClick={() => deleteMutation.mutate(item.id)}
                        className="rounded p-1 text-red-600 hover:bg-red-50"
                      >
                        <Trash2 className="h-4 w-4" aria-hidden="true" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
              {inventoryQuery.data?.items.length === 0 && (
                <tr>
                  <td colSpan={7} className="py-6 text-center text-sm text-slate-500">
                    No inventory items found.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="flex items-center gap-2 text-base font-semibold text-slate-900">
          <History className="h-5 w-5 text-brand-600" aria-hidden="true" />
          Recent Stock Movements (ML Audit Trail)
        </h2>
        <div className="mt-3 space-y-2 text-xs">
          {movementsQuery.data?.slice(0, 8).map((m) => (
            <div key={m.id} className="flex flex-wrap items-center justify-between rounded-lg bg-slate-50 px-3 py-2">
              <span className="font-medium text-slate-800">
                {m.brand_name} • <span className="uppercase text-slate-500">{m.movement_type}</span>
              </span>
              <span className="text-slate-600">
                {m.opening_stock} &rarr; {m.closing_stock} ({m.quantity_delta >= 0 ? "+" : ""}
                {m.quantity_delta})
              </span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
