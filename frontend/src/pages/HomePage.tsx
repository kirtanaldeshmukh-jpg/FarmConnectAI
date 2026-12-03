import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  BarChart3,
  CheckCircle2,
  MapPin,
  PhoneCall,
  ShieldCheck,
  ShoppingBag,
  Sprout,
  TrendingUp,
  Truck,
} from "lucide-react";
import { FreshnessBadge } from "../components/FreshnessBadge";
import { useLanguage } from "../context/LanguageContext";
import { api, resolveMediaUrl } from "../services/api";
import { CropCategory, CropListing, MarketPrice } from "../types";

export const HomePage: React.FC = () => {
  const { t, lang } = useLanguage();
  const [categories, setCategories] = useState<CropCategory[]>([]);
  const [prices, setPrices] = useState<MarketPrice[]>([]);
  const [lastSyncAt, setLastSyncAt] = useState<string | null>(null);
  const [listings, setListings] = useState<CropListing[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.allSettled([
      api.get<CropCategory[]>("/catalogue/categories"),
      api.get("/markets/prices", { params: { limit: 6 } }),
      api.get<CropListing[]>("/marketplace/listings"),
    ]).then(([catRes, priceRes, listRes]) => {
      if (catRes.status === "fulfilled") setCategories(catRes.value.data);
      if (priceRes.status === "fulfilled") {
        setPrices(priceRes.value.data.records || []);
        setLastSyncAt(priceRes.value.data.last_successful_sync_at || null);
      }
      if (listRes.status === "fulfilled") setListings(listRes.value.data.slice(0, 4));
      setLoading(false);
    });
  }, []);

  return (
    <div>
      {/* Hero Section */}
      <section className="relative overflow-hidden bg-gradient-to-br from-agri-900 via-agri-800 to-emerald-700 text-white">
        <div className="mx-auto grid max-w-7xl gap-10 px-4 py-16 sm:px-6 lg:grid-cols-2 lg:items-center lg:py-20">
          <div>
            <span className="inline-flex items-center gap-2 rounded-full bg-white/15 px-3.5 py-1 text-xs font-semibold tracking-wide text-agri-100">
              <Sprout className="h-3.5 w-3.5" /> Karnataka APMC Focus • INR / Quintal
            </span>
            <h1 className="mt-4 text-3xl font-bold leading-tight sm:text-4xl lg:text-5xl">
              {t("heroTitle")}
            </h1>
            <p className="mt-4 text-base leading-relaxed text-agri-100 sm:text-lg">
              {t("heroSubtitle")}
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link
                to="/register/farmer"
                className="inline-flex items-center gap-2 rounded-xl bg-white px-5 py-3 text-sm font-bold text-agri-900 shadow-md transition hover:bg-agri-50"
              >
                <Sprout className="h-4 w-4 text-agri-600" />
                {t("farmerEntry")}
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                to="/register/buyer"
                className="inline-flex items-center gap-2 rounded-xl border border-white/30 bg-white/10 px-5 py-3 text-sm font-bold text-white backdrop-blur transition hover:bg-white/20"
              >
                <ShoppingBag className="h-4 w-4" />
                {t("buyerEntry")}
              </Link>
              <Link
                to="/market-prices"
                className="inline-flex items-center gap-2 rounded-xl border border-amber-300/40 bg-amber-400/20 px-4 py-3 text-sm font-semibold text-amber-100 hover:bg-amber-400/30"
              >
                <TrendingUp className="h-4 w-4" />
                {t("explorePrices")}
              </Link>
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            {[
              {
                icon: BarChart3,
                title: "Official Mandi Prices",
                desc: "AGMARKNET & data.gov.in integration with arrival dates and min/max/modal rates.",
              },
              {
                icon: TrendingUp,
                title: "Time-Validated ML Forecasts",
                desc: "Linear, Random Forest & XGBoost models trained on chronological price history.",
              },
              {
                icon: Truck,
                title: "Net Revenue Advisor",
                desc: "Recommends APMC markets after deducting transport and handling costs.",
              },
              {
                icon: ShieldCheck,
                title: "Direct Farmer-Buyer Trade",
                desc: "Publish produce, negotiate offers transparently, and generate QR traceability.",
              },
            ].map((card) => (
              <div
                key={card.title}
                className="rounded-2xl border border-white/15 bg-white/10 p-5 backdrop-blur-sm"
              >
                <card.icon className="h-6 w-6 text-agri-300" />
                <h3 className="mt-3 text-base font-semibold text-white">{card.title}</h3>
                <p className="mt-1 text-xs leading-relaxed text-agri-100">{card.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Crop Categories */}
      <section className="mx-auto max-w-7xl px-4 py-12 sm:px-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 className="text-2xl font-bold text-slate-900">{t("categoriesTitle")}</h2>
            <p className="mt-1 text-sm text-slate-600">
              Browse verified Indian agricultural commodities with individual photographs and market metrics.
            </p>
          </div>
          <Link
            to="/catalogue"
            className="inline-flex items-center gap-1.5 text-sm font-semibold text-agri-700 hover:text-agri-800"
          >
            {t("exploreCatalogue")} <ArrowRight className="h-4 w-4" />
          </Link>
        </div>

        <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {categories.map((cat) => (
            <Link
              key={cat.id}
              to={`/catalogue?category=${cat.slug}`}
              className="group rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:border-agri-300 hover:shadow-md"
            >
              <div className="flex items-center justify-between">
                <h3 className="text-base font-bold text-slate-900 group-hover:text-agri-700">
                  {lang === "kn" && cat.name_kn ? cat.name_kn : cat.name}
                </h3>
                <span className="rounded-full bg-agri-50 px-2.5 py-1 text-xs font-semibold text-agri-700">
                  {cat.crop_count} crops
                </span>
              </div>
              <p className="mt-2 line-clamp-2 text-xs text-slate-600">{cat.description}</p>
            </Link>
          ))}
        </div>
      </section>

      {/* Latest Government Market Prices */}
      <section className="bg-agri-50/70 py-12">
        <div className="mx-auto max-w-7xl px-4 sm:px-6">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <div>
              <h2 className="text-2xl font-bold text-slate-900">{t("latestPricesTitle")}</h2>
              <p className="mt-1 text-xs font-medium text-amber-800">{t("priceDisclaimer")}</p>
              {lastSyncAt && (
                <p className="mt-1 text-xs text-slate-600">
                  Last successful sync: {new Date(lastSyncAt).toLocaleString("en-IN", { timeZone: "Asia/Kolkata" })} IST
                </p>
              )}
            </div>
            <Link
              to="/market-prices"
              className="inline-flex items-center gap-1.5 rounded-lg bg-agri-600 px-4 py-2 text-sm font-semibold text-white hover:bg-agri-700"
            >
              View All Mandis <ArrowRight className="h-4 w-4" />
            </Link>
          </div>

          {loading ? (
            <div className="mt-6 rounded-xl bg-white p-6 text-sm text-slate-500">{t("loading")}</div>
          ) : prices.length === 0 ? (
            <div className="mt-6 rounded-xl border border-amber-200 bg-amber-50 p-6 text-sm text-amber-900">
              Government mandi price records are currently unavailable in local storage. Configure{" "}
              <code className="font-mono">DATA_GOV_API_KEY</code> or import official AGMARKNET CSV data via the Admin Dashboard.
            </div>
          ) : (
            <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {prices.map((p) => (
                <div key={p.id} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                  <div className="flex items-start justify-between">
                    <div>
                      <span className="text-xs font-semibold uppercase text-agri-700">
                        {p.district}, {p.state}
                      </span>
                      <h3 className="text-lg font-bold text-slate-900">{p.commodity_name}</h3>
                      <div className="text-xs text-slate-500">
                        {p.market_name} • {p.variety || "Standard"}
                      </div>
                    </div>
                    <div className="text-right space-y-1">
                      <span className="inline-block rounded-lg bg-slate-100 px-2 py-1 text-[11px] font-medium text-slate-700">
                        {p.arrival_date}
                      </span>
                      <div>
                        <FreshnessBadge
                          status={p.freshness_status}
                          label={p.freshness_label}
                          arrivalDate={p.arrival_date}
                          ageDays={p.price_age_days}
                        />
                      </div>
                    </div>
                  </div>
                  <div className="mt-4 grid grid-cols-3 gap-2 rounded-xl bg-slate-50 p-3 text-center">
                    <div>
                      <div className="text-[11px] text-slate-500">Min</div>
                      <div className="text-sm font-semibold text-slate-800">₹{p.min_price}</div>
                    </div>
                    <div>
                      <div className="text-[11px] text-agri-700">Modal</div>
                      <div className="text-base font-bold text-agri-700">₹{p.modal_price}</div>
                    </div>
                    <div>
                      <div className="text-[11px] text-slate-500">Max</div>
                      <div className="text-sm font-semibold text-slate-800">₹{p.max_price}</div>
                    </div>
                  </div>
                  <div className="mt-2 text-[11px] text-slate-500">
                    Unit: {p.price_unit} • Source: {p.source_name}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </section>

      {/* Price Prediction Highlight + Marketplace Preview */}
      <section className="mx-auto max-w-7xl px-4 py-12 sm:px-6">
        <div className="rounded-2xl border border-agri-200 bg-gradient-to-r from-agri-50 to-emerald-50 p-6 sm:p-8">
          <div className="flex flex-col justify-between gap-6 lg:flex-row lg:items-center">
            <div className="max-w-2xl">
              <span className="text-xs font-bold uppercase tracking-wider text-agri-700">
                Machine Learning Forecasting
              </span>
              <h2 className="mt-1 text-2xl font-bold text-slate-900">
                Compare 7-Day &amp; 30-Day Crop Price Forecasts Before You Harvest
              </h2>
              <p className="mt-2 text-sm text-slate-600">
                Our ML module evaluates Linear Regression, Random Forest, and XGBoost on time-ordered
                mandi records with MAE, RMSE, and sMAPE validation metrics—preventing data leakage.
              </p>
            </div>
            <div className="flex flex-wrap gap-3">
              <Link
                to="/predictions"
                className="rounded-xl bg-agri-600 px-5 py-3 text-sm font-semibold text-white shadow-sm hover:bg-agri-700"
              >
                Open Price Forecast
              </Link>
              <Link
                to="/advisor"
                className="rounded-xl border border-agri-300 bg-white px-5 py-3 text-sm font-semibold text-agri-800 hover:bg-agri-50"
              >
                Calculate Net Revenue
              </Link>
            </div>
          </div>
        </div>

        <div className="mt-12">
          <div className="flex items-center justify-between">
            <h2 className="text-2xl font-bold text-slate-900">{t("activeListingsTitle")}</h2>
            <Link to="/marketplace" className="text-sm font-semibold text-agri-700 hover:underline">
              Browse All Listings →
            </Link>
          </div>
          {listings.length === 0 ? (
            <p className="mt-4 text-sm text-slate-500">No active farmer listings posted yet.</p>
          ) : (
            <div className="mt-6 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
              {listings.map((item) => (
                <Link
                  key={item.id}
                  to={`/marketplace/${item.id}`}
                  className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm transition hover:border-agri-300 hover:shadow-md"
                >
                  <img
                    src={resolveMediaUrl(item.primary_image_url)}
                    alt={item.crop_name || "Crop"}
                    className="h-44 w-full object-cover"
                  />
                  <div className="p-4">
                    <div className="flex items-center justify-between">
                      <span className="rounded bg-agri-50 px-2 py-0.5 text-[11px] font-semibold text-agri-700">
                        {item.quality_grade}
                      </span>
                      <span className="text-xs text-slate-500">{item.district}</span>
                    </div>
                    <h3 className="mt-2 text-base font-bold text-slate-900">{item.crop_name}</h3>
                    <p className="text-xs text-slate-500">
                      Farmer: {item.farmer_name} • {item.available_quantity_quintals} qtl available
                    </p>
                    <div className="mt-3 text-base font-bold text-agri-700">
                      ₹{item.expected_price_per_quintal.toLocaleString("en-IN")}{" "}
                      <span className="text-xs font-normal text-slate-500">/ quintal</span>
                    </div>
                  </div>
                </Link>
              ))}
            </div>
          )}
        </div>
      </section>

      {/* How It Works & Benefits */}
      <section className="border-t border-slate-200 bg-white py-12">
        <div className="mx-auto grid max-w-7xl gap-10 px-4 sm:px-6 lg:grid-cols-2">
          <div>
            <h2 className="text-2xl font-bold text-slate-900">{t("howItWorksTitle")}</h2>
            <div className="mt-5 space-y-4">
              {[
                "1. Sync & inspect government-reported APMC mandi prices across Karnataka.",
                "2. Check ML price forecasts and weather advisories to choose harvest timing.",
                "3. Use the Market Advisor to compare net revenue after transport expenses.",
                "4. Publish crop produce with QR traceability or join a Group Selling pool.",
                "5. Negotiate directly with verified buyers and track orders end-to-end.",
              ].map((step) => (
                <div key={step} className="flex items-start gap-3 rounded-xl bg-slate-50 p-3.5">
                  <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-agri-600" />
                  <span className="text-sm text-slate-700">{step}</span>
                </div>
              ))}
            </div>
          </div>

          <div>
            <h2 className="text-2xl font-bold text-slate-900">{t("benefitsTitle")}</h2>
            <div className="mt-5 grid gap-4 sm:grid-cols-2">
              {[
                "Transparent price discovery separating official mandi rates from farmer quotes.",
                "Reduced intermediary dependence through direct farmer-buyer negotiation.",
                "Transport-aware market selection preventing misleading high-price traps.",
                "Kannada & English bilingual interface built for accessibility.",
              ].map((b) => (
                <div key={b} className="rounded-xl border border-agri-100 bg-agri-50/50 p-4 text-sm text-slate-700">
                  {b}
                </div>
              ))}
            </div>
            <div className="mt-6 rounded-2xl border border-slate-200 bg-slate-50 p-5">
              <div className="flex items-center gap-2 font-bold text-slate-900">
                <PhoneCall className="h-5 w-5 text-agri-600" />
                <span>{t("contactTitle")}</span>
              </div>
              <p className="mt-2 text-xs text-slate-600">
                Need help registering a farm listing, importing APMC CSV data, or interpreting forecasts?
                Contact Kisan Call Centre (1800-180-1551) or reach the platform admin desk at{" "}
                <span className="font-medium text-agri-700">support@krishisetu-project.local</span>.
              </p>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
};
