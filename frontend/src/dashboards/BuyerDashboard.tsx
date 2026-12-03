import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Bell, CheckCircle2, PackageCheck, Search, ShoppingBag, Star } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useLanguage } from "../context/LanguageContext";
import { api, KARNATAKA_DISTRICTS, resolveMediaUrl } from "../services/api";
import { CropListing, Enquiry, Order } from "../types";

export const BuyerDashboard: React.FC = () => {
  const { user, refreshUser } = useAuth();
  const { t } = useLanguage();

  const [tab, setTab] = useState<"browse" | "enquiries" | "orders" | "profile">("browse");
  const [listings, setListings] = useState<CropListing[]>([]);
  const [enquiries, setEnquiries] = useState<Enquiry[]>([]);
  const [orders, setOrders] = useState<Order[]>([]);
  const [notifications, setNotifications] = useState<any[]>([]);
  const [search, setSearch] = useState("");
  const [toast, setToast] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const [counterOffer, setCounterOffer] = useState<Record<number, { price: string; qty: string; msg: string }>>({});
  const [deliveryLocation, setDeliveryLocation] = useState<Record<number, string>>({});
  const [reviewForm, setReviewForm] = useState<Record<number, { rating: string; comment: string }>>({});
  const [profileForm, setProfileForm] = useState({
    full_name: user?.full_name || "",
    business_name: user?.buyer_profile?.business_name || "",
    business_location: user?.buyer_profile?.business_location || "",
    district: user?.buyer_profile?.district || "Bengaluru Urban",
    buyer_type: user?.buyer_profile?.buyer_type || "wholesaler",
    gst_or_license_no: user?.buyer_profile?.gst_or_license_no || "",
  });

  const handleUpdateBuyerProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    try {
      await api.put("/auth/me/buyer", profileForm);
      await refreshUser();
      setToast("Buyer business profile updated!");
    } catch (err: any) {
      setErrorMsg(err?.response?.data?.detail || "Could not update buyer profile.");
    }
  };

  const loadAll = () => {
    Promise.allSettled([
      api.get<CropListing[]>("/marketplace/listings", { params: search ? { search } : {} }),
      api.get<Enquiry[]>("/marketplace/enquiries"),
      api.get<Order[]>("/marketplace/orders"),
      api.get("/engagement/notifications"),
    ]).then(([lRes, eRes, oRes, nRes]) => {
      if (lRes.status === "fulfilled") setListings(lRes.value.data);
      if (eRes.status === "fulfilled") setEnquiries(eRes.value.data);
      if (oRes.status === "fulfilled") setOrders(oRes.value.data);
      if (nRes.status === "fulfilled") setNotifications(nRes.value.data);
    });
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleNegotiate = async (enq: Enquiry, action: "counteroffer" | "accept") => {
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
        message: draft.msg || `Buyer ${action}`,
      });
      setToast(`Updated enquiry #${enq.id}.`);
      loadAll();
    } catch (err: any) {
      setErrorMsg(err?.response?.data?.detail || "Could not submit negotiation.");
    }
  };

  const handlePlaceOrder = async (enq: Enquiry) => {
    setErrorMsg(null);
    const loc = deliveryLocation[enq.id] || user?.buyer_profile?.business_location || "Yeshwanthpur APMC";
    try {
      await api.post("/marketplace/orders", {
        enquiry_id: enq.id,
        delivery_location: loc,
        transport_notes: "Buyer confirmed purchase from accepted negotiation",
      });
      setToast("Order placed and awaiting farmer confirmation!");
      setTab("orders");
      loadAll();
    } catch (err: any) {
      setErrorMsg(err?.response?.data?.detail || "Could not create purchase order.");
    }
  };

  const handleCompleteOrder = async (orderId: number) => {
    setErrorMsg(null);
    try {
      await api.put(`/marketplace/orders/${orderId}/status`, { status: "completed" });
      setToast("Order marked completed!");
      loadAll();
    } catch (err: any) {
      setErrorMsg(err?.response?.data?.detail || "Could not mark order completed.");
    }
  };

  const handleSubmitReview = async (orderId: number) => {
    setErrorMsg(null);
    const rv = reviewForm[orderId] || { rating: "5", comment: "Fresh produce and smooth trade." };
    try {
      await api.post("/marketplace/reviews", {
        order_id: orderId,
        rating: Number(rv.rating),
        comment: rv.comment,
      });
      setToast("Review submitted!");
    } catch (err: any) {
      setErrorMsg(err?.response?.data?.detail || "Could not submit review.");
    }
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <span className="text-xs font-bold uppercase tracking-wider text-agri-700">
            Buyer Workspace ({user?.buyer_profile?.buyer_type})
          </span>
          <h1 className="text-2xl font-bold text-slate-900 sm:text-3xl">
            {t("dashboardWelcome")}, {user?.buyer_profile?.business_name || user?.full_name}
          </h1>
          <p className="text-xs text-slate-600">{user?.buyer_profile?.business_location}</p>
        </div>
        <Link
          to="/marketplace"
          className="rounded-xl bg-agri-600 px-4 py-2 text-xs font-semibold text-white hover:bg-agri-700"
        >
          Full Marketplace Search
        </Link>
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

      {/* KPIs */}
      <div className="mt-6 grid gap-4 sm:grid-cols-3">
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>Available Farmer Lots</span>
            <ShoppingBag className="h-4 w-4 text-agri-600" />
          </div>
          <div className="mt-2 text-2xl font-bold text-slate-900">{listings.length}</div>
        </div>
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>Active Enquiries / Negotiations</span>
            <Bell className="h-4 w-4 text-amber-600" />
          </div>
          <div className="mt-2 text-2xl font-bold text-slate-900">{enquiries.length}</div>
        </div>
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>Purchase Orders</span>
            <PackageCheck className="h-4 w-4 text-emerald-600" />
          </div>
          <div className="mt-2 text-2xl font-bold text-emerald-700">{orders.length}</div>
        </div>
      </div>

      {/* Tabs */}
      <div className="mt-6 flex flex-wrap gap-2 border-b border-slate-200 pb-3">
        {[
          { id: "browse", label: "Browse & Compare Offers" },
          { id: "enquiries", label: `My Enquiries (${enquiries.length})` },
          { id: "orders", label: `Orders & History (${orders.length})` },
          { id: "profile", label: "Business Profile" },
        ].map((item) => (
          <button
            key={item.id}
            type="button"
            onClick={() => setTab(item.id as any)}
            className={`rounded-xl px-4 py-2 text-xs font-semibold ${
              tab === item.id ? "bg-agri-600 text-white" : "bg-white text-slate-700 hover:bg-agri-50"
            }`}
          >
            {item.label}
          </button>
        ))}
      </div>

      <div className="mt-6">
        {tab === "browse" && (
          <div>
            <div className="mb-4 flex gap-2">
              <div className="relative flex-1">
                <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                <input
                  type="text"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search crop, variety, district..."
                  className="w-full rounded-xl border border-slate-200 bg-white py-2 pl-9 pr-3 text-sm"
                />
              </div>
              <button
                type="button"
                onClick={loadAll}
                className="rounded-xl bg-agri-600 px-4 py-2 text-sm font-semibold text-white"
              >
                Search
              </button>
            </div>

            <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
              {listings.map((item) => (
                <div key={item.id} className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
                  <img
                    src={resolveMediaUrl(item.primary_image_url)}
                    alt={item.crop_name || "Crop"}
                    className="h-44 w-full object-cover"
                  />
                  <div className="p-4">
                    <div className="flex items-center justify-between text-xs">
                      <span className="rounded bg-agri-50 px-2 py-0.5 font-semibold text-agri-700">
                        {item.quality_grade}
                      </span>
                      <span className="text-slate-500">{item.district}</span>
                    </div>
                    <h3 className="mt-2 font-bold text-slate-900">
                      {item.crop_name} ({item.variety || "Standard"})
                    </h3>
                    <p className="text-xs text-slate-500">
                      Farmer: {item.farmer_name} • {item.available_quantity_quintals} qtl
                    </p>
                    <div className="mt-3 flex items-center justify-between">
                      <span className="text-lg font-bold text-agri-700">
                        ₹{item.expected_price_per_quintal}/qtl
                      </span>
                      <Link
                        to={`/marketplace/${item.id}`}
                        className="rounded-xl bg-agri-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-agri-700"
                      >
                        Send Enquiry
                      </Link>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {tab === "enquiries" && (
          <div className="space-y-4">
            {enquiries.length === 0 ? (
              <div className="rounded-2xl bg-white p-8 text-center text-sm text-slate-500">
                No enquiries sent yet. Browse listings to make an offer!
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
                          {enq.crop_name} — Farmer: {enq.farmer_name}
                        </h3>
                        <p className="text-xs text-slate-500">
                          Current Offer: {enq.requested_quantity_quintals} qtl at ₹
                          {enq.proposed_price_per_quintal}/qtl
                        </p>
                      </div>
                      <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold capitalize">
                        {enq.status.replace(/_/g, " ")}
                      </span>
                    </div>

                    <div className="mt-3 space-y-1.5 rounded-xl bg-slate-50 p-3 text-xs">
                      {enq.negotiations.map((n) => (
                        <div key={n.id}>
                          <strong className="capitalize">{n.sender_role}</strong> ({n.action_type}): ₹
                          {n.offer_price_per_quintal}/qtl for {n.quantity_quintals} qtl{" "}
                          {n.message ? `— "${n.message}"` : ""}
                        </div>
                      ))}
                    </div>

                    {["open", "negotiating"].includes(enq.status) && (
                      <div className="mt-4 flex flex-wrap gap-2">
                        <input
                          type="number"
                          value={draft.price}
                          onChange={(e) =>
                            setCounterOffer({ ...counterOffer, [enq.id]: { ...draft, price: e.target.value } })
                          }
                          className="w-28 rounded-xl border border-slate-200 px-3 py-1.5 text-xs"
                        />
                        <input
                          type="number"
                          value={draft.qty}
                          onChange={(e) =>
                            setCounterOffer({ ...counterOffer, [enq.id]: { ...draft, qty: e.target.value } })
                          }
                          className="w-24 rounded-xl border border-slate-200 px-3 py-1.5 text-xs"
                        />
                        <input
                          type="text"
                          value={draft.msg}
                          onChange={(e) =>
                            setCounterOffer({ ...counterOffer, [enq.id]: { ...draft, msg: e.target.value } })
                          }
                          placeholder="Message..."
                          className="flex-1 rounded-xl border border-slate-200 px-3 py-1.5 text-xs"
                        />
                        <button
                          type="button"
                          onClick={() => handleNegotiate(enq, "counteroffer")}
                          className="rounded-xl bg-amber-500 px-3 py-1.5 text-xs font-semibold text-white"
                        >
                          Counteroffer
                        </button>
                      </div>
                    )}

                    {enq.status === "accepted" && (
                      <div className="mt-4 flex flex-wrap items-center gap-2 rounded-xl border border-agri-200 bg-agri-50 p-3">
                        <input
                          type="text"
                          value={deliveryLocation[enq.id] ?? user?.buyer_profile?.business_location ?? ""}
                          onChange={(e) =>
                            setDeliveryLocation({ ...deliveryLocation, [enq.id]: e.target.value })
                          }
                          placeholder="Delivery address..."
                          className="flex-1 rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs"
                        />
                        <button
                          type="button"
                          onClick={() => handlePlaceOrder(enq)}
                          className="inline-flex items-center gap-1.5 rounded-xl bg-agri-600 px-4 py-1.5 text-xs font-semibold text-white hover:bg-agri-700"
                        >
                          <CheckCircle2 className="h-4 w-4" /> Confirm &amp; Place Order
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
                No purchase orders placed yet.
              </div>
            ) : (
              orders.map((ord) => (
                <div key={ord.id} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <div className="font-bold text-slate-900">
                        Order {ord.order_number} — Farmer: {ord.farmer_name}
                      </div>
                      <div className="text-xs text-slate-500">
                        Total: ₹{ord.total_amount_inr.toLocaleString("en-IN")} • Delivery: {ord.delivery_location}
                      </div>
                    </div>
                    <span className="rounded-full bg-agri-100 px-3 py-1 text-xs font-semibold capitalize text-agri-800">
                      {ord.status.replace(/_/g, " ")}
                    </span>
                  </div>

                  {["confirmed", "in_transit", "delivered"].includes(ord.status) && (
                    <button
                      type="button"
                      onClick={() => handleCompleteOrder(ord.id)}
                      className="mt-3 rounded-xl bg-emerald-600 px-4 py-1.5 text-xs font-semibold text-white"
                    >
                      Confirm Receipt &amp; Complete Order
                    </button>
                  )}

                  {ord.status === "completed" && (
                    <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-slate-100 pt-3">
                      <Star className="h-4 w-4 text-amber-500" />
                      <select
                        value={reviewForm[ord.id]?.rating || "5"}
                        onChange={(e) =>
                          setReviewForm({
                            ...reviewForm,
                            [ord.id]: {
                              rating: e.target.value,
                              comment: reviewForm[ord.id]?.comment || "",
                            },
                          })
                        }
                        className="rounded-lg border border-slate-200 px-2 py-1 text-xs"
                      >
                        <option value="5">5 ★</option>
                        <option value="4">4 ★</option>
                        <option value="3">3 ★</option>
                        <option value="2">2 ★</option>
                        <option value="1">1 ★</option>
                      </select>
                      <input
                        type="text"
                        placeholder="Leave farmer feedback..."
                        value={reviewForm[ord.id]?.comment || ""}
                        onChange={(e) =>
                          setReviewForm({
                            ...reviewForm,
                            [ord.id]: {
                              rating: reviewForm[ord.id]?.rating || "5",
                              comment: e.target.value,
                            },
                          })
                        }
                        className="flex-1 rounded-lg border border-slate-200 px-3 py-1 text-xs"
                      />
                      <button
                        type="button"
                        onClick={() => handleSubmitReview(ord.id)}
                        className="rounded-lg bg-slate-800 px-3 py-1 text-xs font-semibold text-white"
                      >
                        Submit Review
                      </button>
                    </div>
                  )}
                </div>
              ))
            )}
          </div>
        )}

        {tab === "profile" && (
          <form
            onSubmit={handleUpdateBuyerProfile}
            className="max-w-xl space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
          >
            <h3 className="text-lg font-bold text-slate-900">Edit Buyer Business Profile</h3>
            <div>
              <label className="block text-xs font-semibold text-slate-600">Contact Person Name</label>
              <input
                type="text"
                required
                value={profileForm.full_name}
                onChange={(e) => setProfileForm({ ...profileForm, full_name: e.target.value })}
                className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600">Business / Firm Name</label>
              <input
                type="text"
                required
                value={profileForm.business_name}
                onChange={(e) => setProfileForm({ ...profileForm, business_name: e.target.value })}
                className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
              />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-slate-600">Buyer Type</label>
                <select
                  value={profileForm.buyer_type}
                  onChange={(e) => setProfileForm({ ...profileForm, buyer_type: e.target.value })}
                  className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
                >
                  <option value="wholesaler">Wholesaler</option>
                  <option value="retailer">Retailer</option>
                  <option value="trader">Trader</option>
                  <option value="processor">Food Processor</option>
                  <option value="other">Other</option>
                </select>
              </div>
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
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600">Business Location</label>
              <input
                type="text"
                required
                value={profileForm.business_location}
                onChange={(e) => setProfileForm({ ...profileForm, business_location: e.target.value })}
                className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600">GST / APMC License No</label>
              <input
                type="text"
                value={profileForm.gst_or_license_no}
                onChange={(e) => setProfileForm({ ...profileForm, gst_or_license_no: e.target.value })}
                className="mt-1 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
              />
            </div>
            <button
              type="submit"
              className="rounded-xl bg-agri-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-agri-700"
            >
              Save Business Profile
            </button>
          </form>
        )}
      </div>

      {notifications.length > 0 && (
        <div className="mt-8 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-slate-900">Recent Notifications</h3>
            <button
              type="button"
              onClick={() => api.post("/engagement/notifications/read-all").then(loadAll)}
              className="text-xs font-medium text-agri-700 hover:underline"
            >
              Mark all read
            </button>
          </div>
          <div className="mt-2 grid gap-2 sm:grid-cols-2">
            {notifications.slice(0, 6).map((n) => (
              <div
                key={n.id}
                className={`rounded-xl border p-3 text-xs ${
                  n.is_read ? "border-slate-100 bg-slate-50" : "border-agri-200 bg-agri-50"
                }`}
              >
                <div className="font-semibold text-slate-900">{n.title}</div>
                <div className="text-slate-600">{n.message}</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
