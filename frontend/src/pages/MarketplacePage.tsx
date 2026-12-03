import React, { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { BadgeCheck, Search, TrendingUp } from "lucide-react";
import { api, KARNATAKA_DISTRICTS, resolveMediaUrl } from "../services/api";
import { CropCategory, CropListing } from "../types";

export const MarketplacePage: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const [listings, setListings] = useState<CropListing[]>([]);
  const [categories, setCategories] = useState<CropCategory[]>([]);
  const [demand, setDemand] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  const [cropId, setCropId] = useState(searchParams.get("crop_id") || "");
  const [search, setSearch] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [district, setDistrict] = useState("");
  const [minQty, setMinQty] = useState("");
  const [minPrice, setMinPrice] = useState("");
  const [maxPrice, setMaxPrice] = useState("");
  const [sortBy, setSortBy] = useState<"newest" | "price_asc" | "price_desc" | "qty_desc">("newest");
  const [compareIds, setCompareIds] = useState<number[]>([]);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    api.get<CropCategory[]>("/catalogue/categories").then((res) => setCategories(res.data));
    api.get("/ml/demand-insights").then((res) => setDemand(res.data.slice(0, 4))).catch(() => {});
  }, []);

  const loadListings = (overrides?: {
    cropId?: string;
    search?: string;
    categoryId?: string;
    district?: string;
    minQty?: string;
    minPrice?: string;
    maxPrice?: string;
    sortBy?: string;
  }) => {
    const crId = overrides?.cropId !== undefined ? overrides.cropId : cropId;
    const s = overrides?.search !== undefined ? overrides.search : search;
    const cId = overrides?.categoryId !== undefined ? overrides.categoryId : categoryId;
    const dist = overrides?.district !== undefined ? overrides.district : district;
    const mQty = overrides?.minQty !== undefined ? overrides.minQty : minQty;
    const mnP = overrides?.minPrice !== undefined ? overrides.minPrice : minPrice;
    const mxP = overrides?.maxPrice !== undefined ? overrides.maxPrice : maxPrice;
    const sBy = overrides?.sortBy !== undefined ? overrides.sortBy : sortBy;

    if (mnP && mxP && parseFloat(mnP) > parseFloat(mxP)) {
      setErrorMsg("Minimum price cannot exceed maximum price.");
      return;
    }
    setErrorMsg(null);
    setLoading(true);
    const params: Record<string, string | number> = { sort_by: sBy };
    if (crId && !s.trim() && !cId) params.crop_id = crId;
    if (s.trim()) params.search = s.trim();
    if (cId) params.category_id = cId;
    if (dist) params.district = dist;
    if (mQty) params.min_quantity = mQty;
    if (mnP) params.min_price = mnP;
    if (mxP) params.max_price = mxP;

    api
      .get<CropListing[]>("/marketplace/listings", { params })
      .then((res) => setListings(res.data))
      .catch((err: any) => {
        setErrorMsg(err?.response?.data?.detail || "Could not load marketplace listings.");
      })
      .finally(() => setLoading(false));
  };

  const resetFilters = () => {
    setCropId("");
    setSearch("");
    setCategoryId("");
    setDistrict("");
    setMinQty("");
    setMinPrice("");
    setMaxPrice("");
    setSortBy("newest");
    setSearchParams({});
    loadListings({
      cropId: "",
      search: "",
      categoryId: "",
      district: "",
      minQty: "",
      minPrice: "",
      maxPrice: "",
      sortBy: "newest",
    });
  };

  const toggleCompare = (id: number) => {
    setCompareIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : prev.length < 3 ? [...prev, id] : prev
    );
  };

  const sortedListings = [...listings].sort((a, b) => {
    if (sortBy === "price_asc") return a.expected_price_per_quintal - b.expected_price_per_quintal;
    if (sortBy === "price_desc") return b.expected_price_per_quintal - a.expected_price_per_quintal;
    if (sortBy === "qty_desc") return b.available_quantity_quintals - a.available_quantity_quintals;
    return 0;
  });

  const comparedItems = sortedListings.filter((l) => compareIds.includes(l.id));

  useEffect(() => {
    loadListings();
  }, [categoryId, district, sortBy]);

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <h1 className="text-3xl font-bold text-slate-900">Direct Farmer-Buyer Marketplace</h1>
          <p className="mt-1 text-sm text-slate-600">
            Browse verified farm produce lots, compare asking prices with official mandi modal rates,
            and negotiate directly with farmers.
          </p>
        </div>
        <Link
          to="/group-selling"
          className="rounded-xl border border-agri-300 bg-agri-50 px-4 py-2 text-sm font-semibold text-agri-800 hover:bg-agri-100"
        >
          Explore Group Selling Pools →
        </Link>
      </div>

      {/* Platform Demand Signal Strip */}
      {demand.length > 0 && (
        <div className="mt-5 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-agri-700">
            <TrendingUp className="h-4 w-4" /> Platform Demand Signals (Last 30 Days Enquiries vs Listings)
          </div>
          <div className="mt-2 grid gap-2 sm:grid-cols-4">
            {demand.map((d) => (
              <div key={d.crop_id} className="rounded-xl bg-slate-50 px-3 py-2 text-xs">
                <div className="font-bold text-slate-900">{d.crop_name}</div>
                <div className="text-agri-700">{d.demand_signal}</div>
                <div className="text-[11px] text-slate-500">
                  {d.enquiry_count_last_30_days} enquiries • {d.total_listed_quantity_quintals} qtl listed
                </div>
              </div>
            ))}
          </div>
          <p className="mt-2 text-[11px] text-slate-400">
            Note: Computed strictly from on-platform listings and buyer enquiries, not total statewide market demand.
          </p>
        </div>
      )}

      {/* Search & Filter */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          loadListings();
        }}
        className="mt-6 flex flex-wrap items-center gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm"
      >
        <div className="relative min-w-[200px] flex-1">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              if (cropId) {
                setCropId("");
                setSearchParams({});
              }
            }}
            placeholder="Search crop (e.g. Toor Dal, Toordal), variety, location..."
            className="w-full rounded-xl border border-slate-200 py-2 pl-9 pr-3 text-sm"
          />
        </div>
        <select
          aria-label="Filter by category"
          value={categoryId}
          onChange={(e) => {
            setCategoryId(e.target.value);
            if (cropId) {
              setCropId("");
              setSearchParams({});
            }
          }}
          className="rounded-xl border border-slate-200 px-3 py-2 text-sm"
        >
          <option value="">All Categories</option>
          {categories.map((c) => (
            <option key={c.id} value={c.id}>{c.name}</option>
          ))}
        </select>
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
        <div className="flex flex-col">
          <span className="text-[10px] font-semibold uppercase text-slate-500">Min Qty (qtl)</span>
          <input
            type="number"
            min="0"
            step="0.5"
            value={minQty}
            onChange={(e) => setMinQty(e.target.value)}
            placeholder="Min qtl"
            aria-label="Minimum quantity in quintals"
            className="w-24 rounded-xl border border-slate-200 px-3 py-1.5 text-sm"
          />
        </div>
        <div className="flex flex-col">
          <span className="text-[10px] font-semibold uppercase text-slate-500">Min Price (₹)</span>
          <input
            type="number"
            min="0"
            value={minPrice}
            onChange={(e) => setMinPrice(e.target.value)}
            placeholder="Min ₹/qtl"
            aria-label="Minimum price per quintal"
            className="w-28 rounded-xl border border-slate-200 px-3 py-1.5 text-sm"
          />
        </div>
        <div className="flex flex-col">
          <span className="text-[10px] font-semibold uppercase text-slate-500">Max Price (₹)</span>
          <input
            type="number"
            min="0"
            value={maxPrice}
            onChange={(e) => setMaxPrice(e.target.value)}
            placeholder="Max ₹/qtl"
            aria-label="Maximum price per quintal"
            className="w-28 rounded-xl border border-slate-200 px-3 py-1.5 text-sm"
          />
        </div>
        <select
          aria-label="Sort listings"
          value={sortBy}
          onChange={(e) => setSortBy(e.target.value as any)}
          className="rounded-xl border border-slate-200 px-3 py-2 text-sm"
        >
          <option value="newest">Newest</option>
          <option value="price_asc">Lowest Price</option>
          <option value="price_desc">Highest Price</option>
          <option value="qty_desc">Highest Quantity</option>
        </select>
        <button
          type="submit"
          disabled={loading}
          className="rounded-xl bg-agri-600 px-4 py-2 text-sm font-semibold text-white hover:bg-agri-700 disabled:opacity-60"
        >
          {loading ? "Filtering..." : "Filter"}
        </button>
        {(search || categoryId || district || minQty || minPrice || maxPrice || sortBy !== "newest") && (
          <button
            type="button"
            onClick={resetFilters}
            className="rounded-xl border border-slate-200 px-3 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-50"
          >
            Reset
          </button>
        )}
      </form>

      {errorMsg && (
        <div className="mt-4 rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          {errorMsg}
        </div>
      )}

      {comparedItems.length > 0 && (
        <div className="mt-5 overflow-x-auto rounded-2xl border border-agri-200 bg-agri-50/70 p-4 shadow-sm">
          <div className="mb-2 flex items-center justify-between text-xs font-bold text-agri-900">
            <span>Compare Farmer Offers ({comparedItems.length}/3 selected)</span>
            <button
              type="button"
              onClick={() => setCompareIds([])}
              className="text-agri-700 hover:underline"
            >
              Clear comparison
            </button>
          </div>
          <table className="min-w-full text-left text-xs">
            <thead>
              <tr className="border-b border-agri-200 text-slate-600">
                <th className="py-1.5 pr-4">Crop / Variety</th>
                <th className="py-1.5 pr-4">Farmer</th>
                <th className="py-1.5 pr-4">District</th>
                <th className="py-1.5 pr-4">Grade</th>
                <th className="py-1.5 pr-4">Available Qty</th>
                <th className="py-1.5 pr-4">Asking Price</th>
                <th className="py-1.5">Ref. Mandi Modal</th>
              </tr>
            </thead>
            <tbody>
              {comparedItems.map((c) => (
                <tr key={c.id} className="border-b border-agri-100 last:border-0">
                  <td className="py-1.5 pr-4 font-semibold">{c.crop_name} ({c.variety || "Std"})</td>
                  <td className="py-1.5 pr-4">{c.farmer_name}</td>
                  <td className="py-1.5 pr-4">{c.district}</td>
                  <td className="py-1.5 pr-4">{c.quality_grade}</td>
                  <td className="py-1.5 pr-4">{c.available_quantity_quintals} qtl</td>
                  <td className="py-1.5 pr-4 font-bold text-agri-700">₹{c.expected_price_per_quintal}/qtl</td>
                  <td className="py-1.5">
                    {c.latest_mandi_modal_price ? `₹${c.latest_mandi_modal_price}/qtl` : "N/A"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Listings Grid */}
      {loading ? (
        <div className="mt-8 text-center text-sm text-slate-500">Loading marketplace listings...</div>
      ) : sortedListings.length === 0 ? (
        <div className="mt-8 rounded-2xl border border-slate-200 bg-white p-10 text-center text-sm text-slate-500">
          <p>No active listings matched your filters.</p>
          <button
            type="button"
            onClick={resetFilters}
            className="mt-3 rounded-xl border border-agri-300 bg-agri-50 px-4 py-1.5 text-xs font-semibold text-agri-800 hover:bg-agri-100"
          >
            Clear All Filters
          </button>
        </div>
      ) : (
        <div className="mt-6 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {sortedListings.map((item) => (
            <div
              key={item.id}
              className="flex flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm transition hover:border-agri-300 hover:shadow-md"
            >
              <Link to={`/marketplace/${item.id}`}>
                <img
                  src={resolveMediaUrl(item.primary_image_url)}
                  alt={item.crop_name || "Listing"}
                  className="h-48 w-full object-cover"
                />
              </Link>
              <div className="flex flex-1 flex-col p-5">
                <div className="flex flex-wrap items-center justify-between gap-1.5">
                  <div className="flex items-center gap-1.5">
                    <span className="rounded-full bg-agri-50 px-2.5 py-0.5 text-xs font-semibold text-agri-700">
                      {item.quality_grade}
                    </span>
                    {item.is_sample && (
                      <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-semibold text-amber-800">
                        Sample Demo Lot
                      </span>
                    )}
                  </div>
                  <span className="text-xs text-slate-500">
                    {item.district}, {item.state}
                  </span>
                </div>
                <Link to={`/marketplace/${item.id}`} className="mt-2 text-lg font-bold text-slate-900 hover:text-agri-700">
                  {item.crop_name} {item.variety ? `(${item.variety})` : ""}
                </Link>
                <div className="mt-1 flex items-center gap-1 text-xs text-slate-600">
                  <span>Farmer: {item.farmer_name}</span>
                  {item.farmer_verified && <BadgeCheck className="h-4 w-4 text-agri-600" />}
                </div>
                <div className="mt-3 grid grid-cols-2 gap-2 rounded-xl bg-slate-50 p-3 text-xs">
                  <div>
                    <div className="text-slate-500">Farmer Asking Price</div>
                    <div className="text-base font-bold text-agri-700">
                      ₹{item.expected_price_per_quintal.toLocaleString("en-IN")}/qtl
                    </div>
                  </div>
                  <div>
                    <div className="text-slate-500">Available Qty</div>
                    <div className="text-base font-bold text-slate-900">
                      {item.available_quantity_quintals} qtl
                    </div>
                  </div>
                </div>
                {item.latest_mandi_modal_price && (
                  <div className="mt-2 text-[11px] text-slate-500">
                    Ref. Govt. Mandi Modal: ₹{item.latest_mandi_modal_price.toLocaleString("en-IN")}/qtl
                    {item.latest_mandi_modal_date ? ` (${item.latest_mandi_modal_date})` : ""}
                  </div>
                )}
                <div className="mt-4 flex items-center justify-between gap-2 border-t border-slate-100 pt-3">
                  <label className="flex items-center gap-1.5 text-xs text-slate-600 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={compareIds.includes(item.id)}
                      onChange={() => toggleCompare(item.id)}
                    />
                    Compare
                  </label>
                  <Link
                    to={`/marketplace/${item.id}`}
                    className="rounded-xl bg-agri-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-agri-700"
                  >
                    View &amp; Offer
                  </Link>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
