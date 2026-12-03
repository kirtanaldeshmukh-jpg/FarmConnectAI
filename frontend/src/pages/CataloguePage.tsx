import React, { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Search, SlidersHorizontal } from "lucide-react";
import { FreshnessBadge } from "../components/FreshnessBadge";
import { useLanguage } from "../context/LanguageContext";
import { api, resolveMediaUrl } from "../services/api";
import { Crop, CropCategory } from "../types";

export const CataloguePage: React.FC = () => {
  const { lang, t } = useLanguage();
  const [searchParams, setSearchParams] = useSearchParams();
  const [categories, setCategories] = useState<CropCategory[]>([]);
  const [crops, setCrops] = useState<Crop[]>([]);
  const [loading, setLoading] = useState(true);

  const [search, setSearch] = useState(searchParams.get("search") || "");
  const [categorySlug, setCategorySlug] = useState(searchParams.get("category") || "");
  const [sort, setSort] = useState<"name_asc" | "name_desc" | "newest">("name_asc");

  useEffect(() => {
    api.get<CropCategory[]>("/catalogue/categories").then((res) => setCategories(res.data));
  }, []);

  useEffect(() => {
    setLoading(true);
    const params: Record<string, string> = { sort };
    if (search.trim()) params.search = search.trim();
    if (categorySlug) params.category_slug = categorySlug;

    api
      .get<Crop[]>("/catalogue/crops", { params })
      .then((res) => setCrops(res.data))
      .finally(() => setLoading(false));
  }, [search, categorySlug, sort]);

  const handleCategorySelect = (slug: string) => {
    setCategorySlug(slug);
    if (slug) setSearchParams({ category: slug });
    else setSearchParams({});
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <h1 className="text-3xl font-bold text-slate-900">{t("navCatalogue")}</h1>
          <p className="mt-1 text-sm text-slate-600">
            Database-driven Indian agricultural product directory with individual photographs, varieties,
            season details, and latest government mandi reference prices.
          </p>
        </div>
        <div className="text-xs font-semibold text-agri-700">
          Showing {crops.length} agricultural commodities
        </div>
      </div>

      {/* Filters Bar */}
      <div className="mt-6 flex flex-col gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm md:flex-row md:items-center">
        <div className="relative flex-1">
          <Search className="absolute left-3.5 top-3 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder={t("searchPlaceholder")}
            className="w-full rounded-xl border border-slate-200 py-2 pl-10 pr-4 text-sm focus:border-agri-500 focus:outline-none"
          />
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <SlidersHorizontal className="h-4 w-4 text-slate-500" />
          <select
            value={categorySlug}
            onChange={(e) => handleCategorySelect(e.target.value)}
            className="rounded-xl border border-slate-200 px-3 py-2 text-sm"
          >
            <option value="">All Categories</option>
            {categories.map((c) => (
              <option key={c.id} value={c.slug}>
                {lang === "kn" && c.name_kn ? c.name_kn : c.name} ({c.crop_count})
              </option>
            ))}
          </select>

          <select
            value={sort}
            onChange={(e) => setSort(e.target.value as any)}
            className="rounded-xl border border-slate-200 px-3 py-2 text-sm"
          >
            <option value="name_asc">Alphabetical (A → Z)</option>
            <option value="name_desc">Alphabetical (Z → A)</option>
            <option value="newest">Recently Added</option>
          </select>
        </div>
      </div>

      {/* Category Pills */}
      <div className="mt-4 flex flex-wrap gap-2">
        <button
          type="button"
          onClick={() => handleCategorySelect("")}
          className={`rounded-full px-3.5 py-1.5 text-xs font-semibold transition ${
            categorySlug === ""
              ? "bg-agri-600 text-white"
              : "border border-slate-200 bg-white text-slate-700 hover:bg-agri-50"
          }`}
        >
          All
        </button>
        {categories.map((c) => (
          <button
            key={c.id}
            type="button"
            onClick={() => handleCategorySelect(c.slug)}
            className={`rounded-full px-3.5 py-1.5 text-xs font-semibold transition ${
              categorySlug === c.slug
                ? "bg-agri-600 text-white"
                : "border border-slate-200 bg-white text-slate-700 hover:bg-agri-50"
            }`}
          >
            {lang === "kn" && c.name_kn ? c.name_kn : c.name}
          </button>
        ))}
      </div>

      {/* Grid */}
      {loading ? (
        <div className="mt-8 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-72 animate-pulse rounded-2xl bg-slate-200" />
          ))}
        </div>
      ) : crops.length === 0 ? (
        <div className="mt-8 rounded-2xl border border-slate-200 bg-white p-10 text-center text-sm text-slate-500">
          {t("noData")}
        </div>
      ) : (
        <div className="mt-6 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {crops.map((crop) => (
            <Link
              key={crop.id}
              to={`/catalogue/${crop.id}`}
              className="group flex flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm transition hover:border-agri-300 hover:shadow-md"
            >
              <div className="relative h-48 w-full overflow-hidden bg-agri-50">
                <img
                  src={resolveMediaUrl(crop.primary_image_url)}
                  alt={crop.name}
                  loading="lazy"
                  className="h-full w-full object-cover transition duration-300 group-hover:scale-105"
                />
                <span className="absolute left-3 top-3 rounded-lg bg-white/90 px-2.5 py-1 text-[11px] font-semibold text-agri-800 shadow-sm">
                  {crop.category_name}
                </span>
              </div>
              <div className="flex flex-1 flex-col p-4">
                <h3 className="text-base font-bold text-slate-900">
                  {lang === "kn" && crop.name_kn ? `${crop.name_kn} (${crop.name})` : crop.name}
                </h3>
                {crop.variety && (
                  <p className="mt-0.5 text-xs font-medium text-slate-500">Variety: {crop.variety}</p>
                )}
                <p className="mt-2 line-clamp-2 flex-1 text-xs text-slate-600">{crop.description}</p>
                <div className="mt-3 border-t border-slate-100 pt-3 text-xs space-y-1">
                  {crop.latest_market_price ? (
                    <>
                      <div className="flex items-center justify-between">
                        <span className="text-slate-500">{crop.latest_market_price.market_name}</span>
                        <span className="font-bold text-agri-700">
                          ₹{crop.latest_market_price.modal_price}/qtl
                        </span>
                      </div>
                      <div className="flex items-center justify-between text-[10px] text-slate-400">
                        <span>{crop.latest_market_price.arrival_date}</span>
                        <FreshnessBadge
                          status={crop.latest_market_price.freshness_status}
                          label={crop.latest_market_price.freshness_label}
                          arrivalDate={crop.latest_market_price.arrival_date}
                          ageDays={crop.latest_market_price.price_age_days}
                        />
                      </div>
                    </>
                  ) : (
                    <div className="flex items-center justify-between">
                      <span className="text-slate-400">Unit: {crop.standard_unit}</span>
                      <FreshnessBadge status="no_data" label="No data available" />
                    </div>
                  )}
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
};
