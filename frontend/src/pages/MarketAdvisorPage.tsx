import React, { useEffect, useState } from "react";
import { Award, Calculator, Compass, Truck } from "lucide-react";
import { FreshnessBadge } from "../components/FreshnessBadge";
import { KarnatakaMandiMap, MapMarketMarker } from "../components/KarnatakaMandiMap";
import { api } from "../services/api";
import { Crop, DynamicCommodity } from "../types";

const DISTRICT_COORDS: Record<string, [number, number]> = {
  Bagalkot: [16.1691, 75.6615],
  Ballari: [15.1394, 76.9214],
  Belagavi: [15.8497, 74.4977],
  "Bengaluru Rural": [13.2846, 77.6078],
  "Bengaluru Urban": [12.9716, 77.5946],
  Bidar: [17.9104, 77.5199],
  Chamarajanagara: [11.9261, 76.9437],
  Chikkaballapura: [13.4355, 77.7315],
  Chikkamagaluru: [13.3161, 75.772],
  Chitradurga: [14.2251, 76.398],
  "Dakshina Kannada": [12.9141, 74.856],
  Davanagere: [14.4644, 75.9218],
  Dharwad: [15.4589, 75.0078],
  Gadag: [15.4315, 75.6355],
  Hassan: [13.0033, 76.1004],
  Haveri: [14.7951, 75.3991],
  Kalaburagi: [17.3297, 76.8343],
  Kodagu: [12.4244, 75.7382],
  Kolar: [13.1362, 78.1291],
  Koppal: [15.3505, 76.1548],
  Mandya: [12.5218, 76.8951],
  Mysuru: [12.2958, 76.6394],
  Raichur: [16.212, 77.3439],
  Ramanagara: [12.715, 77.2813],
  Shivamogga: [13.9299, 75.5681],
  Tumakuru: [13.3379, 77.1173],
  Udupi: [13.3409, 74.7421],
  "Uttara Kannada": [14.8185, 74.1416],
  Vijayanagara: [15.2689, 76.3909],
  Vijayapura: [16.8302, 75.71],
  Yadgir: [16.7702, 77.1376],
};

