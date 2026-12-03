import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { KeyRound, Sprout } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useLanguage } from "../context/LanguageContext";
import { api } from "../services/api";

export const LoginPage: React.FC = () => {
  const { setSession } = useAuth();
  const { t, setLang } = useLanguage();
  const navigate = useNavigate();

  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const doLogin = async (idValue: string, pwValue: string) => {
    setError(null);
    setSubmitting(true);
    try {
      const res = await api.post("/auth/login", {
        identifier: idValue,
        password: pwValue,
      });
      const { access_token, refresh_token, user } = res.data;
      setSession(access_token, refresh_token, user);
      if (user.preferred_language === "kn" || user.preferred_language === "en") {
        setLang(user.preferred_language);
      }
      if (user.role === "farmer") navigate("/dashboard/farmer");
      else if (user.role === "buyer") navigate("/dashboard/buyer");
      else navigate("/dashboard/admin");
    } catch (err: any) {
      setError(err.response?.data?.detail || "Login failed. Please verify your credentials.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    doLogin(identifier, password);
  };

  return (
    <div className="mx-auto max-w-md px-4 py-12">
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
        <div className="flex items-center gap-2 text-agri-700">
          <Sprout className="h-6 w-6" />
          <span className="text-sm font-bold uppercase tracking-wider">KrishiSetu Access</span>
        </div>
        <h1 className="mt-2 text-2xl font-bold text-slate-900">{t("loginTitle")}</h1>
        <p className="mt-1 text-sm text-slate-600">
          Sign in with your registered email or mobile number.
        </p>

        {error && (
          <div className="mt-4 rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-700">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <div>
            <label className="block text-sm font-medium text-slate-700">Email or Mobile Number</label>
            <input
              type="text"
              required
              value={identifier}
              onChange={(e) => setIdentifier(e.target.value)}
              placeholder="farmer@krishisetu.in or 9876543210"
              className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-agri-500 focus:outline-none focus:ring-2 focus:ring-agri-200"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700">Password</label>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter password"
              className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-agri-500 focus:outline-none focus:ring-2 focus:ring-agri-200"
            />
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="flex w-full items-center justify-center gap-2 rounded-xl bg-agri-600 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-agri-700 disabled:opacity-60"
          >
            <KeyRound className="h-4 w-4" />
            {submitting ? "Signing in..." : "Sign In"}
          </button>
        </form>

        {/* Demo Account Quick-Fill for Project Demonstration */}
        <div className="mt-6 rounded-xl border border-agri-100 bg-agri-50/70 p-4">
          <div className="text-xs font-bold uppercase tracking-wider text-agri-800">
            Demo Accounts (Project Evaluation)
          </div>
          <div className="mt-2.5 grid grid-cols-3 gap-2">
            {[
              { label: "Farmer", email: "ramesh.farmer@krishisetu.in", pw: "Farmer@1234" },
              { label: "Buyer", email: "ananya.buyer@krishisetu.in", pw: "Buyer@1234" },
              { label: "Admin", email: "admin@krishisetu.in", pw: "Admin@1234" },
            ].map((demo) => (
              <button
                key={demo.label}
                type="button"
                onClick={() => {
                  setIdentifier(demo.email);
                  setPassword(demo.pw);
                }}
                className="rounded-lg border border-agri-200 bg-white px-2 py-1.5 text-xs font-semibold text-agri-800 hover:bg-agri-100"
              >
                {demo.label}
              </button>
            ))}
          </div>
        </div>

        <div className="mt-6 flex flex-col gap-2 border-t border-slate-100 pt-4 text-center text-xs text-slate-600">
          <div>
            New Farmer?{" "}
            <Link to="/register/farmer" className="font-semibold text-agri-700 hover:underline">
              Create Farmer Account
            </Link>
          </div>
          <div>
            New Buyer / Wholesaler?{" "}
            <Link to="/register/buyer" className="font-semibold text-agri-700 hover:underline">
              Create Buyer Account
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
};
