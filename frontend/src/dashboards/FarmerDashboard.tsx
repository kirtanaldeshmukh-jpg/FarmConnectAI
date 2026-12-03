import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Bell,
  Camera,
  Check,
  IndianRupee,
  Package,
  Pencil,
  PlusCircle,
  QrCode,
  Sparkles,
  Trash2,
  TrendingUp,
  UserCheck,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useLanguage } from "../context/LanguageContext";
import { api, KARNATAKA_DISTRICTS, resolveMediaUrl } from "../services/api";
import { Crop, CropListing, Enquiry, Order, PriceAlert } from "../types";

export const FarmerDashboard: React.FC = () => {
  const { user, refreshUser } = useAuth();
  const { t } = useLanguage();

  const [tab, setTab] = useState<"overview" | "add" | "enquiries" | "orders" | "alerts" | "profile">(
    "overview"
  );
  const [crops, setCrops] = useState<Crop[]>([]);
  const [listings, setListings] = useState<CropListing[]>([]);
  const [enquiries, setEnquiries] = useState<Enquiry[]>([]);
  const [orders, setOrders] = useState<Order[]>([]);
  const [alerts, setAlerts] = useState<PriceAlert[]>([]);
  const [notifications, setNotifications] = useState<any[]>([]);
  const [toast, setToast] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [submittingListing, setSubmittingListing] = useState(false);
  const [editingListingId, setEditingListingId] = useState<number | null>(null);
  const [editDraft, setEditDraft] = useState({
    variety: "",
    quantity_quintals: "",
    expected_price_per_quintal: "",
    quality_grade: "Grade A",
    harvest_date: "",
    location_text: "",
    description: "",
  });

  // Add listing state
  const [listingForm, setListingForm] = useState({
    crop_id: 0,
    variety: "",
    quantity_quintals: "15",
    expected_price_per_quintal: "2400",
    quality_grade: "Grade A",
    harvest_date: new Date().toISOString().split("T")[0],
    district: user?.farmer_profile?.district || "Kolar",
    location_text: user?.farmer_profile?.farm_location || "",
    description: "",
  });
  const [photoFile, setPhotoFile] = useState<File | null>(null);
  const [aiIdResult, setAiIdResult] = useState<any>(null);
  const [aiGradeResult, setAiGradeResult] = useState<any>(null);

  // Negotiation input map
  const [counterOffer, setCounterOffer] = useState<Record<number, { price: string; qty: string; msg: string }>>({});

  // Alert form
  const [alertForm, setAlertForm] = useState({
    crop_id: 0,
    target_price_per_quintal: "2600",
    condition: "above" as "above" | "below",
    alert_basis: "actual_mandi_price" as "actual_mandi_price" | "forecast_price",
  });

  // Profile edit
  const [profileForm, setProfileForm] = useState({
    full_name: user?.full_name || "",
    district: user?.farmer_profile?.district || "Kolar",
    village: user?.farmer_profile?.village || "",
    farm_location: user?.farmer_profile?.farm_location || "",
    farm_size_acres: String(user?.farmer_profile?.farm_size_acres || 2),
    primary_crops: user?.farmer_profile?.primary_crops || "",
  });

  const loadAll = () => {
    Promise.allSettled([
      api.get<Crop[]>("/catalogue/crops"),
      api.get<CropListing[]>("/marketplace/listings/my"),
      api.get<Enquiry[]>("/marketplace/enquiries"),
      api.get<Order[]>("/marketplace/orders"),
      api.get<PriceAlert[]>("/engagement/price-alerts"),
      api.get("/engagement/notifications"),
    ]).then(([cRes, lRes, eRes, oRes, aRes, nRes]) => {
      if (cRes.status === "fulfilled") {
        setCrops(cRes.value.data);
        if (cRes.value.data.length > 0) {
          setListingForm((p) => (p.crop_id ? p : { ...p, crop_id: cRes.value.data[0].id }));
          setAlertForm((p) => (p.crop_id ? p : { ...p, crop_id: cRes.value.data[0].id }));
        }
      }
      if (lRes.status === "fulfilled") setListings(lRes.value.data);
      if (eRes.status === "fulfilled") setEnquiries(eRes.value.data);
      if (oRes.status === "fulfilled") setOrders(oRes.value.data);
      if (aRes.status === "fulfilled") setAlerts(aRes.value.data);
      if (nRes.status === "fulfilled") setNotifications(nRes.value.data);
    });
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleAnalyzePhoto = async (file: File) => {
    setPhotoFile(file);
    const fd1 = new FormData();
    fd1.append("file", file);
    const fd2 = new FormData();
    fd2.append("file", file);
    const [idRes, grRes] = await Promise.allSettled([
      api.post("/ml/identify-crop", fd1, { headers: { "Content-Type": "multipart/form-data" } }),
      api.post("/ml/grade-quality", fd2, { headers: { "Content-Type": "multipart/form-data" } }),
    ]);
    if (idRes.status === "fulfilled") setAiIdResult(idRes.value.data);
    if (grRes.status === "fulfilled") {
      setAiGradeResult(grRes.value.data);
      setListingForm((prev) => ({ ...prev, quality_grade: grRes.value.data.suggested_grade }));
    }
  };

  const handleCreateListing = async (e: React.FormEvent) => {
    e.preventDefault();
    setToast(null);
    setErrorMsg(null);
    const qty = parseFloat(listingForm.quantity_quintals);
    const price = parseFloat(listingForm.expected_price_per_quintal);
    if (!listingForm.crop_id || Number.isNaN(qty) || qty <= 0 || Number.isNaN(price) || price <= 0) {
      setErrorMsg("Please select a crop and enter positive quantity and asking price.");
      return;
    }
    setSubmittingListing(true);
    try {
      const res = await api.post<CropListing>("/marketplace/listings", {
        ...listingForm,
        quantity_quintals: qty,
        expected_price_per_quintal: price,
      });
      if (photoFile) {
        const fd = new FormData();
        fd.append("file", photoFile);
        await api.post(`/marketplace/listings/${res.data.id}/images`, fd, {
          headers: { "Content-Type": "multipart/form-data" },
        });
      }
      setToast("Crop listing published with QR traceability code!");
      setPhotoFile(null);
      setAiIdResult(null);
      setAiGradeResult(null);
      setTab("overview");
      loadAll();
    } catch (err: any) {
      setErrorMsg(err?.response?.data?.detail || "Could not publish crop listing. Check all inputs.");
    } finally {
      setSubmittingListing(false);
    }
  };

  const startEditListing = (l: CropListing) => {
    setEditingListingId(l.id);
    setEditDraft({
      variety: l.variety || "",
      quantity_quintals: String(l.quantity_quintals),
      expected_price_per_quintal: String(l.expected_price_per_quintal),
      quality_grade: l.quality_grade,
      harvest_date: l.harvest_date,
      location_text: l.location_text,
      description: l.description || "",
    });
  };

  const handleSaveEditListing = async (e: React.FormEvent, listingId: number) => {
    e.preventDefault();
    setErrorMsg(null);
    const qty = parseFloat(editDraft.quantity_quintals);
    const price = parseFloat(editDraft.expected_price_per_quintal);
    if (Number.isNaN(qty) || qty <= 0 || Number.isNaN(price) || price <= 0) {
      setErrorMsg("Quantity and price must be positive numbers.");
      return;
    }
    try {
      await api.put(`/marketplace/listings/${listingId}`, {
        variety: editDraft.variety || undefined,
        quantity_quintals: qty,
        expected_price_per_quintal: price,
        quality_grade: editDraft.quality_grade,
        harvest_date: editDraft.harvest_date,
        location_text: editDraft.location_text,
        description: editDraft.description,
      });
      setToast("Crop listing updated.");
      setEditingListingId(null);
      loadAll();
    } catch (err: any) {
      setErrorMsg(err?.response?.data?.detail || "Could not update listing.");
    }
  };

  const handleToggleListingStatus = async (l: CropListing) => {
    setErrorMsg(null);
    const nextStatus = l.status === "closed" ? "active" : "closed";
    try {
      await api.put(`/marketplace/listings/${l.id}`, { status: nextStatus });
      setToast(nextStatus === "closed" ? "Listing deactivated." : "Listing reactivated and visible in Marketplace.");
      loadAll();
    } catch (err: any) {
      setErrorMsg(err?.response?.data?.detail || "Could not change listing status.");
    }
  };

  const handleDeleteListing = async (listingId: number) => {
    setErrorMsg(null);
    try {
      await api.delete(`/marketplace/listings/${listingId}`);
      setToast("Listing deleted.");
      loadAll();
    } catch (err: any) {
      setErrorMsg(err?.response?.data?.detail || "Could not delete listing.");
    }
  };

  const handleNegotiate = async (
    enq: Enquiry,
    action: "counteroffer" | "accept" | "reject"
  ) => {
    setErrorMsg(null);
    const draft = counterOffer[enq.id] || {
      price: String(enq.proposed_price_per_quintal),
      qty: String(enq.requested_quantity_quintals),
      msg: "",
    };
    try {
      await api.post(`/marketplace/enquiries/${enq.id}/negotiate`, {
        offer_price_per_quintal: parseFloat(draft.price),
        quantity_quintals: parseFloat(draft.qty),
        action_type: action,
        message: draft.msg || `Farmer action: ${action}`,
      });
      setToast(`Enquiry #${enq.id} updated (${action}).`);
      loadAll();
    } catch (err: any) {
      setErrorMsg(err?.response?.data?.detail || "Could not update enquiry negotiation.");
    }
  };

  const handleOrderStatus = async (orderId: number, status: string) => {
    setErrorMsg(null);
    try {
      await api.put(`/marketplace/orders/${orderId}/status`, { status });
      setToast(`Order updated to ${status}.`);
      loadAll();
    } catch (err: any) {
      setErrorMsg(err?.response?.data?.detail || "Could not update order status.");
    }
  };

  const handleCreateAlert = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    try {
      await api.post("/engagement/price-alerts", {
        ...alertForm,
        target_price_per_quintal: parseFloat(alertForm.target_price_per_quintal),
      });
      setToast("Price alert saved.");
      loadAll();
    } catch (err: any) {
      setErrorMsg(err?.response?.data?.detail || "Could not create price alert.");
    }
  };

  const handleUpdateProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    try {
      await api.put("/auth/me/farmer", {
        ...profileForm,
        farm_size_acres: parseFloat(profileForm.farm_size_acres),
      });
      await refreshUser();
      setToast("Farmer profile updated!");
    } catch (err: any) {
      setErrorMsg(err?.response?.data?.detail || "Could not update farmer profile.");
    }
  };

  const expectedEarnings = listings
    .filter((l) => l.status === "active" || l.status === "partially_sold")
    .reduce((acc, l) => acc + l.available_quantity_quintals * l.expected_price_per_quintal, 0);

  const completedRevenue = orders
    .filter((o) => o.status !== "cancelled")
    .reduce((acc, o) => acc + o.total_amount_inr, 0);

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <span className="text-xs font-bold uppercase tracking-wider text-agri-700">
            Farmer Workspace
          </span>
          <h1 className="text-2xl font-bold text-slate-900 sm:text-3xl">
            {t("dashboardWelcome")}, {user?.full_name}
          </h1>
          <p className="text-xs text-slate-600">
            {user?.farmer_profile?.village}, {user?.farmer_profile?.district} •{" "}
            {user?.farmer_profile?.farm_size_acres} acres • Verification:{" "}
            <span className="font-semibold capitalize">{user?.farmer_profile?.verification_status}</span>
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link
            to="/advisor"
            className="rounded-xl border border-agri-200 bg-white px-3.5 py-2 text-xs font-semibold text-agri-700 hover:bg-agri-50"
          >
            Market Advisor &amp; Transport
          </Link>
          <Link
            to="/predictions"
            className="rounded-xl bg-agri-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-agri-700"
          >
            ML Price Forecast
          </Link>
        </div>
      </div>

      {toast && (
        <div className="mt-4 rounded-xl border border-agri-200 bg-agri-50 p-3 text-sm font-medium text-agri-800">
          {toast}
        </div>
      )}
      {errorMsg && (
        <div className="mt-4 rounded-xl border border-red-200 bg-red-50 p-3 text-sm font-medium text-red-700">
          {errorMsg}
        </div>
      )}

      {/* KPI Cards */}
      <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>Active Crop Lots</span>
            <Package className="h-4 w-4 text-agri-600" />
          </div>
          <div className="mt-2 text-2xl font-bold text-slate-900">{listings.length}</div>
        </div>
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>Expected Listing Value</span>
            <IndianRupee className="h-4 w-4 text-agri-600" />
          </div>
          <div className="mt-2 text-2xl font-bold text-agri-700">
            ₹{expectedEarnings.toLocaleString("en-IN")}
          </div>
        </div>
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>Buyer Enquiries</span>
            <TrendingUp className="h-4 w-4 text-amber-600" />
          </div>
          <div className="mt-2 text-2xl font-bold text-slate-900">{enquiries.length}</div>
        </div>
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>Order Earnings</span>
            <UserCheck className="h-4 w-4 text-emerald-600" />
          </div>
          <div className="mt-2 text-2xl font-bold text-emerald-700">
            ₹{completedRevenue.toLocaleString("en-IN")}
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div className="mt-6 flex flex-wrap gap-2 border-b border-slate-200 pb-3">
        {[
          { id: "overview", label: t("myListings") },
          { id: "add", label: `+ ${t("addListing")}` },
          { id: "enquiries", label: `${t("enquiries")} (${enquiries.length})` },
          { id: "orders", label: `${t("orders")} (${orders.length})` },
          { id: "alerts", label: `${t("priceAlerts")} (${alerts.length})` },
          { id: "profile", label: "Personal Profile" },
        ].map((item) => (
          <button
            key={item.id}
            type="button"
            onClick={() => setTab(item.id as any)}
            className={`rounded-xl px-4 py-2 text-xs font-semibold transition ${
              tab === item.id
                ? "bg-agri-600 text-white"
                : "bg-white text-slate-700 hover:bg-agri-50"
            }`}
          >
            {item.label}
          </button>
        ))}
      </div>

      {/* Tab Content */}
      <div className="mt-6">
        {tab === "overview" && (
          <div className="grid gap-6 lg:grid-cols-3">
            <div className="space-y-4 lg:col-span-2">
              {listings.length === 0 ? (
                <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-8 text-center">
                  <p className="text-sm text-slate-600">You have not published any produce listings yet.</p>
                  <button
                    type="button"
                    onClick={() => setTab("add")}
                    className="mt-3 rounded-xl bg-agri-600 px-4 py-2 text-xs font-semibold text-white"
                  >
                    + Add Your First Crop Listing
                  </button>
                </div>
              ) : (
                listings.map((l) => (
                  <div
                    key={l.id}
                    className="flex flex-col gap-4 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:flex-row"
                  >
                    <img
                      src={resolveMediaUrl(l.primary_image_url)}
                      alt={l.crop_name || "Crop"}
                      className="h-28 w-full rounded-xl object-cover sm:w-36"
                    />
                    <div className="flex-1">
                      <div className="flex items-center justify-between">
                        <h3 className="font-bold text-slate-900">
                          {l.crop_name} ({l.variety || "Standard"})
                        </h3>
                        <span className="rounded-full bg-agri-50 px-2.5 py-0.5 text-xs font-semibold text-agri-700">
                          {l.status}
                        </span>
                      </div>
                      <p className="mt-1 text-xs text-slate-600">
                        Available: {l.available_quantity_quintals} / {l.quantity_quintals} qtl • Asking: ₹
                        {l.expected_price_per_quintal}/qtl • {l.quality_grade}
                      </p>
                      <p className="mt-1 text-xs text-slate-500">
                        Harvest: {l.harvest_date} • {l.location_text}, {l.district}
                      </p>
                      {l.traceability && (
                        <div className="mt-2 inline-flex items-center gap-1.5 rounded-lg bg-slate-50 px-2.5 py-1 text-[11px] font-medium text-slate-700">
                          <QrCode className="h-3.5 w-3.5 text-agri-700" />
                          Trace Code: {l.traceability.trace_code}
                        </div>
                      )}
                      <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-slate-100 pt-2.5 text-xs">
                        <Link
                          to={`/marketplace/${l.id}`}
                          className="rounded-lg border border-agri-200 px-2.5 py-1 font-semibold text-agri-700 hover:bg-agri-50"
                        >
                          View Listing &amp; QR
                        </Link>
                        <label className="cursor-pointer rounded-lg border border-slate-200 px-2.5 py-1 font-medium text-slate-700 hover:bg-slate-50">
                          + Add Photo
                          <input
                            type="file"
                            accept="image/*"
                            className="hidden"
                            onChange={async (e) => {
                              const file = e.target.files?.[0];
                              if (!file) return;
                              setErrorMsg(null);
                              try {
                                const fd = new FormData();
                                fd.append("file", file);
                                await api.post(`/marketplace/listings/${l.id}/images`, fd, {
                                  headers: { "Content-Type": "multipart/form-data" },
                                });
                                setToast("Listing photograph uploaded!");
                                loadAll();
                              } catch (err: any) {
                                setErrorMsg(err?.response?.data?.detail || "Could not upload listing photo.");
                              }
                            }}
                          />
                        </label>
                        <button
                          type="button"
                          onClick={() => (editingListingId === l.id ? setEditingListingId(null) : startEditListing(l))}
                          className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 font-medium text-slate-700 hover:bg-slate-50"
                        >
                          <Pencil className="h-3 w-3" /> {editingListingId === l.id ? "Cancel Edit" : "Edit"}
                        </button>
                        {l.status !== "sold" && (
                          <button
                            type="button"
                            onClick={() => handleToggleListingStatus(l)}
                            className="rounded-lg bg-slate-100 px-2.5 py-1 font-medium text-slate-700 hover:bg-slate-200"
                          >
                            {l.status === "closed" ? "Reactivate" : "Deactivate"}
                          </button>
                        )}
                        <button
                          type="button"
                          onClick={() => handleDeleteListing(l.id)}
                          className="inline-flex items-center gap-1 rounded-lg border border-red-200 px-2.5 py-1 font-medium text-red-700 hover:bg-red-50"
                        >
                          <Trash2 className="h-3 w-3" /> Delete
                        </button>
                      </div>
                      {editingListingId === l.id && (
                        <form
                          onSubmit={(e) => handleSaveEditListing(e, l.id)}
                          className="mt-3 grid gap-2 rounded-xl border border-agri-200 bg-agri-50/50 p-3 text-xs sm:grid-cols-3"
                        >
                          <input
                            type="text"
                            value={editDraft.variety}
                            onChange={(e) => setEditDraft({ ...editDraft, variety: e.target.value })}
                            placeholder="Variety"
                            className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5"
                          />
                          <input
                            type="number"
                            step="0.5"
                            min="0.5"
                            value={editDraft.quantity_quintals}
                            onChange={(e) => setEditDraft({ ...editDraft, quantity_quintals: e.target.value })}
                            placeholder="Qty (qtl)"
                            className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5"
                          />
                          <input
                            type="number"
                            min="1"
                            value={editDraft.expected_price_per_quintal}
                            onChange={(e) => setEditDraft({ ...editDraft, expected_price_per_quintal: e.target.value })}
                            placeholder="Price ₹/qtl"
                            className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5"
                          />
                          <select
                            value={editDraft.quality_grade}
                            onChange={(e) => setEditDraft({ ...editDraft, quality_grade: e.target.value })}
                            className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5"
                          >
                            <option>Grade A</option>
                            <option>Grade B</option>
                            <option>Grade C</option>
                            <option>Organic Certified</option>
                          </select>
                          <input
                            type="date"
                            value={editDraft.harvest_date}
                            onChange={(e) => setEditDraft({ ...editDraft, harvest_date: e.target.value })}
                            className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5"
                          />
                          <input
                            type="text"
                            value={editDraft.location_text}
                            onChange={(e) => setEditDraft({ ...editDraft, location_text: e.target.value })}
                            placeholder="Pickup Location"
                            className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5"
                          />
                          <div className="sm:col-span-3 flex justify-end gap-2">
                            <button
                              type="submit"
                              className="rounded-lg bg-agri-600 px-3 py-1.5 font-semibold text-white hover:bg-agri-700"
                            >
                              Save Changes
                            </button>
                          </div>
                        </form>
                      )}
                    </div>
                  </div>
                ))
              )}
            </div>

            {/* Notifications Sidebar */}
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex items-center justify-between">
                <h3 className="flex items-center gap-1.5 text-sm font-bold text-slate-900">
                  <Bell className="h-4 w-4 text-agri-600" /> Recent Notifications
                </h3>
                <button
                  type="button"
                  onClick={() => api.post("/engagement/notifications/read-all").then(loadAll)}
                  className="text-xs font-medium text-agri-700 hover:underline"
                >
                  Mark all read
                </button>
              </div>
              <div className="mt-3 space-y-2.5">
                {notifications.length === 0 ? (
                  <p className="text-xs text-slate-500">No notifications yet.</p>
                ) : (
                  notifications.slice(0, 8).map((n) => (
                    <div
                      key={n.id}
                      className={`rounded-xl border p-3 text-xs ${
                        n.is_read ? "border-slate-100 bg-slate-50" : "border-agri-200 bg-agri-50"
                      }`}
                    >
                      <div className="font-semibold text-slate-900">{n.title}</div>
                      <div className="mt-0.5 text-slate-600">{n.message}</div>
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>
        )}

        {tab === "add" && (
          <form
            onSubmit={handleCreateListing}
            className="grid gap-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm lg:grid-cols-2"
          >
            <div className="space-y-4">
              <h2 className="flex items-center gap-2 text-lg font-bold text-slate-900">
                <PlusCircle className="h-5 w-5 text-agri-600" /> Publish Crop Listing
              </h2>
              <div>
                <label className="block text-xs font-semibold text-slate-600">Select Crop *</label>
                <select
                  value={listingForm.crop_id}
                  onChange={(e) => setListingForm({ ...listingForm, crop_id: Number(e.target.value) })}
                  className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                >
                  {crops.map((c) => (
                    <option key={c.id} value={c.id}>{c.name}</option>
                  ))}
                </select>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-600">Variety</label>
                  <input
                    type="text"
                    value={listingForm.variety}
                    onChange={(e) => setListingForm({ ...listingForm, variety: e.target.value })}
                    placeholder="e.g., Hybrid / Nati"
                    className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-600">Quality Grade</label>
                  <select
                    value={listingForm.quality_grade}
                    onChange={(e) => setListingForm({ ...listingForm, quality_grade: e.target.value })}
                    className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                  >
                    <option>Grade A</option>
                    <option>Grade B</option>
                    <option>Grade C</option>
                    <option>Organic Certified</option>
                  </select>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-600">Quantity (Quintals) *</label>
                  <input
                    type="number"
                    step="0.5"
                    min="0.5"
                    required
                    value={listingForm.quantity_quintals}
                    onChange={(e) => setListingForm({ ...listingForm, quantity_quintals: e.target.value })}
                    className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-600">Expected Price (₹/qtl) *</label>
                  <input
                    type="number"
                    min="1"
                    required
                    value={listingForm.expected_price_per_quintal}
                    onChange={(e) =>
                      setListingForm({ ...listingForm, expected_price_per_quintal: e.target.value })
                    }
                    className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-600">Harvest Date *</label>
                  <input
                    type="date"
                    required
                    value={listingForm.harvest_date}
                    onChange={(e) => setListingForm({ ...listingForm, harvest_date: e.target.value })}
                    className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-600">District *</label>
                  <select
                    value={listingForm.district}
                    onChange={(e) => setListingForm({ ...listingForm, district: e.target.value })}
                    className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                  >
                    {KARNATAKA_DISTRICTS.map((d) => (
                      <option key={d} value={d}>{d}</option>
                    ))}
                  </select>
                </div>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600">Farm Pickup Location *</label>
                <input
                  type="text"
                  required
                  value={listingForm.location_text}
                  onChange={(e) => setListingForm({ ...listingForm, location_text: e.target.value })}
                  className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600">Description</label>
                <textarea
                  rows={2}
                  value={listingForm.description}
                  onChange={(e) => setListingForm({ ...listingForm, description: e.target.value })}
                  className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <button
                type="submit"
                disabled={submittingListing}
                className="w-full rounded-xl bg-agri-600 py-3 text-sm font-semibold text-white hover:bg-agri-700 disabled:opacity-60"
              >
                {submittingListing ? "Publishing Listing..." : "Publish Listing & Generate QR Traceability"}
              </button>
            </div>

            {/* AI Photo Analysis */}
            <div className="space-y-4 rounded-2xl border border-agri-100 bg-agri-50/50 p-5">
              <div className="flex items-center gap-2 font-bold text-agri-900">
                <Camera className="h-5 w-5 text-agri-700" />
                Upload Produce Photo (AI Crop ID &amp; Quality Prototype)
              </div>
              <input
                type="file"
                accept="image/*"
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  if (f) handleAnalyzePhoto(f);
                }}
                className="block w-full text-xs text-slate-600 file:mr-3 file:rounded-lg file:border-0 file:bg-agri-600 file:px-3 file:py-2 file:text-xs file:font-semibold file:text-white"
              />

              {aiIdResult && (
                <div className="rounded-xl border border-white bg-white p-4 text-xs shadow-sm">
                  <div className="flex items-center gap-1.5 font-bold text-slate-900">
                    <Sparkles className="h-4 w-4 text-amber-500" /> AI Crop Identification Suggestions
                  </div>
                  <div className="mt-2 space-y-1.5">
                    {aiIdResult.top_candidates.map((cand: any) => (
                      <div key={cand.crop_name} className="flex items-center justify-between">
                        <span>
                          {cand.crop_name} ({cand.category}) — {(cand.confidence * 100).toFixed(0)}%
                        </span>
                        <button
                          type="button"
                          onClick={() => {
                            const matched = crops.find(
                              (c) => c.name.toLowerCase() === cand.crop_name.toLowerCase()
                            );
                            if (matched) setListingForm((p) => ({ ...p, crop_id: matched.id }));
                          }}
                          className="rounded bg-agri-100 px-2 py-0.5 text-[11px] font-semibold text-agri-800"
                        >
                          Confirm Crop
                        </button>
                      </div>
                    ))}
                  </div>
                  <p className="mt-2 text-[11px] text-slate-500">{aiIdResult.model_note}</p>
                </div>
              )}

              {aiGradeResult && (
                <div className="rounded-xl border border-white bg-white p-4 text-xs shadow-sm">
                  <div className="font-bold text-slate-900">
                    Quality Grading Prototype: {aiGradeResult.suggested_grade} (
                    {(aiGradeResult.confidence * 100).toFixed(0)}%)
                  </div>
                  <div className="mt-1 text-slate-600">
                    Uniformity: {aiGradeResult.visual_metrics.color_uniformity_score} • Cleanliness:{" "}
                    {aiGradeResult.visual_metrics.surface_cleanliness_score}
                  </div>
                  <p className="mt-1 text-[11px] text-amber-700">{aiGradeResult.prototype_disclaimer}</p>
                </div>
              )}
            </div>
          </form>
        )}

        {tab === "enquiries" && (
          <div className="space-y-4">
            {enquiries.length === 0 ? (
              <div className="rounded-2xl bg-white p-8 text-center text-sm text-slate-500">
                No buyer enquiries received yet.
              </div>
            ) : (
              enquiries.map((enq) => {
                const draft = counterOffer[enq.id] || {
                  price: String(enq.proposed_price_per_quintal),
                  qty: String(enq.requested_quantity_quintals),
                  msg: "",
                };
                return (
                  <div key={enq.id} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <h3 className="font-bold text-slate-900">
                          {enq.crop_name} — Enquiry from {enq.buyer_business_name || enq.buyer_name}
                        </h3>
                        <p className="text-xs text-slate-500">
                          Current Terms: {enq.requested_quantity_quintals} qtl at ₹
                          {enq.proposed_price_per_quintal}/qtl
                        </p>
                      </div>
                      <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold capitalize text-slate-800">
                        {enq.status.replace(/_/g, " ")}
                      </span>
                    </div>

                    <div className="mt-3 space-y-2 rounded-xl bg-slate-50 p-3 text-xs">
                      {enq.negotiations.map((n) => (
                        <div key={n.id} className="flex justify-between gap-2 border-b border-slate-200/70 pb-1.5 last:border-0">
                          <span>
                            <strong className="capitalize">{n.sender_role}</strong> ({n.action_type}): ₹
                            {n.offer_price_per_quintal}/qtl for {n.quantity_quintals} qtl{" "}
                            {n.message ? `— "${n.message}"` : ""}
                          </span>
                          <span className="text-slate-400">
                            {new Date(n.created_at).toLocaleDateString()}
                          </span>
                        </div>
                      ))}
                    </div>

                    {!["rejected", "converted_to_order", "closed"].includes(enq.status) && (
                      <div className="mt-4 flex flex-wrap items-center gap-2">
                        <input
                          type="number"
                          value={draft.price}
                          onChange={(e) =>
                            setCounterOffer({ ...counterOffer, [enq.id]: { ...draft, price: e.target.value } })
                          }
                          placeholder="Price ₹/qtl"
                          className="w-28 rounded-xl border border-slate-200 px-3 py-1.5 text-xs"
                        />
                        <input
                          type="number"
                          value={draft.qty}
                          onChange={(e) =>
                            setCounterOffer({ ...counterOffer, [enq.id]: { ...draft, qty: e.target.value } })
                          }
                          placeholder="Qty"
                          className="w-24 rounded-xl border border-slate-200 px-3 py-1.5 text-xs"
                        />
                        <input
                          type="text"
                          value={draft.msg}
                          onChange={(e) =>
                            setCounterOffer({ ...counterOffer, [enq.id]: { ...draft, msg: e.target.value } })
                          }
                          placeholder="Counteroffer note..."
                          className="flex-1 rounded-xl border border-slate-200 px-3 py-1.5 text-xs"
                        />
                        <button
                          type="button"
                          onClick={() => handleNegotiate(enq, "counteroffer")}
                          className="rounded-xl bg-amber-500 px-3 py-1.5 text-xs font-semibold text-white hover:bg-amber-600"
                        >
                          Counteroffer
                        </button>
                        <button
                          type="button"
                          onClick={() => handleNegotiate(enq, "accept")}
                          className="inline-flex items-center gap-1 rounded-xl bg-agri-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-agri-700"
                        >
                          <Check className="h-3.5 w-3.5" /> Accept
                        </button>
                        <button
                          type="button"
                          onClick={() => handleNegotiate(enq, "reject")}
                          className="inline-flex items-center gap-1 rounded-xl bg-red-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-red-700"
                        >
                          <X className="h-3.5 w-3.5" /> Reject
                        </button>
                      </div>
                    )}
                  </div>
                );
              })
            )}
          </div>
        )}

        {tab === "orders" && (
          <div className="space-y-4">
            {orders.length === 0 ? (
              <div className="rounded-2xl bg-white p-8 text-center text-sm text-slate-500">
                No purchase orders yet.
              </div>
            ) : (
              orders.map((ord) => (
                <div key={ord.id} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <div className="text-sm font-bold text-slate-900">
                        Order {ord.order_number} — Buyer: {ord.buyer_name}
                      </div>
                      <div className="text-xs text-slate-500">
                        Delivery: {ord.delivery_location} • Total: ₹{ord.total_amount_inr.toLocaleString("en-IN")}
                      </div>
                    </div>
                    <span className="rounded-full bg-agri-100 px-3 py-1 text-xs font-semibold capitalize text-agri-800">
                      {ord.status.replace(/_/g, " ")}
                    </span>
                  </div>
                  <div className="mt-3 flex flex-wrap gap-2">
                    {ord.status === "pending_farmer_confirmation" && (
                      <button
                        type="button"
                        onClick={() => handleOrderStatus(ord.id, "confirmed")}
                        className="rounded-xl bg-agri-600 px-3.5 py-1.5 text-xs font-semibold text-white"
                      >
                        Confirm Order &amp; Reserve Stock
                      </button>
                    )}
                    {ord.status === "confirmed" && (
                      <button
                        type="button"
                        onClick={() => handleOrderStatus(ord.id, "in_transit")}
                        className="rounded-xl bg-blue-600 px-3.5 py-1.5 text-xs font-semibold text-white"
                      >
                        Mark In Transit
                      </button>
                    )}
                    {ord.status === "in_transit" && (
                      <button
                        type="button"
                        onClick={() => handleOrderStatus(ord.id, "delivered")}
                        className="rounded-xl bg-emerald-600 px-3.5 py-1.5 text-xs font-semibold text-white"
                      >
                        Mark Delivered
                      </button>
                    )}
                  </div>
                </div>
              ))
            )}
          </div>
        )}

        {tab === "alerts" && (
          <div className="grid gap-6 lg:grid-cols-2">
            <form onSubmit={handleCreateAlert} className="space-y-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <h3 className="text-base font-bold text-slate-900">Create Price Alert</h3>
              <div>
                <label className="block text-xs font-semibold text-slate-600">Crop</label>
                <select
                  value={alertForm.crop_id}
                  onChange={(e) => setAlertForm({ ...alertForm, crop_id: Number(e.target.value) })}
                  className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
                >
                  {crops.map((c) => (
                    <option key={c.id} value={c.id}>{c.name}</option>
                  ))}
                </select>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-600">Condition</label>
                  <select
                    value={alertForm.condition}
                    onChange={(e) => setAlertForm({ ...alertForm, condition: e.target.value as any })}
                    className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
                  >
                    <option value="above">Reaches or exceeds (&ge;)</option>
                    <option value="below">Drops below (&le;)</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-600">Target (₹/qtl)</label>
                  <input
                    type="number"
                    required
                    value={alertForm.target_price_per_quintal}
                    onChange={(e) =>
                      setAlertForm({ ...alertForm, target_price_per_quintal: e.target.value })
                    }
                    className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
                  />
                </div>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600">Alert Basis</label>
                <select
                  value={alertForm.alert_basis}
                  onChange={(e) => setAlertForm({ ...alertForm, alert_basis: e.target.value as any })}
                  className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
                >
                  <option value="actual_mandi_price">Actual Government-Reported Price</option>
                  <option value="forecast_price">ML Forecast-Based Threshold</option>
                </select>
              </div>
              <button
                type="submit"
                className="w-full rounded-xl bg-agri-600 py-2.5 text-sm font-semibold text-white"
              >
                Save Alert
              </button>
            </form>

            <div className="space-y-3">
              {alerts.map((a) => (
                <div key={a.id} className="flex items-center justify-between rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                  <div>
                    <div className="font-bold text-slate-900">{a.crop_name}</div>
                    <div className="text-xs text-slate-600">
                      Trigger when {a.condition} ₹{a.target_price_per_quintal}/qtl ({a.alert_basis.replace(/_/g, " ")})
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => api.delete(`/engagement/price-alerts/${a.id}`).then(loadAll)}
                    className="text-xs font-semibold text-red-600 hover:underline"
                  >
                    Remove
                  </button>
                </div>
              ))}
            </div>
          </div>
        )}

        {tab === "profile" && (
          <form onSubmit={handleUpdateProfile} className="max-w-xl space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <h3 className="text-lg font-bold text-slate-900">Edit Farmer Profile</h3>
            <div>
              <label className="block text-xs font-semibold text-slate-600">Full Name</label>
              <input
                type="text"
                value={profileForm.full_name}
                onChange={(e) => setProfileForm({ ...profileForm, full_name: e.target.value })}
                className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
              />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-slate-600">District</label>
                <select
                  value={profileForm.district}
                  onChange={(e) => setProfileForm({ ...profileForm, district: e.target.value })}
                  className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
                >
                  {KARNATAKA_DISTRICTS.map((d) => (
                    <option key={d} value={d}>{d}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600">Village</label>
                <input
                  type="text"
                  value={profileForm.village}
                  onChange={(e) => setProfileForm({ ...profileForm, village: e.target.value })}
                  className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
                />
              </div>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600">Farm Location</label>
              <input
                type="text"
                value={profileForm.farm_location}
                onChange={(e) => setProfileForm({ ...profileForm, farm_location: e.target.value })}
                className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
              />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-slate-600">Farm Size (Acres)</label>
                <input
                  type="number"
                  step="0.1"
                  value={profileForm.farm_size_acres}
                  onChange={(e) => setProfileForm({ ...profileForm, farm_size_acres: e.target.value })}
                  className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600">Primary Crops</label>
                <input
                  type="text"
                  value={profileForm.primary_crops}
                  onChange={(e) => setProfileForm({ ...profileForm, primary_crops: e.target.value })}
                  className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
                />
              </div>
            </div>
            <button type="submit" className="rounded-xl bg-agri-600 px-5 py-2.5 text-sm font-semibold text-white">
              Save Profile
            </button>
          </form>
        )}
      </div>
    </div>
  );
};
