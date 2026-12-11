import { render, screen, fireEvent } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import App from "../App";

describe("MediFind Phase 1 Frontend Shell", () => {
  it("renders safety disclaimer and home heading", () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => ({ status: "ok", app: "MediFind", database: "sqlite" }),
      })
    );

    render(<App />);
    expect(screen.getByRole("note", { name: /medical safety disclaimer/i })).toHaveTextContent(
      /Please consult a doctor or pharmacist before using any alternative/i
    );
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
