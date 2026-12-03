import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Sprout } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useLanguage } from "../context/LanguageContext";
import { api, KARNATAKA_DISTRICTS } from "../services/api";

export const RegisterFarmerPage: React.FC = () => {
  const { setSession } = useAuth();
  const { t, setLang } = useLanguage();
  const navigate = useNavigate();

  const [form, setForm] = useState({
    full_name: "",
    mobile_number: "",
    email: "",
    password: "",
    state: "Karnataka",
    district: "Kolar",
    village: "",
    farm_location: "",
    farm_size_acres: "2.5",
    preferred_language: "en",
    primary_crops: "",
  });
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const res = await api.post("/auth/register/farmer", {
        ...form,
        farm_size_acres: parseFloat(form.farm_size_acres),
      });
      setSession(res.data.access_token, res.data.refresh_token, res.data.user);
      if (res.data.user?.preferred_language === "kn" || res.data.user?.preferred_language === "en") {
        setLang(res.data.user.preferred_language);
      }
      navigate("/dashboard/farmer");
    } catch (err: any) {
      setError(err.response?.data?.detail || "Registration failed. Check all fields.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-2xl px-4 py-10">
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
        <div className="flex items-center gap-2 text-agri-700">
          <Sprout className="h-6 w-6" />
          <span className="text-sm font-bold uppercase tracking-wider">Farmer Onboarding</span>
        </div>
        <h1 className="mt-2 text-2xl font-bold text-slate-900">{t("farmerRegTitle")}</h1>
        <p className="mt-1 text-sm text-slate-600">
          Register your farm to list produce, check government mandi rates, and connect with verified buyers.
        </p>

        {error && (
          <div className="mt-4 rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-700">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-6 grid gap-4 sm:grid-cols-2">
          <div className="sm:col-span-2">
            <label className="block text-sm font-medium text-slate-700">Full Name *</label>
            <input
              type="text"
              required
              value={form.full_name}
              onChange={(e) => setForm({ ...form, full_name: e.target.value })}
              className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700">Mobile Number *</label>
            <input
              type="tel"
              required
              minLength={10}
              value={form.mobile_number}
              onChange={(e) => setForm({ ...form, mobile_number: e.target.value })}
              placeholder="98XXXXXXXX"
              className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700">Email *</label>
            <input
              type="email"
              required
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
              className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700">Password (min 8 chars) *</label>
            <input
              type="password"
              required
              minLength={8}
              value={form.password}
              onChange={(e) => setForm({ ...form, password: e.target.value })}
              className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700">Preferred Language *</label>
            <select
              value={form.preferred_language}
              onChange={(e) => setForm({ ...form, preferred_language: e.target.value })}
              className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm"
            >
              <option value="en">English</option>
              <option value="kn">ಕನ್ನಡ (Kannada)</option>
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700">State *</label>
            <input
              type="text"
              required
              value={form.state}
              onChange={(e) => setForm({ ...form, state: e.target.value })}
              className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700">District *</label>
            <select
              value={form.district}
              onChange={(e) => setForm({ ...form, district: e.target.value })}
              className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm"
            >
              {KARNATAKA_DISTRICTS.map((d) => (
                <option key={d} value={d}>{d}</option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700">Village *</label>
            <input
              type="text"
              required
              value={form.village}
              onChange={(e) => setForm({ ...form, village: e.target.value })}
              className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700">Farm Size (Acres) *</label>
            <input
              type="number"
              step="0.1"
              min="0.1"
              required
              value={form.farm_size_acres}
              onChange={(e) => setForm({ ...form, farm_size_acres: e.target.value })}
              className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm"
            />
          </div>

          <div className="sm:col-span-2">
            <label className="block text-sm font-medium text-slate-700">Farm Location / Landmark *</label>
            <input
              type="text"
              required
              value={form.farm_location}
              onChange={(e) => setForm({ ...form, farm_location: e.target.value })}
              placeholder="e.g., Near NH-75 APMC Road, Mulbagal Taluk"
              className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm"
            />
          </div>

          <div className="sm:col-span-2">
            <label className="block text-sm font-medium text-slate-700">Primary Crops (Optional)</label>
            <input
              type="text"
              value={form.primary_crops}
              onChange={(e) => setForm({ ...form, primary_crops: e.target.value })}
              placeholder="Tomato, Ragi, Mango"
              className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm"
            />
          </div>

          <div className="sm:col-span-2">
            <button
              type="submit"
              disabled={submitting}
              className="w-full rounded-xl bg-agri-600 py-3 text-sm font-semibold text-white shadow-sm hover:bg-agri-700 disabled:opacity-60"
            >
              {submitting ? "Creating Farmer Account..." : "Register as Farmer"}
            </button>
          </div>
        </form>

        <p className="mt-4 text-center text-xs text-slate-600">
          Already registered?{" "}
          <Link to="/login" className="font-semibold text-agri-700 hover:underline">Sign In</Link>
        </p>
      </div>
    </div>
  );
};
