import React, { useEffect, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { Bell, Globe, LogOut, Menu, Sprout, User as UserIcon, X } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useLanguage } from "../context/LanguageContext";
import { api } from "../services/api";

export const Navbar: React.FC = () => {
  const { user, logout } = useAuth();
  const { lang, setLang, t } = useLanguage();
  const location = useLocation();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);

  useEffect(() => {
    if (!user) {
      setUnreadCount(0);
      return;
    }
    api
      .get("/engagement/notifications")
      .then((res) => {
        const unread = (res.data || []).filter((n: any) => !n.is_read).length;
        setUnreadCount(unread);
      })
      .catch(() => {});
  }, [user, location.pathname]);

  const dashboardPath =
    user?.role === "farmer"
      ? "/dashboard/farmer"
      : user?.role === "buyer"
      ? "/dashboard/buyer"
      : user?.role === "admin"
      ? "/dashboard/admin"
      : "/login";

  const navLinks = [
    { to: "/", label: t("navHome") },
    { to: "/catalogue", label: t("navCatalogue") },
    { to: "/market-prices", label: t("navMarketPrices") },
    { to: "/predictions", label: t("navPredictions") },
    { to: "/advisor", label: t("navAdvisor") },
    { to: "/warehouses", label: t("navWarehouses") },
    { to: "/marketplace", label: t("navMarketplace") },
    { to: "/group-selling", label: t("navGroupSelling") },
  ];

  const handleLogout = () => {
    logout();
    navigate("/");
  };

  return (
    <header className="sticky top-0 z-40 border-b border-agri-100 bg-white/95 backdrop-blur">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-6">
        <Link to="/" className="flex items-center gap-2.5">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-agri-600 text-white shadow-sm">
            <Sprout className="h-6 w-6" />
          </div>
          <div>
            <div className="text-base font-bold leading-tight text-agri-900">{t("brandName")}</div>
            <div className="hidden text-[11px] font-medium text-agri-700 sm:block">
              Karnataka APMC &amp; Direct Market Linkage
            </div>
          </div>
        </Link>

        <nav className="hidden items-center gap-1 lg:flex">
          {navLinks.map((item) => {
            const active = location.pathname === item.to;
            return (
              <Link
                key={item.to}
                to={item.to}
                className={`rounded-lg px-3 py-2 text-sm font-medium transition ${
                  active
                    ? "bg-agri-50 text-agri-700"
                    : "text-slate-600 hover:bg-slate-50 hover:text-agri-700"
                }`}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setLang(lang === "en" ? "kn" : "en")}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:border-agri-300 hover:bg-agri-50"
            title="Switch Language (English / Kannada)"
          >
            <Globe className="h-3.5 w-3.5 text-agri-600" />
            <span>{lang === "en" ? "ಕನ್ನಡ" : "EN"}</span>
          </button>

          {user ? (
            <>
              <Link
                to={dashboardPath}
                className="relative inline-flex items-center gap-1.5 rounded-lg bg-agri-600 px-3 py-1.5 text-sm font-semibold text-white shadow-sm hover:bg-agri-700"
              >
                <UserIcon className="h-4 w-4" />
                <span className="hidden sm:inline">{t("navDashboard")}</span>
                {unreadCount > 0 && (
                  <span className="inline-flex h-5 min-w-[20px] items-center justify-center rounded-full bg-amber-400 px-1 text-[11px] font-bold text-slate-900">
                    {unreadCount}
                  </span>
                )}
              </Link>
              <button
                type="button"
                onClick={handleLogout}
                className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1.5 text-sm font-medium text-slate-600 hover:bg-red-50 hover:text-red-700"
                title={t("navLogout")}
              >
                <LogOut className="h-4 w-4" />
              </button>
            </>
          ) : (
            <div className="hidden items-center gap-2 sm:flex">
              <Link
                to="/login"
                className="rounded-lg border border-agri-200 px-3 py-1.5 text-sm font-semibold text-agri-700 hover:bg-agri-50"
              >
                {t("navLogin")}
              </Link>
              <Link
                to="/register/farmer"
                className="rounded-lg bg-agri-600 px-3 py-1.5 text-sm font-semibold text-white shadow-sm hover:bg-agri-700"
              >
                {t("navRegister")}
              </Link>
            </div>
          )}

          <button
            type="button"
            onClick={() => setMobileOpen((v) => !v)}
            className="inline-flex rounded-lg p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
            aria-label="Toggle navigation menu"
          >
            {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
      </div>

      {mobileOpen && (
        <div className="border-t border-slate-100 bg-white px-4 py-3 lg:hidden">
          <div className="flex flex-col gap-1">
            {navLinks.map((item) => (
              <Link
                key={item.to}
                to={item.to}
                onClick={() => setMobileOpen(false)}
                className={`rounded-lg px-3 py-2 text-sm font-medium ${
                  location.pathname === item.to
                    ? "bg-agri-50 text-agri-700"
                    : "text-slate-700 hover:bg-slate-50"
                }`}
              >
                {item.label}
              </Link>
            ))}
            {!user && (
              <div className="mt-2 flex gap-2 border-t border-slate-100 pt-2">
                <Link
                  to="/login"
                  onClick={() => setMobileOpen(false)}
                  className="flex-1 rounded-lg border border-agri-200 py-2 text-center text-sm font-semibold text-agri-700"
                >
                  {t("navLogin")}
                </Link>
                <Link
                  to="/register/farmer"
                  onClick={() => setMobileOpen(false)}
                  className="flex-1 rounded-lg bg-agri-600 py-2 text-center text-sm font-semibold text-white"
                >
                  {t("navRegister")}
                </Link>
              </div>
            )}
          </div>
        </div>
      )}
    </header>
  );
};
