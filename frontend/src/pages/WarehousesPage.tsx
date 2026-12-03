import React, { useEffect, useState } from "react";
import { CircleMarker, MapContainer, Popup, TileLayer } from "react-leaflet";
import { Link } from "react-router-dom";
import {
  BadgeCheck,
  Building2,
  Clock,
  MapPin,
  Phone,
  Search,
  Send,
  Warehouse as WarehouseIcon,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { api, KARNATAKA_DISTRICTS } from "../services/api";
import { Warehouse, WarehouseEnquiry } from "../types";

const ORIGIN_COORDS: Record<string, [number, number]> = {
  Kalaburagi: [17.3297, 76.8343],
  Aland: [17.56327, 76.56785],
  Chittapur: [17.10058, 77.04759],
  Bidar: [17.9104, 77.5199],
  Yadgir: [16.7702, 77.1376],
  Raichur: [16.212, 77.3439],
  Koppal: [15.3505, 76.1548],
  Ballari: [15.1394, 76.9214],
  Vijayapura: [16.8302, 75.71],
  Bagalkot: [16.1691, 75.6615],
  Belagavi: [15.8497, 74.4977],
  Dharwad: [15.4589, 75.0078],
  Gadag: [15.4315, 75.6355],
  Haveri: [14.7951, 75.3991],
  Davanagere: [14.4644, 75.9218],
  Shivamogga: [13.9299, 75.5681],
  "Bengaluru Urban": [12.9716, 77.5946],
  Mysuru: [12.2958, 76.6394],
  Mandya: [12.5218, 76.8951],
  Tumakuru: [13.3379, 77.1173],
};

const STORAGE_TYPE_LABELS: Record<string, string> = {
  cwc: "CWC (Central Warehousing Corp)",
  kswc: "KSWC (Karnataka State Warehousing Corp)",
  fci: "FCI Depot",
  govt_grain: "Government Grain Storage",
  cooperative: "Agricultural Cooperative",
  private: "Private Warehouse",
  cold_storage: "Cold Storage Facility",
};

function markerStyle(w: Warehouse) {
  if (w.storage_type === "cold_storage") {
    return { color: "#0284c7", fillColor: "#0ea5e9", label: "Cold Storage" };
  }
  if (w.ownership_type === "private") {
    return { color: "#d97706", fillColor: "#f59e0b", label: "Private Warehouse" };
  }
  if (w.ownership_type === "cooperative") {
    return { color: "#0d9488", fillColor: "#14b8a6", label: "Cooperative" };
  }
  return { color: "#15803d", fillColor: "#22c55e", label: "Government (CWC/KSWC/FCI)" };
}

export const WarehousesPage: React.FC = () => {
  const { user } = useAuth();
  const [warehouses, setWarehouses] = useState<Warehouse[]>([]);
  const [warehouseSources, setWarehouseSources] = useState<any[]>([]);
  const [myEnquiries, setMyEnquiries] = useState<WarehouseEnquiry[]>([]);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [toast, setToast] = useState<string | null>(null);

  // Filters (Default Kalaburagi selectable or All Districts)
  const [search, setSearch] = useState("");
  const [district, setDistrict] = useState("");
  const [taluk, setTaluk] = useState("");
  const [storageType, setStorageType] = useState("");
  const [originPlace, setOriginPlace] = useState("Kalaburagi");

  // Enquiry / Booking Request modal state
  const [activeWarehouse, setActiveWarehouse] = useState<Warehouse | null>(null);
  const [enqForm, setEnqForm] = useState({
    commodity_name: "Toor Dal",
    quantity_mt: "10",
    expected_storage_days: "30",
    preferred_start_date: new Date().toISOString().split("T")[0],
    purpose: "enquiry" as "enquiry" | "booking_request",
    message: "",
  });
  const [submittingEnq, setSubmittingEnq] = useState(false);
  const [verificationFilter, setVerificationFilter] = useState<"all" | "verified" | "unverified">("all");

  const loadWarehouses = (overrides?: {
    search?: string;
    district?: string;
    taluk?: string;
    storageType?: string;
    originPlace?: string;
  }) => {
    const s = overrides?.search !== undefined ? overrides.search : search;
    const d = overrides?.district !== undefined ? overrides.district : district;
    const t = overrides?.taluk !== undefined ? overrides.taluk : taluk;
    const st = overrides?.storageType !== undefined ? overrides.storageType : storageType;
    const orig = overrides?.originPlace !== undefined ? overrides.originPlace : originPlace;
    const [lat, lon] = ORIGIN_COORDS[orig] || ORIGIN_COORDS.Kalaburagi;

    setLoading(true);
    setErrorMsg(null);
    const params: Record<string, any> = {
      origin_lat: lat,
      origin_lon: lon,
    };
    if (s.trim()) params.search = s.trim();
    if (d) params.district = d;
    if (t.trim()) params.taluk = t.trim();
    if (st) params.storage_type = st;

    api
      .get<Warehouse[]>("/warehouses/", { params })
      .then((res) => setWarehouses(res.data))
      .catch((err: any) => {
        setErrorMsg(err?.response?.data?.detail || "Could not load warehouse directory.");
      })
      .finally(() => setLoading(false));
  };

  const loadMyEnquiries = () => {
    if (!user) return;
    api
      .get<WarehouseEnquiry[]>("/warehouses/enquiries")
      .then((res) => setMyEnquiries(res.data))
      .catch(() => {});
  };

  useEffect(() => {
    loadWarehouses();
  }, [district, storageType, originPlace]);

  useEffect(() => {
    api.get("/warehouses/sources").then((res) => setWarehouseSources(res.data || [])).catch(() => {});
  }, []);

  useEffect(() => {
    loadMyEnquiries();
  }, [user]);

  const handleSubmitEnquiry = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeWarehouse) return;
    const qty = parseFloat(enqForm.quantity_mt);
    const days = parseInt(enqForm.expected_storage_days, 10);
    if (Number.isNaN(qty) || qty <= 0 || Number.isNaN(days) || days <= 0) {
      setErrorMsg("Enter valid positive quantity (MT) and storage duration (days).");
      return;
    }
    setSubmittingEnq(true);
    setErrorMsg(null);
    try {
      await api.post(`/warehouses/${activeWarehouse.id}/enquiries`, {
        commodity_name: enqForm.commodity_name,
        quantity_mt: qty,
        expected_storage_days: days,
        preferred_start_date: enqForm.preferred_start_date,
        purpose: enqForm.purpose,
        message: enqForm.message,
      });
      setToast(
        `Storage ${enqForm.purpose === "booking_request" ? "booking request" : "enquiry"} logged for ${activeWarehouse.name}. Status: Pending warehouse operator confirmation.`
      );
      setActiveWarehouse(null);
      setEnqForm((p) => ({ ...p, message: "" }));
      loadMyEnquiries();
    } catch (err: any) {
      setErrorMsg(err?.response?.data?.detail || "Could not submit warehouse enquiry.");
    } finally {
      setSubmittingEnq(false);
    }
  };

  const [origLat, origLon] = ORIGIN_COORDS[originPlace] || ORIGIN_COORDS.Kalaburagi;
  const visibleWarehouses = warehouses.filter((w) =>
    verificationFilter === "all" ? true : w.verification_status === verificationFilter
  );
  const mappableWarehouses = visibleWarehouses.filter((w) => w.latitude !== null && w.latitude !== undefined && w.longitude !== null && w.longitude !== undefined);
  const unmappedCount = visibleWarehouses.length - mappableWarehouses.length;

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <span className="text-xs font-bold uppercase tracking-wider text-agri-700">
            Post-Harvest Storage &amp; Cold Chain Directory
          </span>
          <h1 className="text-3xl font-bold text-slate-900">Nearby Godowns &amp; Agricultural Storage</h1>
          <p className="mt-1 text-sm text-slate-600">
            Find CWC, KSWC, FCI, cooperative, private, and cold-storage facilities across Kalaburagi, Kalyana Karnataka, and all Karnataka districts.
          </p>
        </div>
        <div className="rounded-xl border border-agri-200 bg-agri-50 px-3.5 py-2 text-xs text-agri-900 space-y-0.5 max-w-md">
          <div className="font-semibold">CWC / WDRA Official Integration Status</div>
          {warehouseSources.length > 0 ? (
            warehouseSources.map((s) => (
              <div key={s.id} className="text-[11px]">
                <span className="font-medium">{s.provider_key === "cwc_ulip_warehouse" ? "CWC ULIP API" : "CWC/WDRA CSV"}:</span>{" "}
                {s.last_successful_sync_at
                  ? `Synced ${new Date(s.last_successful_sync_at).toLocaleString("en-IN", { timeZone: "Asia/Kolkata" })} IST`
                  : s.provider_key === "cwc_ulip_warehouse"
                  ? "Not yet synced (ULIP_API_TOKEN required)"
                  : "Not yet imported (verified static directory seeded)"}
              </div>
            ))
          ) : (
            <div className="text-[11px]">Verified public CWC/KSWC/WDRA directory records seeded.</div>
          )}
        </div>
      </div>

      {/* Filters */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          loadWarehouses();
        }}
        className="mt-6 grid gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-2 lg:grid-cols-6"
      >
        <div className="relative lg:col-span-2">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search CWC, KSWC, Nehru Gunj, Hirapur, commodity..."
            className="w-full rounded-xl border border-slate-200 py-2 pl-9 pr-3 text-sm"
          />
        </div>
        <select
          aria-label="Filter by district"
          value={district}
          onChange={(e) => setDistrict(e.target.value)}
          className="rounded-xl border border-slate-200 px-3 py-2 text-sm"
        >
          <option value="">All Districts</option>
          {KARNATAKA_DISTRICTS.map((d) => (
            <option key={d} value={d}>{d}</option>
          ))}
        </select>
        <input
          type="text"
          value={taluk}
          onChange={(e) => setTaluk(e.target.value)}
          placeholder="Taluk (e.g. Aland, Chittapur)"
          aria-label="Filter by taluk"
          className="rounded-xl border border-slate-200 px-3 py-2 text-sm"
        />
        <select
          aria-label="Filter by storage type"
          value={storageType}
          onChange={(e) => setStorageType(e.target.value)}
          className="rounded-xl border border-slate-200 px-3 py-2 text-sm"
        >
          <option value="">All Storage Types</option>
          {Object.entries(STORAGE_TYPE_LABELS).map(([k, lbl]) => (
            <option key={k} value={k}>{lbl}</option>
          ))}
        </select>
        <div className="flex flex-wrap gap-2">
          <select
            aria-label="Distance from origin"
            value={originPlace}
            onChange={(e) => setOriginPlace(e.target.value)}
            className="flex-1 rounded-xl border border-slate-200 px-2.5 py-2 text-xs font-medium"
            title="Measure distance from your town"
          >
            {Object.keys(ORIGIN_COORDS).map((k) => (
              <option key={k} value={k}>Near: {k}</option>
            ))}
          </select>
          <select
            aria-label="Filter by verification status"
            value={verificationFilter}
            onChange={(e) => setVerificationFilter(e.target.value as any)}
            className="rounded-xl border border-slate-200 px-2.5 py-2 text-xs font-medium"
          >
            <option value="all">All Status</option>
            <option value="verified">Verified Only</option>
            <option value="unverified">Verification Pending</option>
          </select>
          <button
            type="submit"
            className="rounded-xl bg-agri-600 px-4 py-2 text-sm font-semibold text-white hover:bg-agri-700"
          >
            Search
          </button>
        </div>
      </form>

      {toast && (
        <div className="mt-4 rounded-xl border border-agri-200 bg-agri-50 p-3 text-sm font-medium text-agri-800">
          {toast}
        </div>
      )}
      {errorMsg && (
        <div className="mt-4 rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          {errorMsg}
        </div>
      )}

      {/* Map + Legend */}
      <div className="mt-6 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2 text-xs">
          <div className="flex flex-wrap items-center gap-4">
            <span className="inline-flex items-center gap-1.5 font-medium text-slate-700">
              <span className="h-3 w-3 rounded-full bg-green-500" /> Government (CWC/KSWC/FCI)
            </span>
            <span className="inline-flex items-center gap-1.5 font-medium text-slate-700">
              <span className="h-3 w-3 rounded-full bg-sky-500" /> Cold Storage
            </span>
            <span className="inline-flex items-center gap-1.5 font-medium text-slate-700">
              <span className="h-3 w-3 rounded-full bg-teal-500" /> Cooperative
            </span>
            <span className="inline-flex items-center gap-1.5 font-medium text-slate-700">
              <span className="h-3 w-3 rounded-full bg-amber-500" /> Private Warehouse
            </span>
            <span className="inline-flex items-center gap-1.5 font-medium text-slate-700">
              <span className="h-3 w-3 rounded-full bg-slate-900" /> Origin ({originPlace})
            </span>
          </div>
          {unmappedCount > 0 && (
            <span className="text-[11px] text-amber-700">
              {unmappedCount} facility record(s) lack verified street-level GPS coordinates and appear in the list below without map pins.
            </span>
          )}
        </div>
        <div className="h-80 w-full overflow-hidden rounded-xl border border-slate-200">
          <MapContainer center={[origLat, origLon]} zoom={8} style={{ height: "100%", width: "100%" }}>
            <TileLayer
              attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
              url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
            />
            <CircleMarker
              center={[origLat, origLon]}
              radius={8}
              pathOptions={{ color: "#0f172a", fillColor: "#0f172a", fillOpacity: 0.9 }}
            >
              <Popup>
                <strong>Origin Reference: {originPlace}</strong>
              </Popup>
            </CircleMarker>
            {mappableWarehouses.map((w) => {
              const st = markerStyle(w);
              return (
                <CircleMarker
                  key={w.id}
                  center={[w.latitude!, w.longitude!]}
                  radius={9}
                  pathOptions={{ color: st.color, fillColor: st.fillColor, fillOpacity: 0.85 }}
                >
                  <Popup>
                    <div className="text-xs space-y-1">
                      <div className="font-bold">{w.name}</div>
                      <div>{st.label} • {w.district}{w.taluk ? ` (${w.taluk})` : ""}</div>
                      {w.capacity_mt != null && <div>Capacity: {w.capacity_mt.toLocaleString("en-IN")} MT</div>}
                      {w.distance_km != null && <div>Distance: {w.distance_km} km from {originPlace}</div>}
                    </div>
                  </Popup>
                </CircleMarker>
              );
            })}
          </MapContainer>
        </div>
      </div>

      {/* Results List */}
      <div className="mt-6">
        {loading ? (
          <div className="rounded-2xl bg-white p-8 text-center text-sm text-slate-500">
            Loading Karnataka warehouse directory...
          </div>
        ) : visibleWarehouses.length === 0 ? (
          <div className="rounded-2xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
            No warehouses matched your filter criteria.
          </div>
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {visibleWarehouses.map((w) => {
              const st = markerStyle(w);
              const isVerified = w.verification_status === "verified";
              return (
                <div
                  key={w.id}
                  className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
                >
                  <div>
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                          w.storage_type === "cold_storage"
                            ? "bg-sky-100 text-sky-800"
                            : w.ownership_type === "private"
                            ? "bg-amber-100 text-amber-800"
                            : "bg-agri-100 text-agri-800"
                        }`}
                      >
                        {STORAGE_TYPE_LABELS[w.storage_type] || w.storage_type}
                      </span>
                      {isVerified ? (
                        <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-semibold text-emerald-700">
                          <BadgeCheck className="h-3.5 w-3.5" /> Verified
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-2.5 py-0.5 text-xs font-semibold text-amber-800">
                          <Clock className="h-3.5 w-3.5" /> Verification pending
                        </span>
                      )}
                    </div>

                    <h2 className="mt-2 flex items-start gap-2 text-lg font-bold text-slate-900">
                      <WarehouseIcon className="mt-0.5 h-5 w-5 shrink-0 text-agri-700" />
                      <span>{w.name}</span>
                    </h2>
                    <div className="mt-1 text-xs font-medium text-slate-600">
                      Operator: {w.operator_name} ({w.ownership_type})
                    </div>

                    <div className="mt-2 flex items-start gap-1.5 text-xs text-slate-600">
                      <MapPin className="mt-0.5 h-3.5 w-3.5 shrink-0 text-slate-400" />
                      <span>
                        {w.address} • {w.district}
                        {w.taluk ? ` (${w.taluk} Taluk)` : ""}
                      </span>
                    </div>

                    <div className="mt-3 grid grid-cols-2 gap-2 rounded-xl bg-slate-50 p-3 text-xs">
                      <div>
                        <div className="text-slate-500">Official Capacity</div>
                        <div className="font-bold text-slate-900">
                          {w.capacity_mt != null
                            ? `${w.capacity_mt.toLocaleString("en-IN")} MT`
                            : "Not published in directory"}
                        </div>
                      </div>
                      <div>
                        <div className="text-slate-500">Distance ({originPlace})</div>
                        <div className="font-bold text-agri-700">
                          {w.distance_km != null ? `${w.distance_km} km` : "Coordinates not verified"}
                        </div>
                      </div>
                    </div>

                    <div className="mt-3 space-y-1 text-xs text-slate-600">
                      <div className="flex items-center gap-1.5">
                        <Phone className="h-3.5 w-3.5 text-slate-400" />
                        <span>
                          {w.contact_phone || w.contact_email
                            ? `${w.contact_phone || ""}${w.contact_phone && w.contact_email ? " • " : ""}${w.contact_email || ""}`
                            : "Direct phone/email not listed in public directory"}
                        </span>
                      </div>
                      {w.supported_commodities && (
                        <div>
                          <strong>Commodities:</strong> {w.supported_commodities}
                        </div>
                      )}
                      {w.wdra_reg_no && (
                        <div>
                          <strong>WDRA Reg. No.:</strong> {w.wdra_reg_no}
                        </div>
                      )}
                      <div className="text-[11px] text-slate-400">
                        Source: {w.source_of_information}
                        {w.last_verification_date ? ` • Verified: ${w.last_verification_date}` : ""}
                      </div>
                    </div>
                  </div>

                  <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3">
                    <span className="text-[11px] text-slate-500">
                      {w.public_booking_confirmed
                        ? "Online booking request supported (requires operator confirmation)"
                        : "Enquiry / Request logged for operator confirmation"}
                    </span>
                    <button
                      type="button"
                      onClick={() => setActiveWarehouse(w)}
                      className="inline-flex items-center gap-1.5 rounded-xl bg-agri-600 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-agri-700"
                    >
                      <Send className="h-3.5 w-3.5" /> Storage Enquiry
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Logged-in User's Storage Enquiries */}
      {user && myEnquiries.length > 0 && (
        <div className="mt-8 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
            <Building2 className="h-5 w-5 text-agri-600" /> My Storage Enquiries &amp; Booking Requests
          </h3>
          <div className="mt-3 space-y-2">
            {myEnquiries.map((eq) => (
              <div
                key={eq.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-100 bg-slate-50 p-3 text-xs"
              >
                <div>
                  <div className="font-bold text-slate-900">
                    {eq.warehouse_name} ({eq.warehouse_district})
                  </div>
                  <div className="text-slate-600">
                    {eq.commodity_name} • {eq.quantity_mt} MT • {eq.expected_storage_days} days from{" "}
                    {eq.preferred_start_date}
                  </div>
                  {eq.operator_notes && (
                    <div className="mt-0.5 text-slate-500">Note: {eq.operator_notes}</div>
                  )}
                </div>
                <span
                  className={`rounded-full px-2.5 py-1 font-semibold uppercase ${
                    eq.status === "operator_confirmed"
                      ? "bg-emerald-100 text-emerald-800"
                      : eq.status === "rejected"
                      ? "bg-red-100 text-red-800"
                      : "bg-amber-100 text-amber-800"
                  }`}
                >
                  {eq.status.replace(/_/g, " ")}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Enquiry Modal */}
      {activeWarehouse && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
          <div className="w-full max-w-lg rounded-2xl bg-white p-6 shadow-xl">
            <h3 className="text-lg font-bold text-slate-900">
              Storage Enquiry — {activeWarehouse.name}
            </h3>
            <p className="mt-1 text-xs text-slate-600">
              Requests remain <strong>Pending Operator Confirmation</strong> until confirmed by the warehouse operator.
            </p>
            {!user ? (
              <div className="mt-4 space-y-3 text-sm">
                <p className="text-slate-600">Please sign in to submit a warehouse storage enquiry.</p>
                <div className="flex justify-end gap-2">
                  <button
                    type="button"
                    onClick={() => setActiveWarehouse(null)}
                    className="rounded-xl border border-slate-200 px-4 py-2 text-xs font-semibold"
                  >
                    Close
                  </button>
                  <Link
                    to="/login"
                    className="rounded-xl bg-agri-600 px-4 py-2 text-xs font-semibold text-white"
                  >
                    Go to Login
                  </Link>
                </div>
              </div>
            ) : (
              <form onSubmit={handleSubmitEnquiry} className="mt-4 space-y-3 text-xs">
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="font-semibold text-slate-600">Commodity *</label>
                    <input
                      type="text"
                      required
                      value={enqForm.commodity_name}
                      onChange={(e) => setEnqForm({ ...enqForm, commodity_name: e.target.value })}
                      className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label className="font-semibold text-slate-600">Request Type</label>
                    <select
                      value={enqForm.purpose}
                      onChange={(e) => setEnqForm({ ...enqForm, purpose: e.target.value as any })}
                      className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                    >
                      <option value="enquiry">Space / Tariff Enquiry</option>
                      <option value="booking_request">Slot Booking Request</option>
                    </select>
                  </div>
                </div>
                <div className="grid grid-cols-3 gap-3">
                  <div>
                    <label className="font-semibold text-slate-600">Quantity (MT) *</label>
                    <input
                      type="number"
                      step="0.5"
                      min="0.5"
                      required
                      value={enqForm.quantity_mt}
                      onChange={(e) => setEnqForm({ ...enqForm, quantity_mt: e.target.value })}
                      className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label className="font-semibold text-slate-600">Days *</label>
                    <input
                      type="number"
                      min="1"
                      required
                      value={enqForm.expected_storage_days}
                      onChange={(e) =>
                        setEnqForm({ ...enqForm, expected_storage_days: e.target.value })
                      }
                      className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label className="font-semibold text-slate-600">Start Date *</label>
                    <input
                      type="date"
                      required
                      value={enqForm.preferred_start_date}
                      onChange={(e) =>
                        setEnqForm({ ...enqForm, preferred_start_date: e.target.value })
                      }
                      className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                    />
                  </div>
                </div>
                <div>
                  <label className="font-semibold text-slate-600">Message *</label>
                  <textarea
                    rows={3}
                    required
                    value={enqForm.message}
                    onChange={(e) => setEnqForm({ ...enqForm, message: e.target.value })}
                    placeholder="Specify bag count, moisture level, or cold/dry storage questions..."
                    className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
                <div className="flex justify-end gap-2 pt-2">
                  <button
                    type="button"
                    onClick={() => setActiveWarehouse(null)}
                    className="rounded-xl border border-slate-200 px-4 py-2 font-semibold text-slate-700"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={submittingEnq}
                    className="rounded-xl bg-agri-600 px-4 py-2 font-semibold text-white hover:bg-agri-700 disabled:opacity-60"
                  >
                    {submittingEnq ? "Submitting..." : "Submit Request"}
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
