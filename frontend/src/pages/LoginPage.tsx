import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { BrandLogo } from "../components/BrandLogo";
import { useAuth } from "../context/AuthContext";

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await login(email, password);
      navigate("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="mx-auto mt-10 max-w-md px-4">
      <div className="rounded-3xl border border-surface-muted bg-surface-card p-8 shadow-warm">
        <div className="mb-6 flex justify-center">
          <BrandLogo size="md" showTagline />
        </div>

        <h1 className="font-display text-2xl font-bold text-espresso">Sign in to MediWare</h1>
        <p className="mt-1.5 text-sm text-espresso-muted">
          Access verified availability, reservations, or your pharmacy dashboard.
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
          <div>
            <label htmlFor="login-email" className="block text-sm font-medium text-espresso">
              Email address
            </label>
            <input
              id="login-email"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="mt-1.5 w-full rounded-xl border border-outline-warm bg-surface-card px-3.5 py-2.5 text-sm text-espresso focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/15"
              placeholder="you@example.com"
            />
          </div>

          <div>
            <label htmlFor="login-password" className="block text-sm font-medium text-espresso">
              Password
            </label>
            <input
              id="login-password"
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="mt-1.5 w-full rounded-xl border border-outline-warm bg-surface-card px-3.5 py-2.5 text-sm text-espresso focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/15"
              placeholder="••••••••"
            />
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-full bg-primary py-2.5 text-sm font-semibold text-white transition-colors hover:bg-primary-dark disabled:opacity-60"
          >
            {submitting ? "Signing in..." : "Sign in"}
          </button>
        </form>

        <p className="mt-6 text-center text-sm text-espresso-muted">
          New to MediWare?{" "}
          <Link to="/register" className="font-semibold text-primary hover:underline">
            Create an account
          </Link>
        </p>

        <div className="mt-4 border-t border-surface-muted pt-4 text-center">
          <Link
            to="/home"
            className="text-xs font-semibold text-espresso-muted transition-colors hover:text-primary"
          >
            Continue without signing in (Browse medicines) &rarr;
          </Link>
        </div>
      </div>
    </div>
  );
}
