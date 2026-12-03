import { beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import App from "../App";

const mockApiGet = vi.fn();

vi.mock("../services/api", async () => {
  const actual = await vi.importActual<any>("../services/api");
  return {
    ...actual,
    api: {
      get: (...args: any[]) => mockApiGet(...args),
      post: vi.fn().mockResolvedValue({ data: {} }),
      put: vi.fn().mockResolvedValue({ data: {} }),
      delete: vi.fn().mockResolvedValue({ data: {} }),
      interceptors: {
        request: { use: vi.fn() },
        response: { use: vi.fn() },
      },
    },
  };
});

describe("Government Market Prices UI", () => {
  beforeEach(() => {
    localStorage.clear();
    mockApiGet.mockReset();
  });

  it("shows honest unavailable-data message when no official prices exist", async () => {
    mockApiGet.mockImplementation((url: string) => {
      if (url === "/markets/prices") {
        return Promise.resolve({
          data: {
            available: false,
            message: "No government-reported market price records matched your filter.",
            last_successful_sync_at: null,
            price_freshness_note: "Government mandi prices are periodic reported prices.",
            records: [],
          },
        });
      }
      if (url === "/markets/sources") {
        return Promise.resolve({
          data: [
            {
              id: 1,
              name: "AGMARKNET via data.gov.in",
              description: "Official OGD API",
              last_successful_sync_at: null,
            },
          ],
        });
      }
      return Promise.resolve({ data: [] });
    });

    window.history.pushState({}, "", "/market-prices");
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText(/Government Market Data Unavailable/i)).toBeInTheDocument();
      expect(screen.getByText(/Configured Government Market Data Sources/i)).toBeInTheDocument();
    });
  });

  it("renders reported arrival dates, source names, and MSP vs Mandi Modal badges", async () => {
    mockApiGet.mockImplementation((url: string) => {
      if (url === "/markets/prices") {
        return Promise.resolve({
          data: {
            available: true,
            count: 1,
            last_successful_sync_at: "2026-12-01T10:00:00Z",
            price_freshness_note: "Periodic reported prices; check arrival_date.",
            records: [
              {
                id: 1,
                market_id: 1,
                commodity_name: "Tomato",
                variety: "Hybrid",
                state: "Karnataka",
                district: "Kolar",
                market_name: "Kolar APMC",
                arrival_date: "2026-12-01",
                min_price: 1800,
                max_price: 2400,
                modal_price: 2100,
                price_unit: "INR/quintal",
                price_type: "mandi_modal",
                source_name: "AGMARKNET via data.gov.in",
                source_record_id: "dgov-2026-12-01-0",
                is_official: true,
                created_at: "2026-12-01T10:00:00Z",
              },
            ],
          },
        });
      }
      return Promise.resolve({ data: [] });
    });

    window.history.pushState({}, "", "/market-prices");
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText("Kolar APMC")).toBeInTheDocument();
      expect(screen.getByText(/Reported: 2026-12-01/i)).toBeInTheDocument();
      expect(screen.getByText("Mandi Modal")).toBeInTheDocument();
      expect(screen.getByText(/dgov-2026-12-01-0/i)).toBeInTheDocument();
    });
  });
});
