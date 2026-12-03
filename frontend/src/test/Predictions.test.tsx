import { beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import App from "../App";

// Recharts ResponsiveContainer requires ResizeObserver in jsdom
class MockResizeObserver {
  observe() {}
  unobserve() {}
  disconnect() {}
}
(globalThis as any).ResizeObserver = MockResizeObserver;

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

describe("ML Price Predictions UI", () => {
  beforeEach(() => {
    localStorage.clear();
    mockApiGet.mockReset();
  });

  it("shows honest insufficient-data notice instead of fabricated forecast", async () => {
    mockApiGet.mockImplementation((url: string) => {
      if (url === "/catalogue/crops") {
        return Promise.resolve({
          data: [{ id: 1, name: "Tomato", slug: "tomato", unit: "quintal" }],
        });
      }
      if (url === "/markets/") {
        return Promise.resolve({ data: [] });
      }
      if (url === "/markets/prices/history") {
        return Promise.resolve({ data: [] });
      }
      if (url === "/ml/predict") {
        return Promise.resolve({
          data: {
            status: "insufficient_data",
            commodity_name: "Tomato",
            market_name: "All Karnataka Markets",
            price_unit: "INR/quintal",
            forecasts: [],
            uncertainty_note: "Forecast withheld due to insufficient historical data.",
            insufficient_data_reason:
              "Only 12 daily historical observations found for Tomato; need at least 45 days for a 7-day time-series forecast.",
          },
        });
      }
      return Promise.resolve({ data: [] });
    });

    window.history.pushState({}, "", "/predictions");
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText(/Forecast Unavailable \(insufficient_data\)/i)).toBeInTheDocument();
      expect(screen.getByText(/Only 12 daily historical observations found/i)).toBeInTheDocument();
    });
  });

  it("renders 3-model comparison metrics, WF CV RMSE, and forecast limitations banner", async () => {
    mockApiGet.mockImplementation((url: string) => {
      if (url === "/catalogue/crops") {
        return Promise.resolve({
          data: [{ id: 1, name: "Tomato", slug: "tomato", unit: "quintal" }],
        });
      }
      if (url === "/markets/") {
        return Promise.resolve({
          data: [
            { id: 1, name: "Kolar", district: "Kolar", state: "Karnataka" },
            { id: 2, name: "Bengaluru", district: "Bengaluru Urban", state: "Karnataka" },
          ],
        });
      }
      if (url === "/markets/prices/history") {
        return Promise.resolve({
          data: [
            {
              id: 101,
              market_id: 1,
              commodity_name: "Tomato",
              state: "Karnataka",
              district: "Kolar",
              market_name: "Kolar",
              arrival_date: "2020-09-24",
              min_price: 1800,
              max_price: 2300,
              modal_price: 2150,
              price_unit: "INR/quintal",
              price_type: "mandi_modal",
              source_name: "AGMARKNET Historical Archive",
              is_official: true,
              created_at: "2026-12-02T10:00:00Z",
            },
          ],
        });
      }
      if (url === "/ml/predict") {
        return Promise.resolve({
          data: {
            status: "ok",
            commodity_name: "Tomato",
            market_name: "All Karnataka Markets",
            last_actual_date: "2020-09-24",
            last_actual_price: 2150,
            price_unit: "INR/quintal",
            model_used: "XGBoostRegressor",
            model_version: "v20261202_xgboostregressor",
            prediction_generated_at: "2026-12-02T17:30:00Z",
            evaluation_metrics: {
              mae: 212.5,
              rmse: 289.4,
              mape: 11.2,
              smape: 10.6,
              training_rows: 1360,
              validation_rows: 340,
              train_start_date: "2016-01-01",
              train_end_date: "2020-09-24",
              validation_method: "time_ordered_80_20_chronological",
              model_comparison: {
                LinearRegression: {
                  mae: 245.1,
                  rmse: 330.2,
                  walk_forward_rmse: 341.0,
                  mape: 13.1,
                  smape: 12.4,
                },
                RandomForestRegressor: {
                  mae: 219.8,
                  rmse: 298.6,
                  walk_forward_rmse: 312.5,
                  mape: 11.8,
                  smape: 11.1,
                },
                XGBoostRegressor: {
                  mae: 212.5,
                  rmse: 289.4,
                  walk_forward_rmse: 304.2,
                  mape: 11.2,
                  smape: 10.6,
                },
              },
            },
            forecasts: [
              {
                target_date: "2020-09-25",
                horizon_days: 1,
                predicted_price: 2180,
                lower_bound: 1890,
                upper_bound: 2470,
              },
            ],
            uncertainty_note: "Based on chronological 80/20 time-ordered validation.",
            weather_context: {
              available: true,
              district: "Kolar",
              temperature_c: 26,
              humidity_pct: 64,
              forecast_7d_rain_mm: 8.5,
              advisory: "Clear harvest conditions.",
              provider: "Open-Meteo",
            },
          },
        });
      }
      return Promise.resolve({ data: [] });
    });

    window.history.pushState({}, "", "/predictions");
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText(/Chronological Validation/i)).toBeInTheDocument();
      expect(screen.getByText("LinearRegression")).toBeInTheDocument();
      expect(screen.getByText("RandomForestRegressor")).toBeInTheDocument();
      expect(screen.getAllByText("XGBoostRegressor").length).toBeGreaterThanOrEqual(1);
      expect(screen.getByText("WF CV RMSE")).toBeInTheDocument();
      expect(screen.getByText("₹304.2")).toBeInTheDocument();
      expect(screen.getByText(/Forecast Limitations:/i)).toBeInTheDocument();
      expect(screen.getByText(/2016-01-01 to 2020-09-24/i)).toBeInTheDocument();
      expect(screen.getByText(/1360 train \/ 340 val rows/i)).toBeInTheDocument();
    });
  });

  it("refuses 2017 target dates for stale historical archive and shows required warning message", async () => {
    mockApiGet.mockImplementation((url: string) => {
      if (url === "/catalogue/crops") {
        return Promise.resolve({
          data: [{ id: 52, name: "Toor Dal", slug: "toor-dal", unit: "quintal" }],
        });
      }
      if (url === "/markets/prices/history") {
        return Promise.resolve({
          data: [
            {
              id: 1,
              crop_id: 52,
              market_id: 1,
              commodity_name: "Toor Dal",
              state: "Karnataka",
              district: "Gulbarga",
              market_name: "Kalaburagi",
              arrival_date: "2017-06-20",
              min_price: 5900,
              max_price: 6500,
              modal_price: 6300,
              price_unit: "INR/quintal",
              price_type: "mandi_modal",
              source_name: "AGMARKNET 2017 Archive",
              is_official: true,
              created_at: "2026-12-03T10:00:00Z",
            },
          ],
        });
      }
      if (url === "/ml/predict") {
        return Promise.resolve({
          data: {
            status: "stale_historical_data",
            commodity_name: "Toor Dal",
            market_name: "All Karnataka Markets",
            last_actual_date: "2017-06-20",
            last_actual_price: 6300,
            price_unit: "INR/quintal",
            model_used: "LinearRegression",
            model_version: "v20261203_linearregression",
            evaluation_metrics: {
              mae: 260.77,
              rmse: 327.84,
              smape: 6.38,
              training_rows: 112,
              validation_rows: 29,
              validation_method: "time_ordered_80_20_chronological",
            },
            forecasts: [],
            uncertainty_note:
              "Forecast unavailable — updated historical data required. Latest verified market observation is 2017-06-20.",
            insufficient_data_reason: "Forecast unavailable — updated historical data required.",
          },
        });
      }
      return Promise.resolve({ data: [] });
    });

    window.history.pushState({}, "", "/predictions?commodity=Toor%20Dal");
    render(<App />);

    await waitFor(() => {
      expect(screen.getAllByText(/Forecast unavailable — updated historical data required\./i).length).toBeGreaterThanOrEqual(1);
      expect(screen.getByText(/Old report/i)).toBeInTheDocument();
      expect(screen.queryByText(/Target Date: 2017/i)).not.toBeInTheDocument();
    });
  });
});
