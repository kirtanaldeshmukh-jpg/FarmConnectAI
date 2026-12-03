import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import App from "../App";

const mockApiGet = vi.fn();
const mockApiPost = vi.fn();

vi.mock("../components/KarnatakaMandiMap", () => ({
  KarnatakaMandiMap: () => <div data-testid="mandi-map" />,
}));

vi.mock("../services/api", async () => {
  const actual = await vi.importActual<any>("../services/api");
  return {
    ...actual,
    api: {
      get: (...args: any[]) => mockApiGet(...args),
      post: (...args: any[]) => mockApiPost(...args),
      put: vi.fn().mockResolvedValue({ data: {} }),
      delete: vi.fn().mockResolvedValue({ data: {} }),
      interceptors: {
        request: { use: vi.fn() },
        response: { use: vi.fn() },
      },
    },
  };
});

describe("Market Advisor UI & Recalculation", () => {
  beforeEach(() => {
    localStorage.clear();
    mockApiGet.mockReset();
    mockApiPost.mockReset();
  });

  it("displays historical freshness warning and recalculates net revenue when inputs change", async () => {
    mockApiGet.mockImplementation((url: string) => {
      if (url === "/catalogue/crops") {
        return Promise.resolve({
          data: [{ id: 52, name: "Toor Dal", slug: "toor-dal" }],
        });
      }
      return Promise.resolve({ data: [] });
    });

    mockApiPost.mockImplementation((url: string, payload: any) => {
      if (url === "/markets/recommend") {
        const qty = payload.quantity_quintals;
        const net = qty * 5200 - qty * 50 - payload.loading_handling_cost_inr - payload.other_expenses_inr;
        return Promise.resolve({
          data: {
            crop_name: "Toor Dal",
            quantity_quintals: qty,
            price_basis_note: "Prioritizes latest stored official government mandi modal prices.",
            cost_estimation_note: "Distance uses straight-line km. 1 additional market(s) lacked APMC coordinates.",
            price_freshness_status: "historical_archive_only",
            newest_price_date: "2017-06-20",
            oldest_price_date: "2017-06-20",
            freshness_warning:
              "Historical Data Notice: No current/recent (<30 days) government mandi prices exist for Toor Dal (2017-06-20).",
            skipped_missing_coordinates_count: 1,
            excluded_stale_markets_count: 0,
            recommendations: [
              {
                market_id: 1,
                market_name: "Kalaburagi",
                district: "Kalaburagi",
                state: "Karnataka",
                latitude: 17.3297,
                longitude: 76.8343,
                distance_km: 20,
                latest_modal_price: 5200,
                latest_price_date: "2017-06-20",
                price_age_days: 3452,
                is_historical: true,
                source_name: "AGMARKNET Historical Archive",
                expected_gross_revenue_inr: qty * 5200,
                estimated_transport_cost_inr: qty * 50,
                loading_handling_cost_inr: payload.loading_handling_cost_inr,
                other_expenses_inr: payload.other_expenses_inr,
                estimated_net_revenue_inr: net,
                recommendation_reason: "Highest estimated net revenue.",
                is_recommended: true,
              },
            ],
          },
        });
      }
      return Promise.resolve({ data: {} });
    });

    window.history.pushState({}, "", "/advisor");
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText(/Historical Data Notice:/i)).toBeInTheDocument();
      expect(screen.getByText(/Old report/i)).toBeInTheDocument();
      expect(screen.getByText(/₹1,27,900/i)).toBeInTheDocument();
    });

    // Change quantity to 40, submit Compare Karnataka Markets -> verify recalculated net revenue
    const qtyInput = screen.getAllByDisplayValue("25")[0] as HTMLInputElement;
    fireEvent.change(qtyInput, { target: { value: "40" } });
    fireEvent.click(screen.getByRole("button", { name: /Compare Karnataka Markets/i }));

    await waitFor(() => {
      expect(mockApiPost).toHaveBeenLastCalledWith(
        "/markets/recommend",
        expect.objectContaining({ quantity_quintals: 40 })
      );
      expect(screen.getByText(/₹2,05,150/i)).toBeInTheDocument();
    });
  });
});
