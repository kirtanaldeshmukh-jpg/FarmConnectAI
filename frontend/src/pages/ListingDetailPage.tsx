import React, { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, BadgeCheck, Calendar, MapPin, QrCode, Send } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { api, resolveMediaUrl } from "../services/api";
import { CropListing } from "../types";

export const ListingDetailPage: React.FC = () => {
  const { id } = useParams();
  const { user } = useAuth();
  const navigate = useNavigate();

  const [listing, setListing] = useState<CropListing | null>(null);
  const [selectedImage, setSelectedImage] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [reqQty, setReqQty] = useState("");
  const [offerPrice, setOfferPrice] = useState("");
  const [message, setMessage] = useState("");
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (!id) return;
    api
      .get<CropListing>(`/marketplace/listings/${id}`)
      .then((res) => {
        setListing(res.data);
        setSelectedImage(res.data.primary_image_url || null);
        setReqQty(String(Math.min(10, res.data.available_quantity_quintals)));
        setOfferPrice(String(res.data.expected_price_per_quintal));
      })
      .finally(() => setLoading(false));
  }, [id]);

  const handleEnquiry = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!listing) return;
    setErrorMsg(null);
    setStatusMsg(null);
    setSubmitting(true);
    try {
      await api.post("/marketplace/enquiries", {
        listing_id: listing.id,
        requested_quantity_quintals: parseFloat(reqQty),
        proposed_price_per_quintal: parseFloat(offerPrice),
        message,
      });
      setStatusMsg("Purchase enquiry sent! Redirecting to your Buyer Dashboard...");
      setTimeout(() => navigate("/dashboard/buyer"), 1200);
    } catch (err: any) {
      setErrorMsg(err.response?.data?.detail || "Could not send enquiry.");
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return <div className="mx-auto max-w-5xl px-4 py-12 text-sm text-slate-500">Loading listing...</div>;
  }
  if (!listing) {
    return <div className="mx-auto max-w-5xl px-4 py-12 text-sm text-red-600">Listing not found.</div>;
  }

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
      <Link to="/marketplace" className="inline-flex items-center gap-1.5 text-sm font-medium text-agri-700 hover:underline">
        <ArrowLeft className="h-4 w-4" /> Back to Marketplace
      </Link>

      <div className="mt-6 grid gap-8 lg:grid-cols-2">
        <div className="space-y-4">
          <img
            src={resolveMediaUrl(selectedImage || listing.primary_image_url)}
            alt={listing.crop_name || "Produce"}
            className="h-80 w-full rounded-2xl border border-slate-200 object-cover shadow-sm"
          />
          {listing.images.length > 1 && (
            <div className="flex flex-wrap gap-2">
              {listing.images.map((img) => (
                <button
                  key={img.id}
                  type="button"
                  onClick={() => setSelectedImage(img.image_url)}
                  className={`overflow-hidden rounded-xl border-2 ${
                    (selectedImage || listing.primary_image_url) === img.image_url
                      ? "border-agri-600"
                      : "border-slate-200 opacity-75"
                  }`}
                >
                  <img
                    src={resolveMediaUrl(img.image_url)}
                    alt="Listing view"
                    className="h-14 w-20 object-cover"
                  />
                </button>
              ))}
            </div>
          )}

          {/* QR Produce Traceability Card */}
          {listing.traceability && (
            <div className="flex flex-col items-center gap-4 rounded-2xl border border-agri-200 bg-agri-50/70 p-5 sm:flex-row">
              {listing.traceability.qr_image_url && (
                <img
                  src={resolveMediaUrl(listing.traceability.qr_image_url)}
                  alt="Produce Traceability QR Code"
                  className="h-28 w-28 rounded-xl border border-white bg-white p-1 shadow-sm"
                />
              )}
              <div className="text-xs text-slate-700">
                <div className="flex items-center gap-1.5 font-bold text-agri-900">
                  <QrCode className="h-4 w-4 text-agri-700" />
                  QR Produce Traceability ({listing.traceability.trace_code})
                </div>
                <div className="mt-1 space-y-0.5">
                  <div>Farmer: {listing.traceability.farmer_name}</div>
                  <div>Crop: {listing.traceability.crop_name} ({listing.traceability.variety || "Standard"})</div>
                  <div>Harvest Date: {listing.traceability.harvest_date} • Grade: {listing.traceability.quality_grade}</div>
                  <div>Origin: {listing.traceability.origin_location}</div>
                </div>
              </div>
            </div>
          )}
        </div>

        <div className="space-y-6">
          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <span className="rounded-full bg-agri-100 px-3 py-1 text-xs font-semibold text-agri-800">
                  {listing.quality_grade}
                </span>
                {listing.is_sample && (
                  <span className="rounded-full bg-amber-100 px-3 py-1 text-xs font-semibold text-amber-800">
                    Sample Demo Lot
                  </span>
                )}
              </div>
              <span className="text-xs font-semibold uppercase text-slate-500">Status: {listing.status}</span>
            </div>

            <h1 className="mt-3 text-3xl font-bold text-slate-900">
              {listing.crop_name} {listing.variety ? `— ${listing.variety}` : ""}
            </h1>

            <div className="mt-2 flex flex-wrap items-center gap-3 text-sm text-slate-600">
              <span className="inline-flex items-center gap-1 font-medium text-slate-800">
                {listing.farmer_name}
                {listing.farmer_verified && <BadgeCheck className="h-4 w-4 text-agri-600" />}
              </span>
              <span className="inline-flex items-center gap-1">
                <MapPin className="h-4 w-4 text-slate-400" />
                {listing.location_text}, {listing.district}
              </span>
              <span className="inline-flex items-center gap-1">
                <Calendar className="h-4 w-4 text-slate-400" />
                Harvest: {listing.harvest_date}
              </span>
            </div>

            {listing.description && (
              <p className="mt-4 text-sm text-slate-600">{listing.description}</p>
            )}

            <div className="mt-5 grid grid-cols-2 gap-4 rounded-xl bg-slate-50 p-4">
              <div>
                <div className="text-xs text-slate-500">Farmer Asking Price</div>
                <div className="text-2xl font-bold text-agri-700">
                  ₹{listing.expected_price_per_quintal.toLocaleString("en-IN")} / qtl
                </div>
              </div>
              <div>
                <div className="text-xs text-slate-500">Available Quantity</div>
                <div className="text-2xl font-bold text-slate-900">
                  {listing.available_quantity_quintals} qtl
                </div>
              </div>
            </div>

            {listing.latest_mandi_modal_price && (
              <div className="mt-3 text-xs text-slate-500">
                Reference Govt. Mandi Modal Price: ₹{listing.latest_mandi_modal_price.toLocaleString("en-IN")}/quintal
                {listing.latest_mandi_modal_date ? ` (Reported: ${listing.latest_mandi_modal_date}` : ""}
                {listing.latest_mandi_source ? ` • ${listing.latest_mandi_source})` : listing.latest_mandi_modal_date ? ")" : ""}
              </div>
            )}
          </div>

          {/* Buyer Enquiry Form */}
          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <h2 className="text-lg font-bold text-slate-900">Send Purchase Enquiry &amp; Offer</h2>
            {!user ? (
              <p className="mt-2 text-sm text-slate-600">
                Please{" "}
                <Link to="/login" className="font-semibold text-agri-700 underline">
                  sign in as a Buyer
                </Link>{" "}
                to propose a price and negotiate directly with this farmer.
              </p>
            ) : user.role !== "buyer" ? (
              <p className="mt-2 text-xs text-slate-500">
                Logged in as {user.role}. Only registered buyer accounts can submit purchase enquiries.
              </p>
            ) : (
              <form onSubmit={handleEnquiry} className="mt-4 space-y-3">
                {errorMsg && (
                  <div className="rounded-lg bg-red-50 p-3 text-xs text-red-700">{errorMsg}</div>
                )}
                {statusMsg && (
                  <div className="rounded-lg bg-agri-50 p-3 text-xs text-agri-800">{statusMsg}</div>
                )}
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-medium text-slate-600">Quantity (Quintals)</label>
                    <input
                      type="number"
                      step="0.5"
                      min="0.5"
                      max={listing.available_quantity_quintals}
                      required
                      value={reqQty}
                      onChange={(e) => setReqQty(e.target.value)}
                      className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-600">Offered Price (₹/qtl)</label>
                    <input
                      type="number"
                      min="1"
                      required
                      value={offerPrice}
                      onChange={(e) => setOfferPrice(e.target.value)}
                      className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                    />
                  </div>
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-600">Message to Farmer</label>
                  <textarea
                    rows={3}
                    required
                    value={message}
                    onChange={(e) => setMessage(e.target.value)}
                    placeholder="Interested in purchasing this lot. Pickup from farm or nearest APMC..."
                    className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
                <button
                  type="submit"
                  disabled={submitting}
                  className="flex w-full items-center justify-center gap-2 rounded-xl bg-agri-600 py-2.5 text-sm font-semibold text-white hover:bg-agri-700 disabled:opacity-60"
                >
                  <Send className="h-4 w-4" />
                  {submitting ? "Sending Offer..." : "Send Purchase Offer"}
                </button>
              </form>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
