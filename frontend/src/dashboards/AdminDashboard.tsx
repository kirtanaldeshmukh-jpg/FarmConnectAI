import React, { useEffect, useState } from "react";
import {
  BarChart3,
  Cpu,
  Database,
  Plus,
  RefreshCw,
  ShieldCheck,
  Upload,
  Users,
} from "lucide-react";
import { api } from "../services/api";
import { Crop, CropCategory, CropListing, Enquiry, User, Warehouse, WarehouseEnquiry } from "../types";

export const AdminDashboard: React.FC = () => {
  const [tab, setTab] = useState<
    "stats" | "users" | "catalogue" | "listings" | "market" | "warehouses" | "ml" | "audit"
  >("stats");
  const [stats, setStats] = useState<any>(null);
  const [reports, setReports] = useState<any>(null);
  const [users, setUsers] = useState<User[]>([]);
  const [userRoleFilter, setUserRoleFilter] = useState<string>("all");
  const [categories, setCategories] = useState<CropCategory[]>([]);
  const [crops, setCrops] = useState<Crop[]>([]);
  const [listings, setListings] = useState<CropListing[]>([]);
  const [enquiries, setEnquiries] = useState<Enquiry[]>([]);
  const [syncLogs, setSyncLogs] = useState<any[]>([]);
  const [models, setModels] = useState<any[]>([]);
  const [toast, setToast] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const [catForm, setCatForm] = useState({ name: "", name_kn: "", slug: "", description: "" });

  // Add crop form
  const [cropForm, setCropForm] = useState({
    category_id: 0,
    name: "",
    name_kn: "",
    slug: "",
    agmarknet_commodity_name: "",
    variety: "",
    description: "",
    season: "Kharif & Rabi",
    harvest_months: "Oct - Feb",
  });
  const [uploadCropId, setUploadCropId] = useState<number>(0);
  const [cropImgFile, setCropImgFile] = useState<File | null>(null);
  const [cropImgAlt, setCropImgAlt] = useState("");
  const [cropImgAttribution, setCropImgAttribution] = useState("Uploaded by platform administrator");
  const [cropImgPrimary, setCropImgPrimary] = useState(true);

  // Sync & CSV
  const [syncProvider, setSyncProvider] = useState("data_gov_agmarknet");
  const [syncState, setSyncState] = useState("Karnataka");
  const [csvFile, setCsvFile] = useState<File | null>(null);
  const [csvSourceLabel, setCsvSourceLabel] = useState("AGMARKNET Official CSV Export");

  // ML Train
  const [trainCommodity, setTrainCommodity] = useState("Tomato");

  // Warehouses & Audit Logs
  const [warehouses, setWarehouses] = useState<Warehouse[]>([]);
  const [warehouseEnquiries, setWarehouseEnquiries] = useState<WarehouseEnquiry[]>([]);
  const [auditLogs, setAuditLogs] = useState<any[]>([]);
  const [whCsvFile, setWhCsvFile] = useState<File | null>(null);
  const [whCsvSourceLabel, setWhCsvSourceLabel] = useState("CWC / WDRA Official Directory CSV");
  const [warehouseForm, setWarehouseForm] = useState({
    name: "",
    operator_name: "",
    ownership_type: "government" as "government" | "cooperative" | "private",
    storage_type: "kswc" as "cwc" | "kswc" | "fci" | "govt_grain" | "cooperative" | "private" | "cold_storage",
    address: "",
    district: "Kalaburagi",
    taluk: "",
    latitude: "",
    longitude: "",
    contact_phone: "",
    contact_email: "",
    capacity_mt: "",
    supported_commodities: "",
    wdra_reg_no: "",
    source_of_information: "",
    verification_status: "verified" as "verified" | "unverified" | "needs_update",
  });

  const loadAll = () => {
    Promise.allSettled([
      api.get("/admin/stats"),
      api.get("/admin/reports"),
      api.get<User[]>("/admin/users"),
      api.get<CropCategory[]>("/catalogue/categories"),
      api.get<Crop[]>("/catalogue/crops"),
      api.get<CropListing[]>("/marketplace/listings", { params: { status_filter: "all" } }),
      api.get<Enquiry[]>("/marketplace/enquiries"),
      api.get("/markets/sync-logs"),
      api.get("/ml/models"),
      api.get<Warehouse[]>("/warehouses/", { params: { include_inactive: true } }),
      api.get<WarehouseEnquiry[]>("/warehouses/enquiries"),
      api.get("/admin/audit-logs"),
    ]).then(([st, rp, us, ct, cr, ls, en, sl, ml, wh, we, al]) => {
      if (st.status === "fulfilled") setStats(st.value.data);
      if (rp.status === "fulfilled") setReports(rp.value.data);
      if (us.status === "fulfilled") setUsers(us.value.data);
      if (ct.status === "fulfilled") {
        setCategories(ct.value.data);
        if (ct.value.data.length > 0 && cropForm.category_id === 0) {
          setCropForm((p) => ({ ...p, category_id: ct.value.data[0].id }));
        }
      }
      if (cr.status === "fulfilled") {
        setCrops(cr.value.data);
        if (cr.value.data.length > 0 && uploadCropId === 0) {
          setUploadCropId(cr.value.data[0].id);
        }
      }
      if (ls.status === "fulfilled") setListings(ls.value.data);
      if (en.status === "fulfilled") setEnquiries(en.value.data);
      if (sl.status === "fulfilled") setSyncLogs(sl.value.data);
      if (ml.status === "fulfilled") setModels(ml.value.data);
      if (wh.status === "fulfilled") setWarehouses(wh.value.data);
      if (we.status === "fulfilled") setWarehouseEnquiries(we.value.data);
      if (al.status === "fulfilled") setAuditLogs(al.value.data);
    });
  };

  const handleCreateWarehouse = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    setToast(null);
    try {
      await api.post("/warehouses/", {
        name: warehouseForm.name,
        operator_name: warehouseForm.operator_name,
        ownership_type: warehouseForm.ownership_type,
        storage_type: warehouseForm.storage_type,
        address: warehouseForm.address,
        district: warehouseForm.district,
        taluk: warehouseForm.taluk || null,
        latitude: warehouseForm.latitude ? Number(warehouseForm.latitude) : null,
        longitude: warehouseForm.longitude ? Number(warehouseForm.longitude) : null,
        contact_phone: warehouseForm.contact_phone || null,
        contact_email: warehouseForm.contact_email || null,
        capacity_mt: warehouseForm.capacity_mt ? Number(warehouseForm.capacity_mt) : null,
        supported_commodities: warehouseForm.supported_commodities || null,
        wdra_reg_no: warehouseForm.wdra_reg_no || null,
        source_of_information: warehouseForm.source_of_information,
        verification_status: warehouseForm.verification_status,
      });
      setToast("Warehouse record created and logged.");
      setWarehouseForm({
        name: "",
        operator_name: "",
        ownership_type: "government",
        storage_type: "kswc",
        address: "",
        district: "Kalaburagi",
        taluk: "",
        latitude: "",
        longitude: "",
        contact_phone: "",
        contact_email: "",
        capacity_mt: "",
        supported_commodities: "",
        wdra_reg_no: "",
        source_of_information: "",
        verification_status: "verified",
      });
      loadAll();
    } catch (err: any) {
      setErrorMsg(err?.response?.data?.detail || "Failed to add warehouse.");
    }
  };

  const handleUpdateWarehouseStatus = async (
    warehouseId: number,
    patch: Partial<Warehouse>
  ) => {
    setErrorMsg(null);
    try {
      await api.put(`/warehouses/${warehouseId}`, patch);
      setToast("Warehouse record updated.");
      loadAll();
    } catch (err: any) {
      setErrorMsg(err?.response?.data?.detail || "Failed to update warehouse.");
    }
  };

  const handleEnquiryStatus = async (
    enquiryId: number,
    status: "operator_confirmed" | "rejected"
  ) => {
    setErrorMsg(null);
    try {
      await api.put(`/warehouses/enquiries/${enquiryId}/status`, { status });
      setToast(`Storage enquiry #${enquiryId} marked as ${status}.`);
      loadAll();
    } catch (err: any) {
      setErrorMsg(err?.response?.data?.detail || "Failed to update enquiry status.");
    }
  };

  const handleTriggerWarehouseSync = async () => {
    setErrorMsg(null);
    setToast(null);
    try {
      const res = await api.post("/warehouses/sync/trigger", null, { params: { state: syncState } });
      const d = res.data;
      if (d.status === "success") {
        setToast(`CWC ULIP sync complete: ${d.records_inserted} inserted, ${d.records_skipped_duplicate} duplicates skipped.`);
      } else {
        setErrorMsg(`CWC ULIP sync (${d.status}): ${d.error_message || "No records retrieved"}`);
      }
      loadAll();
    } catch (err: any) {
      setErrorMsg(err?.response?.data?.detail || "Warehouse sync request failed.");
    }
  };

  const handleUploadWarehouseCsv = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!whCsvFile) return;
    setErrorMsg(null);
    setToast(null);
    const fd = new FormData();
    fd.append("file", whCsvFile);
    fd.append("source_label", whCsvSourceLabel);
    try {
      const res = await api.post("/warehouses/sync/import-csv", fd, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      const d = res.data;
      setToast(
        `Warehouse CSV import (${d.status}): ${d.records_inserted} inserted, ${d.records_skipped_duplicate} existing updated/skipped, ${d.records_failed} failed.`
      );
      setWhCsvFile(null);
      loadAll();
    } catch (err: any) {
      setErrorMsg(err?.response?.data?.detail || "Failed to import warehouse CSV.");
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleVerifyUser = async (
    userId: number,
    status: "pending" | "verified" | "rejected",
    isActive?: boolean
  ) => {
    setErrorMsg(null);
    await api.put(`/admin/users/${userId}/verify`, {
      verification_status: status,
      ...(isActive !== undefined ? { is_active: isActive } : {}),
    });
    setToast(`User #${userId} updated.`);
    loadAll();
  };

  const handleCreateCategory = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    try {
      await api.post("/catalogue/categories", {
        ...catForm,
        slug: catForm.slug || catForm.name.toLowerCase().replace(/[^a-z0-9]+/g, "-"),
      });
      setToast(`Added category "${catForm.name}"!`);
      setCatForm({ name: "", name_kn: "", slug: "", description: "" });
      loadAll();
    } catch (err: any) {
      setErrorMsg(err.response?.data?.detail || "Could not add category.");
    }
  };

  const handleCloseListing = async (listingId: number) => {
    await api.put(`/marketplace/listings/${listingId}`, { status: "removed" });
    setToast(`Listing #${listingId} removed.`);
    loadAll();
  };

  const handleCreateCrop = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    try {
      await api.post("/catalogue/crops", {
        ...cropForm,
        slug: cropForm.slug || cropForm.name.toLowerCase().replace(/[^a-z0-9]+/g, "-"),
      });
      setToast(`Added crop "${cropForm.name}" to catalogue!`);
      setCropForm((p) => ({ ...p, name: "", name_kn: "", slug: "", description: "" }));
      loadAll();
    } catch (err: any) {
      setErrorMsg(err.response?.data?.detail || "Could not add crop.");
    }
  };

  const handleUploadCropImage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!cropImgFile || !uploadCropId) return;
    setErrorMsg(null);
    try {
      const fd = new FormData();
      fd.append("file", cropImgFile);
      if (cropImgAlt.trim()) fd.append("alt_text", cropImgAlt.trim());
      if (cropImgAttribution.trim()) fd.append("source_attribution", cropImgAttribution.trim());
      fd.append("is_primary", String(cropImgPrimary));
      await api.post(`/catalogue/crops/${uploadCropId}/images`, fd, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setToast("Crop photograph uploaded and saved!");
      setCropImgFile(null);
      setCropImgAlt("");
      loadAll();
    } catch (err: any) {
      setErrorMsg(err.response?.data?.detail || "Could not upload crop image.");
    }
  };

  const handleTriggerSync = async () => {
    setErrorMsg(null);
    setToast(null);
    const res = await api.post("/markets/sync/trigger", {
      provider_key: syncProvider,
      state: syncState,
      limit: 150,
    });
    if (res.data.status === "unavailable" || res.data.status === "failed") {
      setErrorMsg(res.data.error_message || "Market sync unavailable.");
    } else {
      setToast(
        `Sync completed: ${res.data.records_inserted} inserted, ${res.data.records_skipped_duplicate} duplicates skipped.`
      );
    }
    loadAll();
  };

  const handleCsvUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!csvFile) return;
    setErrorMsg(null);
    const fd = new FormData();
    fd.append("file", csvFile);
    fd.append("source_label", csvSourceLabel);
    const res = await api.post("/markets/sync/import-csv", fd, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    setToast(
      `CSV Import (${res.data.status}): ${res.data.records_inserted} inserted, ${res.data.records_skipped_duplicate} duplicates skipped.`
    );
    setCsvFile(null);
    loadAll();
  };

  const handleTrainModel = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    setToast(null);
    try {
      const res = await api.post("/ml/train", { commodity_name: trainCommodity, horizon_days: 7 });
      setToast(
        `Trained ${res.data.model_name} for ${res.data.commodity_name} (RMSE: ₹${res.data.rmse}, MAE: ₹${res.data.mae}).`
      );
      loadAll();
    } catch (err: any) {
      setErrorMsg(err.response?.data?.detail || "Training failed.");
    }
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      <div>
        <span className="text-xs font-bold uppercase tracking-wider text-agri-700">
          Platform Administration
        </span>
        <h1 className="text-2xl font-bold text-slate-900 sm:text-3xl">Admin Control Panel</h1>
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

      {/* Tabs */}
      <div className="mt-6 flex flex-wrap gap-2 border-b border-slate-200 pb-3">
        {[
          { id: "stats", label: "Platform Overview & Reports" },
          { id: "users", label: `Users & Verification (${users.length})` },
          { id: "catalogue", label: `Crop Catalogue (${crops.length})` },
          { id: "listings", label: `Listings & Enquiries (${listings.length})` },
          { id: "market", label: "Market Data Sync & CSV" },
          { id: "warehouses", label: `Warehouses & Storage (${warehouses.length})` },
          { id: "ml", label: `ML Models (${models.length})` },
          { id: "audit", label: `Audit Logs (${auditLogs.length})` },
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
        {tab === "stats" && stats && (
          <div className="space-y-6">
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {[
                { label: "Registered Farmers", val: stats.total_farmers, icon: Users },
                { label: "Registered Buyers", val: stats.total_buyers, icon: Users },
                { label: "Active Listings", val: stats.active_listings, icon: BarChart3 },
                {
                  label: "Order Volume (INR)",
                  val: `₹${Number(stats.total_order_volume_inr).toLocaleString("en-IN")}`,
                  icon: ShieldCheck,
                },
                { label: "Catalogue Crops", val: stats.total_crops, icon: BarChart3 },
                { label: "Stored Mandi Prices", val: stats.total_market_prices, icon: Database },
                { label: "Active ML Models", val: stats.active_ml_models, icon: Cpu },
                { label: "Latest Sync Status", val: stats.latest_sync_status, icon: RefreshCw },
              ].map((kpi) => (
                <div key={kpi.label} className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                  <div className="flex items-center justify-between text-xs text-slate-500">
                    <span>{kpi.label}</span>
                    <kpi.icon className="h-4 w-4 text-agri-600" />
                  </div>
                  <div className="mt-2 text-2xl font-bold text-slate-900">{kpi.val}</div>
                </div>
              ))}
            </div>

            {reports && (
              <div className="grid gap-6 md:grid-cols-2">
                <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                  <h3 className="font-bold text-slate-900">Crops by Category</h3>
                  <div className="mt-3 space-y-2 text-sm">
                    {reports.crops_by_category.map((c: any) => (
                      <div key={c.category} className="flex justify-between border-b border-slate-100 pb-1">
                        <span>{c.category}</span>
                        <span className="font-semibold text-agri-700">{c.crop_count}</span>
                      </div>
                    ))}
                  </div>
                </div>
                <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                  <h3 className="font-bold text-slate-900">Orders by Status</h3>
                  <div className="mt-3 space-y-2 text-sm">
                    {reports.orders_by_status.length === 0 ? (
                      <p className="text-xs text-slate-500">No orders recorded yet.</p>
                    ) : (
                      reports.orders_by_status.map((o: any) => (
                        <div key={o.status} className="flex justify-between border-b border-slate-100 pb-1">
                          <span className="capitalize">{o.status.replace(/_/g, " ")}</span>
                          <span className="font-semibold">
                            {o.count} (₹{Number(o.total_inr).toLocaleString("en-IN")})
                          </span>
                        </div>
                      ))
                    )}
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {tab === "users" && (
          <div className="space-y-4">
            <div className="flex flex-wrap gap-2">
              {["all", "farmer", "buyer", "admin"].map((role) => (
                <button
                  key={role}
                  type="button"
                  onClick={() => setUserRoleFilter(role)}
                  className={`rounded-xl px-3 py-1.5 text-xs font-semibold capitalize ${
                    userRoleFilter === role
                      ? "bg-slate-900 text-white"
                      : "border border-slate-200 bg-white text-slate-700"
                  }`}
                >
                  {role === "all" ? "All Roles" : `${role}s`}
                </button>
              ))}
            </div>
            <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
                  <thead className="bg-slate-50 text-xs font-semibold uppercase text-slate-600">
                    <tr>
                      <th className="px-4 py-3">Name</th>
                      <th className="px-4 py-3">Role &amp; Location</th>
                      <th className="px-4 py-3">Email / Mobile</th>
                      <th className="px-4 py-3">Status</th>
                      <th className="px-4 py-3">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {users
                      .filter((u) => userRoleFilter === "all" || u.role === userRoleFilter)
                      .map((u) => {
                        const verStatus =
                          u.farmer_profile?.verification_status ||
                          u.buyer_profile?.verification_status ||
                          (u.is_verified ? "verified" : "pending");
                        return (
                          <tr key={u.id}>
                            <td className="px-4 py-3 font-semibold text-slate-900">{u.full_name}</td>
                            <td className="px-4 py-3 text-xs">
                              <div className="font-semibold capitalize">{u.role}</div>
                              <div className="text-slate-500">
                                {u.farmer_profile?.district || u.buyer_profile?.business_name || "-"}
                              </div>
                            </td>
                            <td className="px-4 py-3 text-xs text-slate-600">
                              {u.email} • {u.mobile_number}
                            </td>
                            <td className="px-4 py-3">
                              <span
                                className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                                  u.is_verified ? "bg-agri-100 text-agri-800" : "bg-amber-100 text-amber-800"
                                }`}
                              >
                                {verStatus}
                              </span>
                              {!u.is_active && (
                                <span className="ml-1 rounded-full bg-red-100 px-2 py-0.5 text-[10px] font-semibold text-red-700">
                                  Inactive
                                </span>
                              )}
                            </td>
                            <td className="px-4 py-3">
                              {u.role !== "admin" && (
                                <div className="flex flex-wrap gap-1.5">
                                  <button
                                    type="button"
                                    onClick={() => handleVerifyUser(u.id, "verified", true)}
                                    className="rounded-lg bg-agri-600 px-2.5 py-1 text-xs font-semibold text-white"
                                  >
                                    Verify
                                  </button>
                                  <button
                                    type="button"
                                    onClick={() => handleVerifyUser(u.id, "rejected", u.is_active)}
                                    className="rounded-lg bg-red-100 px-2.5 py-1 text-xs font-semibold text-red-700"
                                  >
                                    Reject
                                  </button>
                                  <button
                                    type="button"
                                    onClick={() =>
                                      handleVerifyUser(u.id, verStatus as any, !u.is_active)
                                    }
                                    className="rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-semibold text-slate-700"
                                  >
                                    {u.is_active ? "Deactivate" : "Activate"}
                                  </button>
                                </div>
                              )}
                            </td>
                          </tr>
                        );
                      })}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {tab === "catalogue" && (
          <div className="grid gap-6 lg:grid-cols-2">
            <form onSubmit={handleCreateCrop} className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <h3 className="flex items-center gap-1.5 font-bold text-slate-900">
                <Plus className="h-4 w-4 text-agri-600" /> Add New Crop to Catalogue
              </h3>
              <select
                value={cropForm.category_id}
                onChange={(e) => setCropForm({ ...cropForm, category_id: Number(e.target.value) })}
                className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
              >
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>{c.name}</option>
                ))}
              </select>
              <div className="grid grid-cols-2 gap-3">
                <input
                  type="text"
                  required
                  placeholder="Crop Name (English)"
                  value={cropForm.name}
                  onChange={(e) => setCropForm({ ...cropForm, name: e.target.value })}
                  className="rounded-xl border border-slate-200 px-3 py-2 text-sm"
                />
                <input
                  type="text"
                  placeholder="Kannada Name (Optional)"
                  value={cropForm.name_kn}
                  onChange={(e) => setCropForm({ ...cropForm, name_kn: e.target.value })}
                  className="rounded-xl border border-slate-200 px-3 py-2 text-sm"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <input
                  type="text"
                  placeholder="AGMARKNET Commodity Name"
                  value={cropForm.agmarknet_commodity_name}
                  onChange={(e) => setCropForm({ ...cropForm, agmarknet_commodity_name: e.target.value })}
                  className="rounded-xl border border-slate-200 px-3 py-2 text-sm"
                />
                <input
                  type="text"
                  placeholder="Variety"
                  value={cropForm.variety}
                  onChange={(e) => setCropForm({ ...cropForm, variety: e.target.value })}
                  className="rounded-xl border border-slate-200 px-3 py-2 text-sm"
                />
              </div>
              <textarea
                required
                rows={2}
                placeholder="Crop description..."
                value={cropForm.description}
                onChange={(e) => setCropForm({ ...cropForm, description: e.target.value })}
                className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
              />
              <button type="submit" className="rounded-xl bg-agri-600 px-4 py-2 text-sm font-semibold text-white">
                Add Crop
              </button>
            </form>

            <form onSubmit={handleUploadCropImage} className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <h3 className="flex items-center gap-1.5 font-bold text-slate-900">
                <Upload className="h-4 w-4 text-agri-600" /> Upload / Replace Crop Photograph
              </h3>
              <select
                value={uploadCropId}
                onChange={(e) => setUploadCropId(Number(e.target.value))}
                className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
              >
                {crops.map((c) => (
                  <option key={c.id} value={c.id}>{c.name}</option>
                ))}
              </select>
              <input
                type="text"
                placeholder="Alt text (optional)"
                value={cropImgAlt}
                onChange={(e) => setCropImgAlt(e.target.value)}
                className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
              />
              <input
                type="text"
                placeholder="Image source / attribution"
                value={cropImgAttribution}
                onChange={(e) => setCropImgAttribution(e.target.value)}
                className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
              />
              <label className="flex items-center gap-2 text-xs text-slate-600">
                <input
                  type="checkbox"
                  checked={cropImgPrimary}
                  onChange={(e) => setCropImgPrimary(e.target.checked)}
                />
                Set as primary catalogue photograph
              </label>
              <input
                type="file"
                required
                accept="image/*"
                onChange={(e) => setCropImgFile(e.target.files?.[0] || null)}
                className="block w-full text-xs"
              />
              <button type="submit" className="rounded-xl bg-slate-900 px-4 py-2 text-sm font-semibold text-white">
                Upload Crop Image
              </button>
            </form>

            <form onSubmit={handleCreateCategory} className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm lg:col-span-2">
              <h3 className="flex items-center gap-1.5 font-bold text-slate-900">
                <Plus className="h-4 w-4 text-agri-600" /> Add New Crop Category
              </h3>
              <div className="grid gap-3 sm:grid-cols-3">
                <input
                  type="text"
                  required
                  placeholder="Category Name (English)"
                  value={catForm.name}
                  onChange={(e) => setCatForm({ ...catForm, name: e.target.value })}
                  className="rounded-xl border border-slate-200 px-3 py-2 text-sm"
                />
                <input
                  type="text"
                  placeholder="Kannada Name (Optional)"
                  value={catForm.name_kn}
                  onChange={(e) => setCatForm({ ...catForm, name_kn: e.target.value })}
                  className="rounded-xl border border-slate-200 px-3 py-2 text-sm"
                />
                <input
                  type="text"
                  placeholder="Description"
                  value={catForm.description}
                  onChange={(e) => setCatForm({ ...catForm, description: e.target.value })}
                  className="rounded-xl border border-slate-200 px-3 py-2 text-sm"
                />
              </div>
              <button type="submit" className="rounded-xl bg-agri-600 px-4 py-2 text-sm font-semibold text-white">
                Create Category
              </button>
            </form>
          </div>
        )}

        {tab === "listings" && (
          <div className="space-y-6">
            <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
              <div className="border-b border-slate-100 px-5 py-3 font-bold text-slate-900">
                Marketplace Listings Monitor ({listings.length})
              </div>
              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
                  <thead className="bg-slate-50 font-semibold uppercase text-slate-600">
                    <tr>
                      <th className="px-4 py-3">Crop / Farmer</th>
                      <th className="px-4 py-3">District</th>
                      <th className="px-4 py-3">Qty (qtl)</th>
                      <th className="px-4 py-3">Price (₹/qtl)</th>
                      <th className="px-4 py-3">Status</th>
                      <th className="px-4 py-3">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {listings.map((l) => (
                      <tr key={l.id}>
                        <td className="px-4 py-3">
                          <div className="font-semibold text-slate-900">{l.crop_name}</div>
                          <div className="text-slate-500">{l.farmer_name}</div>
                        </td>
                        <td className="px-4 py-3">{l.district}</td>
                        <td className="px-4 py-3">
                          {l.available_quantity_quintals} / {l.quantity_quintals}
                        </td>
                        <td className="px-4 py-3 font-semibold text-agri-700">
                          ₹{l.expected_price_per_quintal}
                        </td>
                        <td className="px-4 py-3 capitalize">{l.status}</td>
                        <td className="px-4 py-3">
                          {l.status !== "removed" && (
                            <button
                              type="button"
                              onClick={() => handleCloseListing(l.id)}
                              className="rounded-lg bg-red-100 px-2.5 py-1 font-semibold text-red-700"
                            >
                              Remove
                            </button>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <h3 className="font-bold text-slate-900">Recent Buyer Enquiries ({enquiries.length})</h3>
              <div className="mt-3 space-y-2 text-xs">
                {enquiries.length === 0 ? (
                  <p className="text-slate-500">No enquiries recorded yet.</p>
                ) : (
                  enquiries.map((e) => (
                    <div key={e.id} className="flex justify-between rounded-xl bg-slate-50 px-3 py-2">
                      <span>
                        <strong>{e.crop_name}</strong>: {e.buyer_name} → {e.farmer_name} (
                        {e.requested_quantity_quintals} qtl @ ₹{e.proposed_price_per_quintal}/qtl)
                      </span>
                      <span className="font-semibold capitalize">{e.status}</span>
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>
        )}

        {tab === "market" && (
          <div className="space-y-6">
            <div className="grid gap-6 md:grid-cols-2">
              <div className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                <h3 className="font-bold text-slate-900">Trigger Government API Sync</h3>
                <p className="text-xs text-slate-500">
                  Uses backend-configured <code className="font-mono">DATA_GOV_API_KEY</code> or{" "}
                  <code className="font-mono">CEDA_API_KEY</code>. If unconfigured, logs unavailable status honestly.
                </p>
                <select
                  value={syncProvider}
                  onChange={(e) => setSyncProvider(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
                >
                  <option value="data_gov_agmarknet">AGMARKNET via data.gov.in (OGD API)</option>
                  <option value="ceda_agmarknet">AGMARKNET via CEDA Ashoka API</option>
                </select>
                <input
                  type="text"
                  value={syncState}
                  onChange={(e) => setSyncState(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
                />
                <button
                  type="button"
                  onClick={handleTriggerSync}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-agri-600 px-4 py-2 text-sm font-semibold text-white"
                >
                  <RefreshCw className="h-4 w-4" /> Sync Now
                </button>
              </div>

              <form onSubmit={handleCsvUpload} className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                <div className="flex items-center justify-between">
                  <h3 className="font-bold text-slate-900">Official AGMARKNET CSV Import Fallback</h3>
                  <a
                    href="/api/v1/markets/sync/csv-template"
                    download="agmarknet_official_template.csv"
                    className="text-xs font-semibold text-agri-700 hover:underline"
                  >
                    Download CSV Template
                  </a>
                </div>
                <input
                  type="text"
                  value={csvSourceLabel}
                  onChange={(e) => setCsvSourceLabel(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm"
                />
                <input
                  type="file"
                  required
                  accept=".csv"
                  onChange={(e) => setCsvFile(e.target.files?.[0] || null)}
                  className="block w-full text-xs"
                />
                <button type="submit" className="rounded-xl bg-slate-900 px-4 py-2 text-sm font-semibold text-white">
                  Import Official CSV
                </button>
              </form>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <h3 className="font-bold text-slate-900">Recent Synchronization Logs</h3>
              <div className="mt-3 overflow-x-auto">
                <table className="min-w-full text-left text-xs">
                  <thead className="bg-slate-50 font-semibold text-slate-600">
                    <tr>
                      <th className="px-3 py-2">Source</th>
                      <th className="px-3 py-2">Type</th>
                      <th className="px-3 py-2">Status</th>
                      <th className="px-3 py-2">Inserted / Dupes / Failed</th>
                      <th className="px-3 py-2">Notes</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {syncLogs.map((l) => (
                      <tr key={l.id}>
                        <td className="px-3 py-2">{l.source_name}</td>
                        <td className="px-3 py-2">{l.sync_type}</td>
                        <td className="px-3 py-2 font-semibold">{l.status}</td>
                        <td className="px-3 py-2">
                          {l.records_inserted} / {l.records_skipped_duplicate} / {l.records_failed}
                        </td>
                        <td className="px-3 py-2 text-slate-500">{l.error_message || "-"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {tab === "ml" && (
          <div className="space-y-6">
            <form onSubmit={handleTrainModel} className="flex flex-wrap items-end gap-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <div>
                <label className="block text-xs font-semibold text-slate-600">Commodity to Train</label>
                <select
                  value={trainCommodity}
                  onChange={(e) => setTrainCommodity(e.target.value)}
                  className="mt-1 rounded-xl border border-slate-200 px-3 py-2 text-sm"
                >
                  {["Tomato", "Onion", "Potato", "Paddy", "Ragi", "Maize", "Groundnut", "Mango", "Banana"].map(
                    (c) => <option key={c} value={c}>{c}</option>
                  )}
                </select>
              </div>
              <button
                type="submit"
                className="rounded-xl bg-agri-600 px-5 py-2 text-sm font-semibold text-white hover:bg-agri-700"
              >
                Train &amp; Evaluate Models (Chronological)
              </button>
            </form>

            <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
              <div className="overflow-x-auto">
                <table className="min-w-full text-left text-xs">
                  <thead className="bg-slate-50 font-semibold text-slate-600">
                    <tr>
                      <th className="px-4 py-3">Commodity</th>
                      <th className="px-4 py-3">Best Model</th>
                      <th className="px-4 py-3">Version</th>
                      <th className="px-4 py-3">MAE</th>
                      <th className="px-4 py-3">RMSE</th>
                      <th className="px-4 py-3">sMAPE</th>
                      <th className="px-4 py-3">Train / Val Rows</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {models.map((m) => (
                      <tr key={m.id}>
                        <td className="px-4 py-3 font-bold text-slate-900">{m.commodity_name}</td>
                        <td className="px-4 py-3 text-agri-700 font-semibold">{m.model_name}</td>
                        <td className="px-4 py-3 font-mono">{m.version_tag}</td>
                        <td className="px-4 py-3">₹{m.mae}</td>
                        <td className="px-4 py-3">₹{m.rmse}</td>
                        <td className="px-4 py-3">{m.smape}%</td>
                        <td className="px-4 py-3">
                          {m.training_rows} / {m.validation_rows}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {tab === "warehouses" && (
          <div className="space-y-6">
            <div className="grid gap-6 md:grid-cols-2">
              <div className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                <h3 className="font-bold text-slate-900">Trigger CWC Warehouse API Sync (ULIP)</h3>
                <p className="text-xs text-slate-500">
                  Queries DPIIT ULIP CWC endpoint using backend-configured{" "}
                  <code className="font-mono">ULIP_API_TOKEN</code>. Logs honest{" "}
                  <code className="font-mono">unavailable</code> status when unconfigured.
                </p>
                <button
                  type="button"
                  onClick={handleTriggerWarehouseSync}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-agri-600 px-4 py-2 text-xs font-semibold text-white"
                >
                  <RefreshCw className="h-4 w-4" /> Sync CWC Warehouses
                </button>
              </div>

              <form
                onSubmit={handleUploadWarehouseCsv}
                className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
              >
                <div className="flex items-center justify-between">
                  <h3 className="font-bold text-slate-900">Official CWC / WDRA CSV Import</h3>
                  <a
                    href="/api/v1/warehouses/sync/csv-template"
                    download="cwc_wdra_warehouses_template.csv"
                    className="text-xs font-semibold text-agri-700 hover:underline"
                  >
                    Download CSV Template
                  </a>
                </div>
                <input
                  type="text"
                  value={whCsvSourceLabel}
                  onChange={(e) => setWhCsvSourceLabel(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 px-3 py-2 text-xs"
                />
                <input
                  type="file"
                  required
                  accept=".csv"
                  onChange={(e) => setWhCsvFile(e.target.files?.[0] || null)}
                  className="block w-full text-xs"
                />
                <button
                  type="submit"
                  className="rounded-xl bg-slate-900 px-4 py-2 text-xs font-semibold text-white"
                >
                  Import CWC / WDRA CSV
                </button>
              </form>
            </div>

            <form
              onSubmit={handleCreateWarehouse}
              className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
            >
              <h2 className="text-lg font-bold text-slate-900">
                Add Verified Warehouse / Godown
              </h2>
              <p className="mt-1 text-xs text-slate-600">
                Only add real facilities with verifiable source documentation. Leave capacity,
                coordinates, or phone blank if unverified.
              </p>
              <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3 text-xs">
                <input
                  required
                  placeholder="Facility Name *"
                  value={warehouseForm.name}
                  onChange={(e) => setWarehouseForm({ ...warehouseForm, name: e.target.value })}
                  className="rounded-xl border border-slate-300 px-3 py-2"
                />
                <input
                  required
                  placeholder="Operator (e.g. CWC, KSWC, FPO) *"
                  value={warehouseForm.operator_name}
                  onChange={(e) =>
                    setWarehouseForm({ ...warehouseForm, operator_name: e.target.value })
                  }
                  className="rounded-xl border border-slate-300 px-3 py-2"
                />
                <select
                  value={warehouseForm.ownership_type}
                  onChange={(e) =>
                    setWarehouseForm({ ...warehouseForm, ownership_type: e.target.value as any })
                  }
                  className="rounded-xl border border-slate-300 px-3 py-2"
                >
                  <option value="government">Government</option>
                  <option value="cooperative">Cooperative</option>
                  <option value="private">Private / WDRA</option>
                </select>
                <select
                  value={warehouseForm.storage_type}
                  onChange={(e) =>
                    setWarehouseForm({ ...warehouseForm, storage_type: e.target.value as any })
                  }
                  className="rounded-xl border border-slate-300 px-3 py-2"
                >
                  <option value="cwc">CWC (Central Warehousing Corp.)</option>
                  <option value="kswc">KSWC (Karnataka State Warehousing Corp.)</option>
                  <option value="fci">FCI</option>
                  <option value="govt_grain">Government Grain Godown</option>
                  <option value="cooperative">Cooperative Godown</option>
                  <option value="cold_storage">Cold Storage</option>
                  <option value="private">Private / Collateral Warehouse</option>
                </select>
                <input
                  required
                  placeholder="District *"
                  value={warehouseForm.district}
                  onChange={(e) => setWarehouseForm({ ...warehouseForm, district: e.target.value })}
                  className="rounded-xl border border-slate-300 px-3 py-2"
                />
                <input
                  placeholder="Taluk (optional)"
                  value={warehouseForm.taluk}
                  onChange={(e) => setWarehouseForm({ ...warehouseForm, taluk: e.target.value })}
                  className="rounded-xl border border-slate-300 px-3 py-2"
                />
                <input
                  required
                  placeholder="Full Address *"
                  value={warehouseForm.address}
                  onChange={(e) => setWarehouseForm({ ...warehouseForm, address: e.target.value })}
                  className="rounded-xl border border-slate-300 px-3 py-2 sm:col-span-2"
                />
                <input
                  placeholder="Capacity MT (leave blank if unknown)"
                  type="number"
                  step="0.01"
                  value={warehouseForm.capacity_mt}
                  onChange={(e) =>
                    setWarehouseForm({ ...warehouseForm, capacity_mt: e.target.value })
                  }
                  className="rounded-xl border border-slate-300 px-3 py-2"
                />
                <input
                  placeholder="Latitude (optional)"
                  type="number"
                  step="any"
                  value={warehouseForm.latitude}
                  onChange={(e) => setWarehouseForm({ ...warehouseForm, latitude: e.target.value })}
                  className="rounded-xl border border-slate-300 px-3 py-2"
                />
                <input
                  placeholder="Longitude (optional)"
                  type="number"
                  step="any"
                  value={warehouseForm.longitude}
                  onChange={(e) =>
                    setWarehouseForm({ ...warehouseForm, longitude: e.target.value })
                  }
                  className="rounded-xl border border-slate-300 px-3 py-2"
                />
                <input
                  placeholder="Contact Phone (optional)"
                  value={warehouseForm.contact_phone}
                  onChange={(e) =>
                    setWarehouseForm({ ...warehouseForm, contact_phone: e.target.value })
                  }
                  className="rounded-xl border border-slate-300 px-3 py-2"
                />
                <input
                  placeholder="WDRA Reg No (optional)"
                  value={warehouseForm.wdra_reg_no}
                  onChange={(e) =>
                    setWarehouseForm({ ...warehouseForm, wdra_reg_no: e.target.value })
                  }
                  className="rounded-xl border border-slate-300 px-3 py-2"
                />
                <input
                  required
                  placeholder="Source of Information (URL/Registry) *"
                  value={warehouseForm.source_of_information}
                  onChange={(e) =>
                    setWarehouseForm({ ...warehouseForm, source_of_information: e.target.value })
                  }
                  className="rounded-xl border border-slate-300 px-3 py-2 sm:col-span-2"
                />
              </div>
              <button
                type="submit"
                className="mt-4 rounded-xl bg-agri-600 px-5 py-2.5 text-xs font-semibold text-white hover:bg-agri-700"
              >
                Save Warehouse Record
              </button>
            </form>

            <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
              <div className="border-b border-slate-100 px-5 py-3">
                <h3 className="text-sm font-bold text-slate-900">
                  Warehouse Directory ({warehouses.length})
                </h3>
              </div>
              <div className="overflow-x-auto">
                <table className="min-w-full text-left text-xs">
                  <thead className="bg-slate-50 font-semibold text-slate-600">
                    <tr>
                      <th className="px-4 py-3">Name & Operator</th>
                      <th className="px-4 py-3">District / Taluk</th>
                      <th className="px-4 py-3">Capacity (MT)</th>
                      <th className="px-4 py-3">Coords</th>
                      <th className="px-4 py-3">Verification</th>
                      <th className="px-4 py-3">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {warehouses.map((w) => (
                      <tr key={w.id}>
                        <td className="px-4 py-3">
                          <div className="font-bold text-slate-900">{w.name}</div>
                          <div className="text-[11px] text-slate-500">
                            {w.operator_name} • {w.storage_type}
                          </div>
                        </td>
                        <td className="px-4 py-3">
                          {w.district}
                          {w.taluk ? ` / ${w.taluk}` : ""}
                        </td>
                        <td className="px-4 py-3">
                          {w.capacity_mt != null ? w.capacity_mt.toLocaleString() : "Unverified"}
                        </td>
                        <td className="px-4 py-3">
                          {w.latitude != null && w.longitude != null ? "Mapped" : "Missing"}
                        </td>
                        <td className="px-4 py-3">
                          <span
                            className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                              w.verification_status === "verified"
                                ? "bg-emerald-50 text-emerald-700"
                                : "bg-amber-50 text-amber-800"
                            }`}
                          >
                            {w.verification_status}
                          </span>
                          {!w.is_active && (
                            <span className="ml-1 rounded-full bg-red-50 px-2 py-0.5 text-[10px] font-semibold text-red-700">
                              inactive
                            </span>
                          )}
                        </td>
                        <td className="px-4 py-3 space-x-2 whitespace-nowrap">
                          {w.verification_status !== "verified" && (
                            <button
                              type="button"
                              onClick={() =>
                                handleUpdateWarehouseStatus(w.id, { verification_status: "verified" })
                              }
                              className="rounded-lg bg-emerald-50 px-2.5 py-1 text-[11px] font-semibold text-emerald-700"
                            >
                              Verify
                            </button>
                          )}
                          <button
                            type="button"
                            onClick={() =>
                              handleUpdateWarehouseStatus(w.id, { is_active: !w.is_active })
                            }
                            className="rounded-lg bg-slate-100 px-2.5 py-1 text-[11px] font-semibold text-slate-700"
                          >
                            {w.is_active ? "Deactivate" : "Reactivate"}
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
              <div className="border-b border-slate-100 px-5 py-3">
                <h3 className="text-sm font-bold text-slate-900">
                  Storage Enquiries & Operator Confirmations ({warehouseEnquiries.length})
                </h3>
              </div>
              <div className="overflow-x-auto">
                <table className="min-w-full text-left text-xs">
                  <thead className="bg-slate-50 font-semibold text-slate-600">
                    <tr>
                      <th className="px-4 py-3">ID</th>
                      <th className="px-4 py-3">Warehouse</th>
                      <th className="px-4 py-3">Farmer</th>
                      <th className="px-4 py-3">Commodity / Qty</th>
                      <th className="px-4 py-3">Start Date</th>
                      <th className="px-4 py-3">Status</th>
                      <th className="px-4 py-3">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {warehouseEnquiries.map((eq) => (
                      <tr key={eq.id}>
                        <td className="px-4 py-3 font-mono">#{eq.id}</td>
                        <td className="px-4 py-3 font-semibold">{eq.warehouse_name}</td>
                        <td className="px-4 py-3">{eq.requester_name}</td>
                        <td className="px-4 py-3">
                          {eq.commodity_name} ({eq.quantity_mt} MT / {eq.expected_storage_days}d)
                        </td>
                        <td className="px-4 py-3">{eq.preferred_start_date}</td>
                        <td className="px-4 py-3">{eq.status}</td>
                        <td className="px-4 py-3 space-x-2 whitespace-nowrap">
                          {eq.status === "pending_operator_confirmation" && (
                            <>
                              <button
                                type="button"
                                onClick={() => handleEnquiryStatus(eq.id, "operator_confirmed")}
                                className="rounded-lg bg-agri-600 px-2.5 py-1 text-[11px] font-semibold text-white"
                              >
                                Confirm
                              </button>
                              <button
                                type="button"
                                onClick={() => handleEnquiryStatus(eq.id, "rejected")}
                                className="rounded-lg bg-red-50 px-2.5 py-1 text-[11px] font-semibold text-red-700"
                              >
                                Reject
                              </button>
                            </>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {tab === "audit" && (
          <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
            <div className="border-b border-slate-100 px-5 py-3">
              <h2 className="text-sm font-bold text-slate-900">
                Admin Action Audit Logs ({auditLogs.length})
              </h2>
            </div>
            <div className="overflow-x-auto">
              <table className="min-w-full text-left text-xs">
                <thead className="bg-slate-50 font-semibold text-slate-600">
                  <tr>
                    <th className="px-4 py-3">Timestamp</th>
                    <th className="px-4 py-3">Admin Email</th>
                    <th className="px-4 py-3">Action</th>
                    <th className="px-4 py-3">Entity</th>
                    <th className="px-4 py-3">Details</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {auditLogs.map((log) => (
                    <tr key={log.id}>
                      <td className="px-4 py-3 whitespace-nowrap text-slate-500">
                        {new Date(log.created_at).toLocaleString()}
                      </td>
                      <td className="px-4 py-3 font-medium">{log.admin_email}</td>
                      <td className="px-4 py-3 font-mono text-agri-700">{log.action}</td>
                      <td className="px-4 py-3">
                        {log.entity_type} {log.entity_id ? `#${log.entity_id}` : ""}
                      </td>
                      <td className="px-4 py-3 text-slate-600">{log.details || "-"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
