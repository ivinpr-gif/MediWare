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
    <div className="mx-auto mt-8 max-w-lg rounded-3xl border border-surface-muted bg-surface-card p-8 shadow-warm">
      <h1 className="font-display text-2xl font-bold text-espresso">Create your MediWare account</h1>
      <p className="mt-1.5 text-sm text-espresso-muted">
        Choose Customer to search &amp; reserve medicines, or Pharmacy Owner to manage stock.
      </p>

      {error && (
        <div
          role="alert"
          className="mt-4 rounded-xl border border-status-unavailable/20 bg-status-unavailable-bg p-3 text-sm font-medium text-status-unavailable"
        >
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit} className="mt-6 space-y-4">
        <div className="grid grid-cols-2 gap-3" role="group" aria-label="Account role">
          <button
            type="button"
            onClick={() => setRole("customer")}
            className={`rounded-full border px-3 py-2 text-sm font-semibold transition-colors ${
              role === "customer"
                ? "border-primary bg-primary-container text-primary"
                : "border-surface-muted bg-surface-alt text-espresso-muted hover:text-espresso"
            }`}
          >
            Customer
          </button>
          <button
            type="button"
            onClick={() => setRole("pharmacy_owner")}
            className={`rounded-full border px-3 py-2 text-sm font-semibold transition-colors ${
              role === "pharmacy_owner"
                ? "border-primary bg-primary-container text-primary"
                : "border-surface-muted bg-surface-alt text-espresso-muted hover:text-espresso"
            }`}
          >
            Pharmacy Owner
          </button>
        </div>

        <div>
          <label htmlFor="reg-name" className="block text-sm font-medium text-espresso">
            Full name
          </label>
          <input
            id="reg-name"
            type="text"
            required
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            className="mt-1 w-full rounded-xl border border-outline-warm bg-surface-card px-3.5 py-2 text-sm text-espresso focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/15"
            placeholder="Asha Rao"
          />
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label htmlFor="reg-email" className="block text-sm font-medium text-espresso">
              Email
            </label>
            <input
              id="reg-email"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="mt-1 w-full rounded-xl border border-outline-warm bg-surface-card px-3.5 py-2 text-sm text-espresso focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/15"
            />
          </div>
          <div>
            <label htmlFor="reg-password" className="block text-sm font-medium text-espresso">
              Password (8+ chars)
            </label>
            <input
              id="reg-password"
              type="password"
              minLength={8}
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="mt-1 w-full rounded-xl border border-outline-warm bg-surface-card px-3.5 py-2 text-sm text-espresso focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/15"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label htmlFor="reg-city" className="block text-sm font-medium text-espresso">
              City
            </label>
            <input
              id="reg-city"
              type="text"
              required
              value={city}
              onChange={(e) => setCity(e.target.value)}
              className="mt-1 w-full rounded-xl border border-outline-warm bg-surface-card px-3.5 py-2 text-sm text-espresso focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/15"
            />
          </div>
          <div>
            <label htmlFor="reg-locality" className="block text-sm font-medium text-espresso">
              Locality
            </label>
            <input
              id="reg-locality"
              type="text"
              required={role === "pharmacy_owner"}
              value={locality}
              onChange={(e) => setLocality(e.target.value)}
              className="mt-1 w-full rounded-xl border border-outline-warm bg-surface-card px-3.5 py-2 text-sm text-espresso focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/15"
              placeholder="Indiranagar"
            />
          </div>
        </div>

        {role === "pharmacy_owner" && (
          <div className="space-y-3 rounded-2xl border border-surface-muted bg-secondary-container/60 p-4">
            <h2 className="font-display text-sm font-bold text-espresso">Pharmacy Profile</h2>
            <div>
              <label htmlFor="pharm-name" className="block text-xs font-medium text-espresso">
                Pharmacy Name
              </label>
              <input
                id="pharm-name"
                type="text"
                required
                value={pharmacyName}
                onChange={(e) => setPharmacyName(e.target.value)}
                className="mt-1 w-full rounded-xl border border-outline-warm bg-surface-card px-3 py-2 text-sm text-espresso focus:border-primary focus:outline-none"
                placeholder="Metro Chemists - Indiranagar"
              />
            </div>
            <div className="grid grid-cols-3 gap-3">
              <div>
                <label htmlFor="pharm-lat" className="block text-xs font-medium text-espresso">
                  Latitude
                </label>
                <input
                  id="pharm-lat"
                  type="number"
                  step="any"
                  required
                  value={latitude}
                  onChange={(e) => setLatitude(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-outline-warm bg-surface-card px-2.5 py-1.5 text-sm tabular-nums text-espresso"
                />
              </div>
              <div>
                <label htmlFor="pharm-lng" className="block text-xs font-medium text-espresso">
                  Longitude
                </label>
                <input
                  id="pharm-lng"
                  type="number"
                  step="any"
                  required
                  value={longitude}
                  onChange={(e) => setLongitude(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-outline-warm bg-surface-card px-2.5 py-1.5 text-sm tabular-nums text-espresso"
                />
              </div>
              <div>
                <label htmlFor="pharm-tier" className="block text-xs font-medium text-espresso">
                  Size Tier
                </label>
                <select
                  id="pharm-tier"
                  value={sizeTier}
                  onChange={(e) => setSizeTier(e.target.value as "small" | "medium" | "large")}
                  className="mt-1 w-full rounded-xl border border-outline-warm bg-surface-card px-2 py-1.5 text-sm text-espresso"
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
          className="w-full rounded-full bg-primary py-2.5 text-sm font-semibold text-white transition-colors hover:bg-primary-dark disabled:opacity-60"
        >
          {submitting ? "Creating account..." : "Register"}
        </button>
      </form>

      <p className="mt-6 text-center text-sm text-espresso-muted">
        Already registered?{" "}
        <Link to="/login" className="font-semibold text-primary hover:underline">
          Sign in
        </Link>
      </p>
    </div>
  );
}
