import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { AlertTriangle, CloudRain, Cpu, TrendingUp } from "lucide-react";
import { FreshnessBadge } from "../components/FreshnessBadge";
import { PriceChart, PriceChartPoint } from "../components/PriceChart";
import { api, KARNATAKA_DISTRICTS } from "../services/api";
import { Crop, DynamicCommodity, Market, MarketPrice, PredictionResponse } from "../types";

export const PredictionsPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const [crops, setCrops] = useState<Crop[]>([]);
  const [dynamicCommodities, setDynamicCommodities] = useState<DynamicCommodity[]>([]);
  const [markets, setMarkets] = useState<Market[]>([]);
  const [commodity, setCommodity] = useState(searchParams.get("commodity") || "Tomato");
  const [commQuery, setCommQuery] = useState("");
  const [marketName, setMarketName] = useState("");
  const [horizonDays, setHorizonDays] = useState<7 | 30>(7);
  const [district, setDistrict] = useState("Bengaluru Urban");

  const [history, setHistory] = useState<MarketPrice[]>([]);
  const [prediction, setPrediction] = useState<PredictionResponse | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    api.get<Crop[]>("/catalogue/crops").then((res) => setCrops(res.data));
    api.get<DynamicCommodity[]>("/markets/commodities").then((res) => setDynamicCommodities(res.data)).catch(() => {});
    api.get<Market[]>("/markets/").then((res) => setMarkets(res.data));
  }, []);

  const runForecast = () => {
    setLoading(true);
    const predParams: Record<string, string | number> = {
      commodity,
      horizon_days: horizonDays,
      district,
    };
    if (marketName) predParams.market_name = marketName;

    Promise.allSettled([
      api.get<MarketPrice[]>("/markets/prices/history", { params: { commodity, limit: 120 } }),
      api.get<PredictionResponse>("/ml/predict", { params: predParams }),
    ])
      .then(([hRes, pRes]) => {
        if (hRes.status === "fulfilled") setHistory(hRes.value.data);
        if (pRes.status === "fulfilled") setPrediction(pRes.value.data);
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    runForecast();
  }, [commodity, horizonDays, marketName]);

  const chartData: PriceChartPoint[] = [
    ...history.slice(-45).map((h) => ({
      date: h.arrival_date,
      actualPrice: h.modal_price,
    })),
    ...(prediction?.status === "ok"
      ? prediction.forecasts.map((f) => ({
          date: f.target_date,
          predictedPrice: f.predicted_price,
          lowerBound: f.lower_bound,
          upperBound: f.upper_bound,
        }))
      : []),
  ];

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <h1 className="text-3xl font-bold text-slate-900">ML Crop Price Prediction</h1>
          <p className="mt-1 text-sm text-slate-600">
            Time-ordered evaluation comparing Linear Regression, Random Forest, and XGBoost without
            future data leakage.
          </p>
        </div>
      </div>

      {/* Controls */}
      <div className="mt-6 grid gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-2 lg:grid-cols-5">
        <div>
          <label className="block text-xs font-semibold text-slate-600">Select Crop / Commodity</label>
          <input
            type="text"
            value={commQuery}
            onChange={(e) => setCommQuery(e.target.value)}
            placeholder="Filter crop (e.g. Arhar, Soy)..."
            className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-1.5 text-xs"
          />
          <select
            value={commodity}
            onChange={(e) => setCommodity(e.target.value)}
            className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
          >
            {dynamicCommodities.length > 0 ? (
              dynamicCommodities
                .filter((d) =>
                  !commQuery.trim()
                    ? true
                    : `${d.commodity_name} ${d.crop_name || ""}`
                        .toLowerCase()
                        .includes(commQuery.trim().toLowerCase())
                )
                .map((d) => (
                  <option key={d.commodity_name} value={d.commodity_name}>
                    {d.commodity_name} ({d.record_count.toLocaleString()} records)
                  </option>
                ))
            ) : crops.length > 0 ? (
              crops
                .filter((c) =>
                  !commQuery.trim()
                    ? true
                    : `${c.name} ${c.agmarknet_commodity_name || ""}`
                        .toLowerCase()
                        .includes(commQuery.trim().toLowerCase())
                )
                .map((c) => (
                  <option key={c.id} value={c.agmarknet_commodity_name || c.name}>
                    {c.name}
                  </option>
                ))
            ) : (
              ["Tomato", "Onion", "Maize", "Rice", "Toor Dal", "Soybean", "Wheat", "Green Gram", "Black Gram", "Peas"].map(
                (n) => <option key={n} value={n}>{n}</option>
              )
            )}
          </select>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-600">Market / APMC</label>
          <select
            value={marketName}
            onChange={(e) => setMarketName(e.target.value)}
            className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
          >
            <option value="">All Karnataka Markets</option>
            {markets.map((m) => (
              <option key={m.id} value={m.name}>{m.name} ({m.district})</option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-600">Forecast Horizon</label>
          <select
            value={horizonDays}
            onChange={(e) => setHorizonDays(Number(e.target.value) as 7 | 30)}
            className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
          >
            <option value={7}>7-Day Forecast</option>
            <option value={30}>30-Day Forecast (Requires &ge; 120 history rows)</option>
          </select>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-600">Weather Context District</label>
          <select
            value={district}
            onChange={(e) => setDistrict(e.target.value)}
            className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
          >
            {KARNATAKA_DISTRICTS.map((d) => (
              <option key={d} value={d}>{d}</option>
            ))}
          </select>
        </div>

        <div className="flex items-end">
          <button
            type="button"
            onClick={runForecast}
            className="flex w-full items-center justify-center gap-2 rounded-xl bg-agri-600 py-2 text-sm font-semibold text-white hover:bg-agri-700"
          >
            <TrendingUp className="h-4 w-4" /> Refresh Forecast
          </button>
        </div>
      </div>

      {loading ? (
        <div className="mt-6 rounded-2xl bg-white p-8 text-center text-sm text-slate-500">
          Generating ML forecast...
        </div>
      ) : prediction ? (
        <div className="mt-6 space-y-6">
          {/* Status Warning if insufficient data, stale data, or untrained */}
          {prediction.status !== "ok" && (
            <div className="space-y-4">
              <div className="flex items-start gap-3 rounded-2xl border border-amber-200 bg-amber-50 p-5 text-sm text-amber-900">
                <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-700" />
                <div>
                  <div className="font-bold">Forecast Unavailable ({prediction.status})</div>
                  <p className="mt-1 text-xs font-medium">
                    {prediction.insufficient_data_reason || prediction.uncertainty_note}
                  </p>
                  {prediction.status === "stale_historical_data" && (
                    <p className="mt-1 text-xs text-amber-800">{prediction.uncertainty_note}</p>
                  )}
                </div>
              </div>

              {prediction.last_actual_price != null && (
                <div className="grid gap-4 sm:grid-cols-3">
                  <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                    <div className="flex items-center justify-between text-xs text-slate-500">
                      <span>Last Known Actual Price</span>
                      <FreshnessBadge arrivalDate={prediction.last_actual_date} />
                    </div>
                    <div className="mt-1 text-2xl font-bold text-slate-900">
                      ₹{prediction.last_actual_price.toLocaleString("en-IN")}
                    </div>
                    <div className="mt-1 text-xs text-slate-500">
                      Reported Date: {prediction.last_actual_date} • {prediction.market_name}
                    </div>
                  </div>
                  {prediction.model_used && (
                    <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                      <div className="text-xs text-slate-500">Historical Backtest Model</div>
                      <div className="mt-1 text-lg font-bold text-slate-900">{prediction.model_used}</div>
                      <div className="mt-1 text-xs text-slate-500">Version: {prediction.model_version}</div>
                    </div>
                  )}
                  {prediction.evaluation_metrics && (
                    <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                      <div className="text-xs text-slate-500">Archive Split Metrics (Non-Current)</div>
                      <div className="mt-1 text-sm font-bold text-slate-900">
                        RMSE: ₹{prediction.evaluation_metrics.rmse} • MAE: ₹{prediction.evaluation_metrics.mae}
                      </div>
                      <div className="mt-1 text-xs text-slate-500">
                        sMAPE: {prediction.evaluation_metrics.smape}% ({prediction.evaluation_metrics.validation_rows} val rows)
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          {/* Summary Cards */}
          {prediction.status === "ok" && (
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                <div className="text-xs text-slate-500">Last Known Actual Price</div>
                <div className="mt-1 text-2xl font-bold text-slate-900">
                  ₹{prediction.last_actual_price?.toLocaleString("en-IN")}
                </div>
                <div className="mt-1 text-xs text-slate-500">
                  Date: {prediction.last_actual_date} • {prediction.market_name}
                </div>
              </div>

              <div className="rounded-2xl border border-agri-200 bg-agri-50 p-4 shadow-sm">
                <div className="text-xs font-medium text-agri-800">
                  Day-{horizonDays} Predicted Price
                </div>
                <div className="mt-1 text-2xl font-bold text-agri-700">
                  ₹{prediction.forecasts[prediction.forecasts.length - 1]?.predicted_price.toLocaleString("en-IN")}
                </div>
                <div className="mt-1 text-xs text-agri-700">
                  Target Date: {prediction.forecasts[prediction.forecasts.length - 1]?.target_date}
                </div>
              </div>

              <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                <div className="flex items-center gap-1.5 text-xs text-slate-500">
                  <Cpu className="h-3.5 w-3.5" /> Selected ML Model
                </div>
                <div className="mt-1 text-lg font-bold text-slate-900">{prediction.model_used}</div>
                <div className="mt-1 text-xs text-slate-500">Version: {prediction.model_version}</div>
              </div>

              <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                <div className="text-xs text-slate-500">Chronological Validation</div>
                <div className="mt-1 text-sm font-bold text-slate-900">
                  RMSE: ₹{prediction.evaluation_metrics?.rmse} • MAE: ₹{prediction.evaluation_metrics?.mae}
                </div>
                <div className="mt-1 text-xs text-slate-500">
                  sMAPE: {prediction.evaluation_metrics?.smape}% ({prediction.evaluation_metrics?.validation_rows} val rows)
                </div>
              </div>
            </div>
          )}

          {/* Chart */}
          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <h2 className="text-lg font-bold text-slate-900">
              {prediction.commodity_name} — Historical &amp; Forecast Trajectory (INR/quintal)
            </h2>
            <p className="mt-1 text-xs text-slate-500">{prediction.uncertainty_note}</p>
            <div className="mt-4">
              <PriceChart data={chartData} height={340} />
            </div>
          </div>

          {/* Model Comparison & Weather */}
          <div className="grid gap-6 lg:grid-cols-2">
            {prediction.evaluation_metrics?.model_comparison && (
              <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                <h3 className="text-base font-bold text-slate-900">
                  Model Evaluation Comparison (Time-Ordered Split)
                </h3>
                <div className="mt-3 overflow-x-auto">
                  <table className="min-w-full text-left text-xs">
                    <thead className="bg-slate-50 font-semibold text-slate-600">
                      <tr>
                        <th className="px-3 py-2">Model</th>
                        <th className="px-3 py-2 text-right">MAE</th>
                        <th className="px-3 py-2 text-right">RMSE</th>
                        <th className="px-3 py-2 text-right">WF CV RMSE</th>
                        <th className="px-3 py-2 text-right">MAPE %</th>
                        <th className="px-3 py-2 text-right">sMAPE %</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {Object.entries(prediction.evaluation_metrics.model_comparison).map(
                        ([name, m]) => (
                          <tr key={name} className={name === prediction.model_used ? "bg-agri-50 font-semibold" : ""}>
                            <td className="px-3 py-2">{name}</td>
                            <td className="px-3 py-2 text-right">₹{m.mae}</td>
                            <td className="px-3 py-2 text-right">₹{m.rmse}</td>
                            <td className="px-3 py-2 text-right">
                              {m.walk_forward_rmse !== undefined ? `₹${m.walk_forward_rmse}` : "-"}
                            </td>
                            <td className="px-3 py-2 text-right">{m.mape}%</td>
                            <td className="px-3 py-2 text-right">{m.smape}%</td>
                          </tr>
                        )
                      )}
                    </tbody>
                  </table>
                </div>
                <div className="mt-3 rounded-xl bg-amber-50 p-3 text-[11px] text-amber-900">
                  <strong>Forecast Limitations:</strong> Trained strictly on chronological historical records
                  ({(prediction.evaluation_metrics as any)?.train_start_date || "start"} to{" "}
                  {(prediction.evaluation_metrics as any)?.train_end_date || "end"};{" "}
                  {prediction.evaluation_metrics.training_rows} train / {prediction.evaluation_metrics.validation_rows} val rows).
                  Multi-step recursive forecasts compound errors over longer horizons and cannot anticipate
                  sudden weather shocks, export bans, or acute mandi supply disruptions.
                </div>
              </div>
            )}

            {prediction.weather_context && (
              <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
                  <CloudRain className="h-5 w-5 text-sky-600" />
                  Weather-Based Market Context ({prediction.weather_context.district})
                </h3>
                {prediction.weather_context.available ? (
                  <div className="mt-3 space-y-2 text-sm">
                    <div className="grid grid-cols-3 gap-2 rounded-xl bg-sky-50 p-3 text-center">
                      <div>
                        <div className="text-[11px] text-slate-500">Temp</div>
                        <div className="font-bold text-slate-900">
                          {prediction.weather_context.temperature_c}°C
                        </div>
                      </div>
                      <div>
                        <div className="text-[11px] text-slate-500">Humidity</div>
                        <div className="font-bold text-slate-900">
                          {prediction.weather_context.humidity_pct}%
                        </div>
                      </div>
                      <div>
                        <div className="text-[11px] text-slate-500">7d Rain</div>
                        <div className="font-bold text-slate-900">
                          {prediction.weather_context.forecast_7d_rain_mm ?? 0} mm
                        </div>
                      </div>
                    </div>
                    <p className="text-xs text-slate-600">{prediction.weather_context.advisory}</p>
                    <p className="text-[11px] text-slate-400">
                      Provider: {prediction.weather_context.provider}
                    </p>
                  </div>
                ) : (
                  <p className="mt-3 text-xs text-slate-500">
                    Weather observations currently unavailable ({prediction.weather_context.error}).
                  </p>
                )}
              </div>
            )}
          </div>
        </div>
      ) : null}
    </div>
  );
};
