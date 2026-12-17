import { useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { Activity, LogOut, Menu, X } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { BrandLogo } from "./BrandLogo";

export function Navbar() {
  const { user, logout } = useAuth();
  const [menuOpen, setMenuOpen] = useState(false);
  const { pathname } = useLocation();

  const homeTarget = user ? "/" : "/home";
  const isHomeActive = pathname === "/home" || (Boolean(user) && pathname === "/");

  const linkClass = (path: string) =>
    `transition-colors duration-150 ${
      pathname === path
        ? "font-semibold text-primary"
        : "text-espresso hover:text-primary"
    }`;

  const navLinks = (
    <>
      <Link
        to={homeTarget}
        onClick={() => setMenuOpen(false)}
        className={`transition-colors duration-150 ${
          isHomeActive ? "font-semibold text-primary" : "text-espresso hover:text-primary"
        }`}
      >
        Home
      </Link>
      <Link to="/search" onClick={() => setMenuOpen(false)} className={linkClass("/search")}>
        Search Medicines
      </Link>
      <Link to="/shortages" onClick={() => setMenuOpen(false)} className={linkClass("/shortages")}>
        Shortage Risk
      </Link>
      {user?.role === "customer" && (
        <Link
          to="/reservations"
          onClick={() => setMenuOpen(false)}
          className={linkClass("/reservations")}
        >
          My Reservations
        </Link>
      )}
      {user?.role === "pharmacy_owner" && (
        <>
          <Link
            to="/pharmacy/dashboard"
            onClick={() => setMenuOpen(false)}
            className={linkClass("/pharmacy/dashboard")}
          >
            Dashboard
          </Link>
          <Link
            to="/pharmacy/inventory"
            onClick={() => setMenuOpen(false)}
            className={linkClass("/pharmacy/inventory")}
          >
            Inventory
          </Link>
          <Link
            to="/pharmacy/reservations"
            onClick={() => setMenuOpen(false)}
            className={linkClass("/pharmacy/reservations")}
          >
            Reservations
          </Link>
        </>
      )}
      {user?.role === "admin" && (
        <Link
          to="/admin/dashboard"
          onClick={() => setMenuOpen(false)}
          className={linkClass("/admin/dashboard")}
        >
          Admin Console
        </Link>
      )}
    </>
  );

  return (
    <header className="sticky top-0 z-40 border-b border-surface-muted bg-surface/95 backdrop-blur-md">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-2 focus:z-50 focus:rounded-full focus:bg-primary focus:px-4 focus:py-1.5 focus:text-xs focus:font-semibold focus:text-white"
      >
        Skip to main content
      </a>

      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-4 px-4 sm:px-6">
        <Link
          to="/"
          className="flex items-center rounded-lg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
        >
          <BrandLogo size="sm" showTagline />
        </Link>

        <button
          type="button"
          aria-label="Toggle navigation menu"
          aria-expanded={menuOpen}
          onClick={() => setMenuOpen((prev) => !prev)}
          className="rounded-full border border-outline-warm bg-surface-card p-2 text-espresso md:hidden"
        >
          {menuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>

        <nav aria-label="Primary navigation" className="hidden items-center gap-5 text-sm font-medium md:flex">
          {navLinks}
          {user ? (
            <div className="flex items-center gap-2.5 pl-2">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-secondary-container px-3 py-1 text-xs font-semibold text-on-secondary-container">
                <Activity className="h-3.5 w-3.5 text-primary" aria-hidden="true" />
                {user.full_name} ({user.role})
              </span>
              <button
                type="button"
                onClick={logout}
                className="inline-flex items-center gap-1 rounded-full border border-outline-warm bg-surface-card px-3.5 py-1.5 text-xs font-semibold text-espresso hover:bg-surface-alt"
              >
                <LogOut className="h-3.5 w-3.5" aria-hidden="true" />
                Sign out
              </button>
            </div>
          ) : (
            <div className="flex items-center gap-2 pl-2">
              <Link
                to="/login"
                className="rounded-full px-4 py-2 text-sm font-semibold text-espresso hover:bg-surface-alt"
              >
                Sign in
              </Link>
              <Link
                to="/register"
                className="rounded-full bg-primary px-5 py-2 text-sm font-semibold text-white shadow-sm hover:bg-primary-dark"
              >
                Get Started
              </Link>
            </div>
          )}
        </nav>
      </div>

      {menuOpen && (
        <nav
          aria-label="Mobile navigation"
          className="flex flex-col gap-3 border-t border-surface-muted bg-surface-alt px-4 py-4 text-sm font-medium md:hidden"
        >
          {navLinks}
          {user ? (
            <button
              type="button"
              onClick={() => {
                setMenuOpen(false);
                logout();
              }}
              className="mt-2 inline-flex w-fit items-center gap-1 rounded-full border border-outline-warm bg-surface-card px-4 py-1.5 text-espresso"
            >
              <LogOut className="h-4 w-4" aria-hidden="true" />
              Sign out
            </button>
          ) : (
            <div className="flex gap-3 pt-2">
              <Link
                to="/login"
                onClick={() => setMenuOpen(false)}
                className="rounded-full border border-outline-warm bg-surface-card px-4 py-2 text-espresso"
              >
                Sign in
              </Link>
              <Link
                to="/register"
                onClick={() => setMenuOpen(false)}
                className="rounded-full bg-primary px-5 py-2 text-white"
              >
                Get Started
              </Link>
            </div>
          )}
        </nav>
      )}
    </header>
  );
}
