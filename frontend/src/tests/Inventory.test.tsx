import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import App from "../App";

describe("Pharmacy Inventory Page", () => {
  it("prompts for pharmacy_owner login when unauthenticated", () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => ({ status: "ok" }),
      })
    );
    window.history.pushState({}, "", "/pharmacy/inventory");
    render(<App />);
    expect(screen.getByText(/Please sign in as a/i)).toBeInTheDocument();
  });
});