export const MarketAdvisorPage: React.FC = () => {
  const [crops, setCrops] = useState<Crop[]>([]);
  const [cropSearch, setCropSearch] = useState("");
  const [availableComms, setAvailableComms] = useState<DynamicCommodity[]>([]);
  const [cropId, setCropId] = useState<number>(0);
  const [quantity, setQuantity] = useState("25");
  const [originDistrict, setOriginDistrict] = useState("Kolar");
  const [transportPerKmQtl, setTransportPerKmQtl] = useState("2.5");
  const [loadingCost, setLoadingCost] = useState("600");
  const [otherCost, setOtherCost] = useState("250");
  const [expectedPrice, setExpectedPrice] = useState("");
  const [recommendation, setRecommendation] = useState<any>(null);
  const [recLoading, setRecLoading] = useState(false);
  const [advisorError, setAdvisorError] = useState<string | null>(null);

  // Standalone Transport Calculator state
  const [calcForm, setCalcForm] = useState({
    distance_km: "85",
    vehicle_type: "Mini Truck (Tata Ace)",
    quantity_quintals: "25",
    cost_per_km_inr: "28",
    loading_unloading_inr: "600",
    toll_and_other_inr: "180",
  });
  const [calcResult, setCalcResult] = useState<any>(null);
  const [calcError, setCalcError] = useState<string | null>(null);

  useEffect(() => {
    Promise.allSettled([
      api.get<Crop[]>("/catalogue/crops"),
      api.get<DynamicCommodity[]>("/markets/commodities"),
    ]).then(([cRes, dcRes]) => {
      if (dcRes.status === "fulfilled") setAvailableComms(dcRes.value.data || []);
      if (cRes.status === "fulfilled") {
        setCrops(cRes.value.data);
        const tomato = cRes.value.data.find((c) => c.name.toLowerCase() === "tomato") || cRes.value.data[0];
        if (tomato) setCropId(tomato.id);
      }
    });
  }, []);

  const runAdvisor = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!cropId) return;
    const q = parseFloat(quantity);
    const tRate = parseFloat(transportPerKmQtl);
    const lCost = parseFloat(loadingCost);
    const oCost = parseFloat(otherCost);
    const expP = expectedPrice.trim() ? parseFloat(expectedPrice) : undefined;
    if (Number.isNaN(q) || q <= 0) {
      setAdvisorError("Quantity (Quintals) must be greater than 0.");
      return;
    }
    if (Number.isNaN(tRate) || tRate < 0 || Number.isNaN(lCost) || lCost < 0 || Number.isNaN(oCost) || oCost < 0) {
      setAdvisorError("Transport, loading, and other expenses cannot be negative.");
      return;
    }
    if (expP !== undefined && (Number.isNaN(expP) || expP <= 0)) {
      setAdvisorError("Expected asking price must be a positive number if provided.");
      return;
    }
    setAdvisorError(null);
    setRecLoading(true);
    const [lat, lon] = DISTRICT_COORDS[originDistrict] || [13.1362, 78.1291];
    try {
      const payload: Record<string, any> = {
        crop_id: cropId,
        quantity_quintals: q,
        origin_latitude: lat,
        origin_longitude: lon,
        transport_cost_per_km_per_quintal: tRate,
        loading_handling_cost_inr: lCost,
        other_expenses_inr: oCost,
        state: "Karnataka",
      };
      if (expP !== undefined) payload.farmer_expected_price = expP;
      const res = await api.post("/markets/recommend", payload);
      setRecommendation(res.data);
    } catch (err: any) {
      setAdvisorError(err?.response?.data?.detail || "Could not compute market recommendations.");
    } finally {
      setRecLoading(false);
    }
  };

  useEffect(() => {
    if (!cropId) return;
    const timer = setTimeout(() => {
      runAdvisor();
    }, 220);
    return () => clearTimeout(timer);
  }, [cropId, originDistrict, quantity, transportPerKmQtl, loadingCost, otherCost, expectedPrice]);

  const runTransportCalc = async (e: React.FormEvent) => {
    e.preventDefault();
    setCalcError(null);
    try {
      const res = await api.post("/markets/transport-calculator", {
        distance_km: parseFloat(calcForm.distance_km),
        vehicle_type: calcForm.vehicle_type,
        quantity_quintals: parseFloat(calcForm.quantity_quintals),
        cost_per_km_inr: parseFloat(calcForm.cost_per_km_inr),
        loading_unloading_inr: parseFloat(calcForm.loading_unloading_inr),
        toll_and_other_inr: parseFloat(calcForm.toll_and_other_inr),
      });
      setCalcResult(res.data);
    } catch (err: any) {
      setCalcError(err?.response?.data?.detail || "Enter valid positive distance, quantity, and rate values.");
    }
  };

  const [origLat, origLon] = DISTRICT_COORDS[originDistrict] || [13.1362, 78.1291];
  const mapMarkers: MapMarketMarker[] = (recommendation?.recommendations || [])
    .filter((r: any) => r.latitude && r.longitude)
    .map((r: any) => ({
      id: r.market_id,
      name: r.market_name,
      district: r.district,
      latitude: r.latitude,
      longitude: r.longitude,
      modalPrice: r.latest_modal_price,
      distanceKm: r.distance_km,
      netRevenue: r.estimated_net_revenue_inr,
      isRecommended: r.is_recommended,
    }));

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      <h1 className="text-3xl font-bold text-slate-900">
        Intelligent Market Recommendation &amp; Transport Calculator
      </h1>
      <p className="mt-1 text-sm text-slate-600">
        Never choose a mandi by highest modal price alone. Compare estimated net revenue after
        distance, freight, and handling costs.
      </p>

      <div className="mt-6 grid gap-8 lg:grid-cols-3">
        {/* Advisor Form */}
        <form
          onSubmit={runAdvisor}
          className="space-y-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
        >
          <div className="flex items-center gap-2 font-bold text-agri-800">
            <Compass className="h-5 w-5" /> Market Advisor Inputs
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600">Select Crop</label>
            <input
              type="text"
              value={cropSearch}
              onChange={(e) => setCropSearch(e.target.value)}
              placeholder="Search crop or alias (e.g. Arhar, Soy)..."
              className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-1.5 text-xs"
            />
            <select
              value={cropId}
              onChange={(e) => setCropId(Number(e.target.value))}
              className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
            >
              {crops
                .filter((c) =>
                  !cropSearch.trim()
                    ? true
                    : `${c.name} ${c.agmarknet_commodity_name || ""}`
                        .toLowerCase()
                        .includes(cropSearch.trim().toLowerCase())
                )
                .map((c) => {
                  const dyn = availableComms.find(
                    (d) => d.crop_id === c.id || (d.crop_name && d.crop_name.toLowerCase() === c.name.toLowerCase())
                  );
                  return (
                    <option key={c.id} value={c.id}>
                      {c.name} {dyn ? `(${dyn.record_count} govt records)` : ""}
                    </option>
                  );
                })}
            </select>
            {availableComms.length > 0 && (
              <p className="mt-1 text-[11px] text-slate-500">
                Available commodities with Karnataka market data:{" "}
                {availableComms.map((d) => d.crop_name || d.commodity_name).join(", ")}.
              </p>
            )}
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600">Farmer Origin District</label>
            <select
              value={originDistrict}
              onChange={(e) => setOriginDistrict(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
            >
              {Object.keys(DISTRICT_COORDS).map((d) => (
                <option key={d} value={d}>{d}</option>
              ))}
            </select>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-600">Quantity (Quintals)</label>
              <input
                type="number"
                step="0.5"
                min="1"
                value={quantity}
                onChange={(e) => setQuantity(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600">Transport (₹/km/qtl)</label>
              <input
                type="number"
                step="0.1"
                min="0"
                value={transportPerKmQtl}
                onChange={(e) => setTransportPerKmQtl(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-600">Loading/Handling (₹)</label>
              <input
                type="number"
                min="0"
                value={loadingCost}
                onChange={(e) => setLoadingCost(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600">Other Expenses (₹)</label>
              <input
                type="number"
                min="0"
                value={otherCost}
                onChange={(e) => setOtherCost(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600">
              Optional Target Price Override (₹/qtl)
            </label>
            <input
              type="number"
              min="1"
              placeholder="Leave blank to use govt mandi modal price"
              value={expectedPrice}
              onChange={(e) => setExpectedPrice(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
            />
          </div>

          <button
            type="submit"
            disabled={recLoading}
            className="w-full rounded-xl bg-agri-600 py-2.5 text-sm font-semibold text-white hover:bg-agri-700 disabled:opacity-60"
          >
            {recLoading ? "Calculating..." : "Compare Karnataka Markets"}
          </button>
        </form>

        {/* Results + Map */}
        <div className="space-y-5 lg:col-span-2">
          {advisorError && (
            <div className="rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-700">
              {advisorError}
            </div>
          )}
          <KarnatakaMandiMap
            markets={mapMarkers}
            origin={{ latitude: origLat, longitude: origLon, label: `Farm Origin (${originDistrict})` }}
            heightClass="h-72"
          />

          {recommendation && (
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              {recommendation.freshness_warning && (
                <div className="mb-3 rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs font-medium text-amber-900">
                  {recommendation.freshness_warning}
                </div>
              )}
              <div className="text-xs text-slate-500">
                {recommendation.price_basis_note} {recommendation.cost_estimation_note}
              </div>

              {recommendation.recommendations.length === 0 ? (
                <div className="mt-4 rounded-xl bg-amber-50 p-4 text-sm text-amber-900">
                  No Karnataka market price data with valid coordinates found for {recommendation.crop_name} yet.
                  {recommendation.unmapped_markets?.length > 0
                    ? ` However, ${recommendation.unmapped_markets.length} un-geocoded market record(s) appear below.`
                    : " Synchronize data.gov.in or import official AGMARKNET CSV records in Admin Dashboard."}
                </div>
              ) : (
                <div className="mt-4 space-y-3">
                  {recommendation.recommendations.map((item: any) => (
                    <div
                      key={item.market_id}
                      className={`rounded-xl border p-4 ${
                        item.is_recommended
                          ? "border-agri-400 bg-agri-50/70"
                          : "border-slate-200 bg-white"
                      }`}
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center gap-2">
                          {item.is_recommended && <Award className="h-5 w-5 text-agri-700" />}
                          <div>
                            <div className="flex flex-wrap items-center gap-2 font-bold text-slate-900">
                              <span>
                                {item.market_name} ({item.district})
                              </span>
                              <FreshnessBadge arrivalDate={item.latest_price_date} ageDays={item.price_age_days} />
                            </div>
                            <div className="text-xs text-slate-500">
                              Distance: {item.distance_km} km • Modal Price: ₹{item.latest_modal_price}/qtl • Reported: {item.latest_price_date} • Source: {item.source_name}
                            </div>
                          </div>
                        </div>
                        <div className="text-right">
                          <div className="text-xs text-slate-500">Est. Net Revenue</div>
                          <div className="text-lg font-bold text-agri-700">
                            ₹{item.estimated_net_revenue_inr.toLocaleString("en-IN")}
                          </div>
                        </div>
                      </div>
                      <p className="mt-2 text-xs text-slate-600">{item.recommendation_reason}</p>
                    </div>
                  ))}
                </div>
              )}

              {recommendation.unmapped_markets && recommendation.unmapped_markets.length > 0 && (
                <div className="mt-6 rounded-xl border border-slate-200 bg-slate-50 p-4">
                  <h4 className="text-xs font-bold uppercase tracking-wider text-slate-700">
                    Markets Without Verified Coordinates (Distance Unknown — Not Ranked by Transport)
                  </h4>
                  <div className="mt-2 overflow-x-auto">
                    <table className="min-w-full text-left text-xs">
                      <thead className="border-b border-slate-200 text-slate-600">
                        <tr>
                          <th className="py-1.5 pr-4">Market (District)</th>
                          <th className="py-1.5 pr-4">Modal Price</th>
                          <th className="py-1.5 pr-4">Reported Date</th>
                          <th className="py-1.5">Source</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-200/70">
                        {recommendation.unmapped_markets.map((u: any) => (
                          <tr key={u.market_id}>
                            <td className="py-1.5 pr-4 font-semibold text-slate-800">
                              {u.market_name} ({u.district})
                            </td>
                            <td className="py-1.5 pr-4">₹{u.latest_modal_price}/qtl</td>
                            <td className="py-1.5 pr-4">{u.latest_price_date}</td>
                            <td className="py-1.5 text-slate-500">{u.source_name}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Standalone Transport Cost Calculator */}
      <div className="mt-10 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="flex items-center gap-2 text-xl font-bold text-slate-900">
          <Truck className="h-5 w-5 text-agri-600" /> Dedicated Transportation Cost Calculator
        </h2>
        <form onSubmit={runTransportCalc} className="mt-4 grid gap-4 sm:grid-cols-3 lg:grid-cols-7">
          <div>
            <label className="block text-xs font-medium text-slate-600">Distance (km)</label>
            <input
              type="number"
              value={calcForm.distance_km}
              onChange={(e) => setCalcForm({ ...calcForm, distance_km: e.target.value })}
              className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600">Vehicle Type</label>
            <select
              value={calcForm.vehicle_type}
              onChange={(e) => setCalcForm({ ...calcForm, vehicle_type: e.target.value })}
              className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
            >
              <option>Mini Truck (Tata Ace)</option>
              <option>Pickup Van (Bolero)</option>
              <option>Light Truck (407 / Eicher)</option>
              <option>Tractor Trolley</option>
              <option>Heavy Lorry (10+ Ton)</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600">Quantity (qtl)</label>
            <input
              type="number"
              value={calcForm.quantity_quintals}
              onChange={(e) => setCalcForm({ ...calcForm, quantity_quintals: e.target.value })}
              className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600">Rate (₹ / km)</label>
            <input
              type="number"
              value={calcForm.cost_per_km_inr}
              onChange={(e) => setCalcForm({ ...calcForm, cost_per_km_inr: e.target.value })}
              className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600">Loading/Unloading (₹)</label>
            <input
              type="number"
              value={calcForm.loading_unloading_inr}
              onChange={(e) => setCalcForm({ ...calcForm, loading_unloading_inr: e.target.value })}
              className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600">Toll &amp; Other (₹)</label>
            <input
              type="number"
              value={calcForm.toll_and_other_inr}
              onChange={(e) => setCalcForm({ ...calcForm, toll_and_other_inr: e.target.value })}
              className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
            />
          </div>
          <div className="flex items-end">
            <button
              type="submit"
              className="flex w-full items-center justify-center gap-1.5 rounded-xl bg-slate-900 py-2 text-sm font-semibold text-white hover:bg-slate-800"
            >
              <Calculator className="h-4 w-4" /> Calculate
            </button>
          </div>
        </form>

        {calcError && (
          <div className="mt-4 rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-700">
            {calcError}
          </div>
        )}

        {calcResult && (
          <div className="mt-5 grid gap-4 rounded-xl bg-agri-50 p-4 sm:grid-cols-4">
            <div>
              <div className="text-xs text-slate-600">Freight Cost</div>
              <div className="text-lg font-bold text-slate-900">
                ₹{calcResult.freight_cost_inr.toLocaleString("en-IN")}
              </div>
            </div>
            <div>
              <div className="text-xs text-slate-600">Handling &amp; Toll</div>
              <div className="text-lg font-bold text-slate-900">
                ₹{(calcResult.loading_unloading_inr + calcResult.toll_and_other_inr).toLocaleString("en-IN")}
              </div>
            </div>
            <div>
              <div className="text-xs text-agri-800">Total Estimated Transport</div>
              <div className="text-xl font-bold text-agri-700">
                ₹{calcResult.total_transport_cost_inr.toLocaleString("en-IN")}
              </div>
            </div>
            <div>
              <div className="text-xs text-slate-600">Transport Cost / Quintal</div>
              <div className="text-lg font-bold text-slate-900">
                ₹{calcResult.cost_per_quintal_inr.toLocaleString("en-IN")} / qtl
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
