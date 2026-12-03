import React, { useEffect, useState } from "react";
import { AlertCircle, Calendar, Database, MapPin, RefreshCw } from "lucide-react";
import { FreshnessBadge } from "../components/FreshnessBadge";
import { KarnatakaMandiMap, MapMarketMarker } from "../components/KarnatakaMandiMap";
import { api, KARNATAKA_DISTRICTS } from "../services/api";
import { Market, MarketPrice } from "../types";

export const MarketPricesPage: React.FC = () => {
  const [prices, setPrices] = useState<MarketPrice[]>([]);
  const [markets, setMarkets] = useState<Market[]>([]);
  const [sources, setSources] = useState<any[]>([]);
  const [available, setAvailable] = useState<boolean>(true);
  const [message, setMessage] = useState<string>("");
  const [lastSyncAt, setLastSyncAt] = useState<string | null>(null);
  const [lastLiveApiSyncAt, setLastLiveApiSyncAt] = useState<string | null>(null);
  const [lastArchiveImportAt, setLastArchiveImportAt] = useState<string | null>(null);
  const [freshnessNote, setFreshnessNote] = useState<string>("");
  const [loading, setLoading] = useState(true);

  const [commodity, setCommodity] = useState("");
  const [district, setDistrict] = useState("");
  const [priceType, setPriceType] = useState<"mandi_modal" | "msp" | "all">("mandi_modal");

  const loadPrices = () => {
    setLoading(true);
    const params: Record<string, string | number> = { price_type: priceType, limit: 150 };
    if (commodity.trim()) params.commodity = commodity.trim();
    if (district) params.district = district;

    Promise.allSettled([
      api.get("/markets/prices", { params }),
      api.get<Market[]>("/markets/"),
      api.get("/markets/sources"),
    ])
      .then(([pRes, mRes, sRes]) => {
        if (pRes.status === "fulfilled") {
          setAvailable(pRes.value.data.available);
          setPrices(pRes.value.data.records || []);
          setMessage(pRes.value.data.message || "");
          setLastSyncAt(pRes.value.data.last_successful_sync_at || null);
          setLastLiveApiSyncAt(pRes.value.data.last_live_api_sync_at || null);
          setLastArchiveImportAt(pRes.value.data.last_archive_import_at || null);
          setFreshnessNote(pRes.value.data.price_freshness_note || "");
        }
        if (mRes.status === "fulfilled") {
          setMarkets(mRes.value.data);
        }
        if (sRes.status === "fulfilled") {
          setSources(sRes.value.data);
        }
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadPrices();
  }, [priceType]);

  const mapMarkers: MapMarketMarker[] = markets
    .filter((m) => typeof m.latitude === "number" && typeof m.longitude === "number")
    .map((m) => {
      const latestForMkt = prices.find((p) => p.market_id === m.id);
      return {
        id: m.id,
        name: m.name,
        district: m.district,
        latitude: m.latitude as number,
        longitude: m.longitude as number,
        modalPrice: latestForMkt?.modal_price,
      };
    });

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <h1 className="text-3xl font-bold text-slate-900">Government Market Prices</h1>
          <p className="mt-1 text-sm text-slate-600">
            Official AGMARKNET / data.gov.in reported mandi modal prices kept strictly separate from MSP
            and farmer asking prices.
          </p>
        </div>
        <div className="rounded-xl border border-agri-200 bg-agri-50 px-3.5 py-2 text-xs text-agri-800 space-y-1">
          <div className="flex items-center gap-1.5 font-semibold">
            <Database className="h-3.5 w-3.5" />
            Last Successful Sync:
          </div>
          <div>
            <span className="font-semibold">Live API (data.gov.in):</span>{" "}
            {lastLiveApiSyncAt
              ? `${new Date(lastLiveApiSyncAt).toLocaleString("en-IN", { timeZone: "Asia/Kolkata" })} IST`
              : "Not yet synced (DATA_GOV_API_KEY required)"}
          </div>
          <div>
            <span className="font-semibold">Official CSV / Archive:</span>{" "}
            {(lastArchiveImportAt || lastSyncAt)
              ? `${new Date((lastArchiveImportAt || lastSyncAt)!).toLocaleString("en-IN", { timeZone: "Asia/Kolkata" })} IST`
              : "No archive/CSV import yet"}
          </div>
        </div>
      </div>

      {freshnessNote && (
        <div className="mt-4 flex items-center gap-2 rounded-xl border border-amber-200 bg-amber-50 px-4 py-2.5 text-xs font-medium text-amber-900">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{freshnessNote}</span>
        </div>
      )}

      {/* Filter Bar */}
      <div className="mt-6 flex flex-wrap items-center gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
        <input
          type="text"
          value={commodity}
          onChange={(e) => setCommodity(e.target.value)}
          placeholder="Commodity (e.g., Tomato, Onion, Ragi)"
          className="min-w-[200px] flex-1 rounded-xl border border-slate-200 px-3.5 py-2 text-sm"
        />
        <select
          value={district}
          onChange={(e) => setDistrict(e.target.value)}
          className="rounded-xl border border-slate-200 px-3 py-2 text-sm"
        >
          <option value="">All Districts</option>
          {KARNATAKA_DISTRICTS.map((d) => (
            <option key={d} value={d}>{d}</option>
          ))}
        </select>
        <select
          value={priceType}
          onChange={(e) => setPriceType(e.target.value as any)}
          className="rounded-xl border border-slate-200 px-3 py-2 text-sm"
        >
          <option value="mandi_modal">Mandi Modal Prices</option>
          <option value="msp">Minimum Support Price (MSP)</option>
          <option value="all">All Price Types (Separate)</option>
        </select>
        <button
          type="button"
          onClick={loadPrices}
          className="inline-flex items-center gap-1.5 rounded-xl bg-agri-600 px-4 py-2 text-sm font-semibold text-white hover:bg-agri-700"
        >
          <RefreshCw className="h-4 w-4" /> Apply Filter
        </button>
      </div>

      {/* Map */}
      {mapMarkers.length > 0 && (
        <div className="mt-6 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <h2 className="mb-3 flex items-center gap-2 text-sm font-bold text-slate-800">
            <MapPin className="h-4 w-4 text-agri-600" /> Karnataka APMC Markets (OpenStreetMap)
          </h2>
          <KarnatakaMandiMap markets={mapMarkers} heightClass="h-72" />
        </div>
      )}

      {/* Table */}
      <div className="mt-6 overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
        {loading ? (
          <div className="p-8 text-center text-sm text-slate-500">Loading government price records...</div>
        ) : !available || prices.length === 0 ? (
          <div className="p-8 text-center">
            <p className="text-sm font-semibold text-amber-800">Government Market Data Unavailable</p>
            <p className="mt-1 text-xs text-slate-600">
              {message || "No records found. Use Admin -> Market Data Sync or CSV Import to load official records."}
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
              <thead className="bg-slate-50 text-xs font-semibold uppercase text-slate-600">
                <tr>
                  <th className="px-4 py-3">Commodity / Variety</th>
                  <th className="px-4 py-3">Market / District</th>
                  <th className="px-4 py-3">Arrival Date</th>
                  <th className="px-4 py-3">Type</th>
                  <th className="px-4 py-3 text-right">Min (₹/qtl)</th>
                  <th className="px-4 py-3 text-right">Modal (₹/qtl)</th>
                  <th className="px-4 py-3 text-right">Max (₹/qtl)</th>
                  <th className="px-4 py-3">Source</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {prices.map((row) => (
                  <tr key={row.id} className="hover:bg-agri-50/40">
                    <td className="px-4 py-3">
                      <div className="font-semibold text-slate-900">{row.commodity_name}</div>
                      <div className="text-xs text-slate-500">{row.variety || "FAQ"}</div>
                    </td>
                    <td className="px-4 py-3">
                      <div className="font-medium text-slate-800">{row.market_name}</div>
                      <div className="text-xs text-slate-500">{row.district}, {row.state}</div>
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-700 space-y-1">
                      <div className="inline-flex items-center gap-1 rounded bg-slate-100 px-2 py-0.5 font-medium">
                        <Calendar className="h-3.5 w-3.5 text-slate-500" />
                        Reported: {row.arrival_date}
                      </div>
                      <div>
                        <FreshnessBadge
                          status={row.freshness_status}
                          label={row.freshness_label}
                          arrivalDate={row.arrival_date}
                          ageDays={row.price_age_days}
                        />
                      </div>
                    </td>
                    <td className="px-4 py-3">
                      <span
                        className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                          row.price_type === "msp"
                            ? "bg-purple-100 text-purple-800"
                            : "bg-agri-100 text-agri-800"
                        }`}
                      >
                        {row.price_type === "msp" ? "MSP" : "Mandi Modal"}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-right font-mono text-xs">₹{row.min_price.toFixed(0)}</td>
                    <td className="px-4 py-3 text-right font-mono font-bold text-agri-700">
                      ₹{row.modal_price.toFixed(0)}
                    </td>
                    <td className="px-4 py-3 text-right font-mono text-xs">₹{row.max_price.toFixed(0)}</td>
                    <td className="px-4 py-3 text-xs text-slate-600">
                      <div>{row.source_name}</div>
                      {row.source_record_id && (
                        <div className="text-[10px] text-slate-400">Ref: {row.source_record_id}</div>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Registered Official Data Sources */}
      {sources.length > 0 && (
        <div className="mt-6 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <h3 className="text-sm font-bold text-slate-900">Configured Government Market Data Sources</h3>
          <div className="mt-3 grid gap-3 sm:grid-cols-2">
            {sources.map((s) => (
              <div key={s.id} className="rounded-xl border border-slate-100 bg-slate-50 p-3 text-xs">
                <div className="font-semibold text-slate-900">{s.name}</div>
                <div className="mt-0.5 text-slate-600">{s.description}</div>
                <div className="mt-1 text-[11px] text-slate-500">
                  Last Successful Sync:{" "}
                  {s.last_successful_sync_at
                    ? `${new Date(s.last_successful_sync_at).toLocaleString("en-IN", { timeZone: "Asia/Kolkata" })} IST`
                    : "Not yet synced"}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
