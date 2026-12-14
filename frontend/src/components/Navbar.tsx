import { Link } from "react-router-dom";
import { Activity, LogOut, Pill } from "lucide-react";
import { useAuth } from "../context/AuthContext";

export function Navbar() {
  const { user, logout } = useAuth();

  return (
    <header className="border-b border-slate-200 bg-white">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3">
        <Link to="/" className="flex items-center gap-2 text-lg font-bold text-brand-700">
          <Pill className="h-6 w-6 text-brand-600" aria-hidden="true" />
          <span>MediFind</span>
        </Link>

        <nav className="flex items-center gap-4 text-sm font-medium">
          <Link to="/" className="text-slate-600 hover:text-brand-700">
            Home
          </Link>
          <Link to="/search" className="text-slate-600 hover:text-brand-700">
            Search Medicines
          </Link>
          {user?.role === "customer" && (
            <Link to="/reservations" className="text-slate-600 hover:text-brand-700">
              My Reservations
            </Link>
          )}
          {user?.role === "pharmacy_owner" && (
            <>
              <Link to="/pharmacy/inventory" className="text-slate-600 hover:text-brand-700">
                Inventory
              </Link>
              <Link to="/pharmacy/reservations" className="text-slate-600 hover:text-brand-700">
                Reservations
              </Link>
            </>
          )}
          {user ? (
            <>
              <span className="inline-flex items-center gap-1.5 rounded-full bg-brand-50 px-3 py-1 text-xs font-semibold text-brand-700">
                <Activity className="h-3.5 w-3.5" aria-hidden="true" />
                {user.full_name} ({user.role})
              </span>
              <button
                type="button"
                onClick={logout}
                className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-3 py-1.5 text-slate-700 hover:bg-slate-100"
              >
                <LogOut className="h-4 w-4" aria-hidden="true" />
                Sign out
              </button>
            </>
          ) : (
            <>
              <Link to="/login" className="text-slate-700 hover:text-brand-700">
                Sign in
              </Link>
              <Link
                to="/register"
                className="rounded-lg bg-brand-600 px-3.5 py-1.5 text-white hover:bg-brand-700"
              >
                Register
              </Link>
            </>
          )}
        </nav>
      </div>
    </header>
  );
}
