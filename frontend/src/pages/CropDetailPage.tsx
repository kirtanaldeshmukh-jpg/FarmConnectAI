import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, Calendar, MapPin, TrendingUp } from "lucide-react";
import { FreshnessBadge } from "../components/FreshnessBadge";
import { PriceChart, PriceChartPoint } from "../components/PriceChart";
import { api, resolveMediaUrl } from "../services/api";
import { Crop, MarketPrice, PredictionResponse } from "../types";

export const CropDetailPage: React.FC = () => {
  const { id } = useParams();
  const [crop, setCrop] = useState<Crop | null>(null);
  const [selectedImage, setSelectedImage] = useState<string | null>(null);
  const [history, setHistory] = useState<MarketPrice[]>([]);
  const [prediction, setPrediction] = useState<PredictionResponse | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!id) return;
    setLoading(true);
    api
      .get<Crop>(`/catalogue/crops/${id}`)
      .then(async (res) => {
        const c = res.data;
        setCrop(c);
        setSelectedImage(c.primary_image_url || null);
        const commodity = c.agmarknet_commodity_name || c.name;
        const [histRes, predRes] = await Promise.allSettled([
          api.get<MarketPrice[]>("/markets/prices/history", { params: { commodity, limit: 60 } }),
          api.get<PredictionResponse>("/ml/predict", { params: { commodity, horizon_days: 7 } }),
        ]);
        if (histRes.status === "fulfilled") setHistory(histRes.value.data);
        if (predRes.status === "fulfilled") setPrediction(predRes.value.data);
      })
      .finally(() => setLoading(false));
  }, [id]);

  if (loading) {
    return <div className="mx-auto max-w-6xl px-4 py-12 text-sm text-slate-500">Loading crop details...</div>;
  }
  if (!crop) {
    return <div className="mx-auto max-w-6xl px-4 py-12 text-sm text-red-600">Crop not found.</div>;
  }

  const chartData: PriceChartPoint[] = [
    ...history.map((h) => ({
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

  const primaryImgObj = crop.images.find((i) => i.is_primary) || crop.images[0];

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
      <Link to="/catalogue" className="inline-flex items-center gap-1.5 text-sm font-medium text-agri-700 hover:underline">
        <ArrowLeft className="h-4 w-4" /> Back to Crop Catalogue
      </Link>

      <div className="mt-6 grid gap-8 lg:grid-cols-2">
        <div>
          <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
            <img
              src={resolveMediaUrl(selectedImage || crop.primary_image_url)}
              alt={crop.name}
              className="h-80 w-full object-cover"
            />
          </div>
          {crop.images.length > 1 && (
            <div className="mt-3 flex flex-wrap gap-2">
              {crop.images.map((img) => (
                <button
                  key={img.id}
                  type="button"
                  onClick={() => setSelectedImage(img.image_url)}
                  className={`overflow-hidden rounded-xl border-2 transition ${
                    (selectedImage || crop.primary_image_url) === img.image_url
                      ? "border-agri-600"
                      : "border-slate-200 opacity-75 hover:opacity-100"
                  }`}
                >
                  <img
                    src={resolveMediaUrl(img.image_url)}
                    alt={img.alt_text || crop.name}
                    className="h-14 w-20 object-cover"
                  />
                </button>
              ))}
            </div>
          )}
          {primaryImgObj?.source_attribution && (
            <p className="mt-2 text-[11px] text-slate-500">
              Image Source: {primaryImgObj.source_attribution} ({primaryImgObj.license_info})
            </p>
          )}
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <span className="rounded-full bg-agri-50 px-3 py-1 text-xs font-semibold text-agri-700">
            {crop.category_name}
          </span>
          <h1 className="mt-3 text-3xl font-bold text-slate-900">
            {crop.name} {crop.name_kn ? <span className="text-xl font-medium text-slate-500">({crop.name_kn})</span> : null}
          </h1>
          <p className="mt-3 text-sm leading-relaxed text-slate-600">{crop.description}</p>

          <div className="mt-5 grid grid-cols-2 gap-3 rounded-xl bg-slate-50 p-4 text-sm">
            <div>
              <span className="text-xs text-slate-500">Popular Variety</span>
              <div className="font-semibold text-slate-800">{crop.variety || "Standard / Local"}</div>
            </div>
            <div>
              <span className="text-xs text-slate-500">Standard Unit</span>
              <div className="font-semibold text-slate-800">{crop.standard_unit}</div>
            </div>
            <div>
              <span className="text-xs text-slate-500">Growing Season</span>
              <div className="font-semibold text-slate-800">{crop.season || "Seasonal"}</div>
            </div>
            <div>
              <span className="text-xs text-slate-500">Harvest Months</span>
              <div className="font-semibold text-slate-800">{crop.harvest_months || "Regional"}</div>
            </div>
          </div>

          {crop.latest_market_price ? (
            <div className="mt-5 rounded-xl border border-agri-200 bg-agri-50 p-4">
              <div className="flex flex-wrap items-center justify-between gap-2 text-xs font-semibold text-agri-800">
                <span className="flex items-center gap-1">
                  <MapPin className="h-3.5 w-3.5" />
                  Latest Govt. Price: {crop.latest_market_price.market_name} ({crop.latest_market_price.district})
                </span>
                <div className="flex items-center gap-2">
                  <FreshnessBadge
                    status={crop.latest_market_price.freshness_status}
                    label={crop.latest_market_price.freshness_label}
                    arrivalDate={crop.latest_market_price.arrival_date}
                    ageDays={crop.latest_market_price.price_age_days}
                  />
                  <span className="flex items-center gap-1">
                    <Calendar className="h-3.5 w-3.5" /> {crop.latest_market_price.arrival_date}
                  </span>
                </div>
              </div>
              <div className="mt-2 flex flex-wrap items-baseline gap-4">
                <div className="text-2xl font-bold text-agri-800">
                  ₹{crop.latest_market_price.modal_price.toLocaleString("en-IN")} / qtl
                </div>
                <div className="text-xs text-slate-600">
                  Min ₹{crop.latest_market_price.min_price.toLocaleString("en-IN")} • Max ₹
                  {crop.latest_market_price.max_price.toLocaleString("en-IN")}
                </div>
              </div>
              <div className="mt-1.5 text-[11px] text-slate-600">
                Source: {crop.latest_market_price.source_name}
                {crop.latest_market_price.commodity_name ? ` (Commodity: ${crop.latest_market_price.commodity_name})` : ""}
              </div>
            </div>
          ) : (
            <div className="mt-5 rounded-xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900 space-y-1.5">
              <div className="flex items-center justify-between">
                <span className="font-bold">No Government Mandi Price Data Available</span>
                <FreshnessBadge status="no_data" label="No data available" />
              </div>
              <p>
                Zero official government mandi observations are currently stored for {crop.name}.
                Synchronize live data via data.gov.in or import official AGMARKNET CSV files in the Admin Dashboard.
              </p>
            </div>
          )}

          <div className="mt-6 flex flex-wrap gap-3">
            <Link
              to={`/predictions?commodity=${encodeURIComponent(crop.agmarknet_commodity_name || crop.name)}`}
              className="inline-flex items-center gap-2 rounded-xl bg-agri-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-agri-700"
            >
              <TrendingUp className="h-4 w-4" /> View Full ML Forecast
            </Link>
            <Link
              to={`/marketplace?crop_id=${crop.id}`}
              className="rounded-xl border border-agri-300 px-4 py-2.5 text-sm font-semibold text-agri-800 hover:bg-agri-50"
            >
              View Farmer Listings
            </Link>
          </div>
        </div>
      </div>

      {/* Historical & Predicted Chart */}
      <div className="mt-10 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="text-lg font-bold text-slate-900">
          Historical Government Mandi Prices &amp; 7-Day ML Forecast
        </h2>
        <p className="mt-1 text-xs text-slate-500">
          {prediction?.status === "ok"
            ? `Model: ${prediction.model_used} (${prediction.model_version}) • ${prediction.uncertainty_note}`
            : prediction?.insufficient_data_reason ||
              (history.length > 0
                ? "Historical price series plotted from stored official records."
                : "No historical mandi observations available to chart yet.")}
        </p>
        {history.length === 0 ? (
          <div className="mt-4 rounded-xl border border-dashed border-slate-200 bg-slate-50 p-8 text-center text-xs text-slate-500">
            No historical government mandi price records exist for {crop.name} in PostgreSQL yet.
          </div>
        ) : (
          <div className="mt-4">
            <PriceChart data={chartData} height={320} />
          </div>
        )}
      </div>
    </div>
  );
};
