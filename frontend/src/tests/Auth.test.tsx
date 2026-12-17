import { render, screen, fireEvent } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import App from "../App";

describe("MediWare Phase 1 Frontend Shell", () => {
  it("renders safety disclaimer and login page first when unauthenticated", () => {
    window.history.pushState({}, "", "/");
    render(<App />);
    expect(screen.getByRole("note", { name: /medical safety disclaimer/i })).toHaveTextContent(
      /Please consult a doctor or pharmacist before using any alternative/i
    );
    expect(screen.getByRole("heading", { name: /Sign in to MediWare/i })).toBeInTheDocument();
  });

  it("renders home overview at /home when browsing without signing in", () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => ({ status: "ok", app: "MediWare", database: "sqlite" }),
      })
    );

    window.history.pushState({}, "", "/home");
    render(<App />);
    expect(screen.getByText(/Verified Medicine Availability/i)).toBeInTheDocument();
  });

  it("toggles pharmacy profile fields on registration when selecting Pharmacy Owner", () => {
    window.history.pushState({}, "", "/register");
    render(<App />);

    expect(screen.queryByLabelText(/Pharmacy Name/i)).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Pharmacy Owner/i }));
    expect(screen.getByLabelText(/Pharmacy Name/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Latitude/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Longitude/i)).toBeInTheDocument();
  });
});
