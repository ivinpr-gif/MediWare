import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();

  const [role, setRole] = useState<"customer" | "pharmacy_owner">("customer");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [city, setCity] = useState("Bengaluru");
  const [locality, setLocality] = useState("");

  const [pharmacyName, setPharmacyName] = useState("");
  const [latitude, setLatitude] = useState("12.9716");
  const [longitude, setLongitude] = useState("77.5946");
  const [sizeTier, setSizeTier] = useState<"small" | "medium" | "large">("medium");

  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await register({
        email,
        password,
        full_name: fullName,
        role,
        city,
        locality: locality || undefined,
        pharmacy:
          role === "pharmacy_owner"
            ? {
                name: pharmacyName,
                city,
                locality: locality || "Central",
                latitude: parseFloat(latitude),
                longitude: parseFloat(longitude),
                size_tier: sizeTier,
              }
            : undefined,
      });
      navigate("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Registration failed");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="mx-auto mt-8 max-w-lg rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
      <h1 className="text-2xl font-bold text-slate-900">Create your MediFind account</h1>
      <p className="mt-1 text-sm text-slate-600">
        Choose Customer to search &amp; reserve medicines, or Pharmacy Owner to manage stock.
      </p>

      {error && (
        <div role="alert" className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit} className="mt-6 space-y-4">
        <div className="grid grid-cols-2 gap-3" role="group" aria-label="Account role">
          <button
            type="button"
            onClick={() => setRole("customer")}
            className={`rounded-lg border px-3 py-2 text-sm font-medium ${
              role === "customer"
                ? "border-brand-600 bg-brand-50 text-brand-700"
                : "border-slate-200 text-slate-600"
            }`}
          >
            Customer
          </button>
          <button
            type="button"
            onClick={() => setRole("pharmacy_owner")}
            className={`rounded-lg border px-3 py-2 text-sm font-medium ${
              role === "pharmacy_owner"
                ? "border-brand-600 bg-brand-50 text-brand-700"
                : "border-slate-200 text-slate-600"
            }`}
          >
            Pharmacy Owner
          </button>
        </div>

        <div>
          <label htmlFor="reg-name" className="block text-sm font-medium text-slate-700">
            Full name
          </label>
          <input
            id="reg-name"
            type="text"
            required
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            placeholder="Asha Rao"
          />
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label htmlFor="reg-email" className="block text-sm font-medium text-slate-700">
              Email
            </label>
            <input
              id="reg-email"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label htmlFor="reg-password" className="block text-sm font-medium text-slate-700">
              Password (8+ chars)
            </label>
            <input
              id="reg-password"
              type="password"
              minLength={8}
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label htmlFor="reg-city" className="block text-sm font-medium text-slate-700">
              City
            </label>
            <input
              id="reg-city"
              type="text"
              required
              value={city}
              onChange={(e) => setCity(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label htmlFor="reg-locality" className="block text-sm font-medium text-slate-700">
              Locality
            </label>
            <input
              id="reg-locality"
              type="text"
              required={role === "pharmacy_owner"}
              value={locality}
              onChange={(e) => setLocality(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              placeholder="Indiranagar"
            />
          </div>
        </div>

        {role === "pharmacy_owner" && (
          <div className="space-y-3 rounded-xl border border-brand-100 bg-brand-50/50 p-4">
            <h2 className="text-sm font-semibold text-brand-900">Pharmacy Profile</h2>
            <div>
              <label htmlFor="pharm-name" className="block text-xs font-medium text-slate-700">
                Pharmacy Name
              </label>
              <input
                id="pharm-name"
                type="text"
                required
                value={pharmacyName}
                onChange={(e) => setPharmacyName(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                placeholder="Metro Chemists - Indiranagar"
              />
            </div>
            <div className="grid grid-cols-3 gap-3">
              <div>
                <label htmlFor="pharm-lat" className="block text-xs font-medium text-slate-700">
                  Latitude
                </label>
                <input
                  id="pharm-lat"
                  type="number"
                  step="any"
                  required
                  value={latitude}
                  onChange={(e) => setLatitude(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm"
                />
              </div>
              <div>
                <label htmlFor="pharm-lng" className="block text-xs font-medium text-slate-700">
                  Longitude
                </label>
                <input
                  id="pharm-lng"
                  type="number"
                  step="any"
                  required
                  value={longitude}
                  onChange={(e) => setLongitude(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm"
                />
              </div>
              <div>
                <label htmlFor="pharm-tier" className="block text-xs font-medium text-slate-700">
                  Size Tier
                </label>
                <select
                  id="pharm-tier"
                  value={sizeTier}
                  onChange={(e) => setSizeTier(e.target.value as "small" | "medium" | "large")}
                  className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-sm"
                >
                  <option value="small">Small</option>
                  <option value="medium">Medium</option>
                  <option value="large">Large</option>
                </select>
              </div>
            </div>
          </div>
        )}

        <button
          type="submit"
          disabled={submitting}
          className="w-full rounded-lg bg-brand-600 py-2.5 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-60"
        >
          {submitting ? "Creating account..." : "Register"}
        </button>
      </form>

      <p className="mt-6 text-center text-sm text-slate-600">
        Already registered?{" "}
        <Link to="/login" className="font-semibold text-brand-700 hover:underline">
          Sign in
        </Link>
      </p>
    </div>
  );
}
