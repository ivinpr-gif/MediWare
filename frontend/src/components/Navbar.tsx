import { useState } from "react";
import { Link } from "react-router-dom";
import { Activity, LogOut, Menu, Pill, X } from "lucide-react";
import { useAuth } from "../context/AuthContext";

export function Navbar() {
  const { user, logout } = useAuth();
  const [menuOpen, setMenuOpen] = useState(false);

  const navLinks = (
    <>
      <Link to="/" onClick={() => setMenuOpen(false)} className="text-slate-600 hover:text-brand-700">
        Home
      </Link>
      <Link to="/search" onClick={() => setMenuOpen(false)} className="text-slate-600 hover:text-brand-700">
        Search Medicines
      </Link>
      <Link to="/shortages" onClick={() => setMenuOpen(false)} className="text-slate-600 hover:text-brand-700">
        Shortage Risk
      </Link>
      {user?.role === "customer" && (
        <Link
          to="/reservations"
          onClick={() => setMenuOpen(false)}
          className="text-slate-600 hover:text-brand-700"
        >
          My Reservations
        </Link>
      )}
      {user?.role === "pharmacy_owner" && (
        <>
          <Link
            to="/pharmacy/dashboard"
            onClick={() => setMenuOpen(false)}
            className="text-slate-600 hover:text-brand-700"
          >
            Dashboard
          </Link>
          <Link
            to="/pharmacy/inventory"
            onClick={() => setMenuOpen(false)}
            className="text-slate-600 hover:text-brand-700"
          >
            Inventory
          </Link>
          <Link
            to="/pharmacy/reservations"
            onClick={() => setMenuOpen(false)}
            className="text-slate-600 hover:text-brand-700"
          >
            Reservations
          </Link>
        </>
      )}
      {user?.role === "admin" && (
        <Link
          to="/admin/dashboard"
          onClick={() => setMenuOpen(false)}
          className="text-slate-600 hover:text-brand-700"
        >
          Admin Console
        </Link>
      )}
    </>
  );

  return (
    <header className="border-b border-slate-200 bg-white">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-2 focus:z-50 focus:rounded-lg focus:bg-brand-700 focus:px-3 focus:py-1.5 focus:text-xs focus:font-semibold focus:text-white"
      >
        Skip to main content
      </a>

      <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3">
        <Link to="/" className="flex items-center gap-2 text-lg font-bold text-brand-700">
          <Pill className="h-6 w-6 text-brand-600" aria-hidden="true" />
          <span>MediWare</span>
        </Link>

        <button
          type="button"
          aria-label="Toggle navigation menu"
          aria-expanded={menuOpen}
          onClick={() => setMenuOpen((prev) => !prev)}
          className="rounded-lg border border-slate-200 p-2 text-slate-700 md:hidden"
        >
          {menuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>

        <nav aria-label="Primary navigation" className="hidden items-center gap-4 text-sm font-medium md:flex">
          {navLinks}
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

      {menuOpen && (
        <nav aria-label="Mobile navigation" className="flex flex-col gap-3 border-t border-slate-100 px-4 py-4 text-sm font-medium md:hidden">
          {navLinks}
          {user ? (
            <button
              type="button"
              onClick={() => {
                setMenuOpen(false);
                logout();
              }}
              className="mt-2 inline-flex w-fit items-center gap-1 rounded-lg border border-slate-200 px-3 py-1.5 text-slate-700"
            >
              <LogOut className="h-4 w-4" aria-hidden="true" />
              Sign out
            </button>
          ) : (
            <div className="flex gap-3 pt-2">
              <Link to="/login" onClick={() => setMenuOpen(false)} className="text-slate-700">
                Sign in
              </Link>
              <Link
                to="/register"
                onClick={() => setMenuOpen(false)}
                className="rounded-lg bg-brand-600 px-3.5 py-1.5 text-white"
              >
                Register
              </Link>
            </div>
          )}
        </nav>
      )}
    </header>
  );
}
