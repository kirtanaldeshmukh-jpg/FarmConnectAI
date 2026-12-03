import React, { useEffect, useState } from "react";
import { Users, PlusCircle } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { api, KARNATAKA_DISTRICTS } from "../services/api";
import { Crop, GroupSellingPool } from "../types";

export const GroupSellingPage: React.FC = () => {
  const { user } = useAuth();
  const [pools, setPools] = useState<GroupSellingPool[]>([]);
  const [crops, setCrops] = useState<Crop[]>([]);
  const [loading, setLoading] = useState(true);
  const [joinQty, setJoinQty] = useState<Record<number, string>>({});
  const [msg, setMsg] = useState<string | null>(null);

  const [form, setForm] = useState({
    crop_id: 0,
    title: "",
    district: "Kolar",
    target_quantity_quintals: "100",
    initial_contribution_quintals: "25",
    asking_price_per_quintal: "2400",
    description: "",
  });

  const loadData = () => {
    setLoading(true);
    Promise.all([
      api.get<GroupSellingPool[]>("/engagement/group-selling"),
      api.get<Crop[]>("/catalogue/crops"),
    ])
      .then(([gRes, cRes]) => {
        setPools(gRes.data);
        setCrops(cRes.data);
        if (cRes.data.length > 0 && form.crop_id === 0) {
          setForm((prev) => ({ ...prev, crop_id: cRes.data[0].id }));
        }
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleCreatePool = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    await api.post("/engagement/group-selling", {
      ...form,
      target_quantity_quintals: parseFloat(form.target_quantity_quintals),
      initial_contribution_quintals: parseFloat(form.initial_contribution_quintals),
      asking_price_per_quintal: parseFloat(form.asking_price_per_quintal),
    });
    setForm((prev) => ({ ...prev, title: "", description: "" }));
    setMsg("Group selling pool created!");
    loadData();
  };

  const handleJoinPool = async (poolId: number) => {
    const qty = parseFloat(joinQty[poolId] || "10");
    if (!qty || qty <= 0) return;
    await api.post(`/engagement/group-selling/${poolId}/join`, {
      contributed_quantity_quintals: qty,
      notes: "Joined via farmer group pool",
    });
    setMsg("Joined group selling pool successfully!");
    loadData();
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      <div className="flex items-center gap-2 text-agri-700">
        <Users className="h-6 w-6" />
        <span className="text-xs font-bold uppercase tracking-wider">Collective Marketing</span>
      </div>
      <h1 className="mt-1 text-3xl font-bold text-slate-900">Farmer Group Selling Pools</h1>
      <p className="mt-1 text-sm text-slate-600">
        Smallholder farmers combine harvest quantities of the same crop to negotiate bulk rates and
        reduce per-quintal logistics expenses.
      </p>

      {msg && (
        <div className="mt-4 rounded-xl bg-agri-50 p-3 text-sm font-medium text-agri-800">{msg}</div>
      )}

      {user?.role === "farmer" && (
        <form
          onSubmit={handleCreatePool}
          className="mt-6 grid gap-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:grid-cols-3"
        >
          <div className="sm:col-span-3 flex items-center gap-2 font-bold text-slate-900">
            <PlusCircle className="h-4 w-4 text-agri-600" /> Start a New Group Selling Pool
          </div>
          <input
            type="text"
            required
            placeholder="Pool Title (e.g., Kolar Kharif Tomato Bulk Lot)"
            value={form.title}
            onChange={(e) => setForm({ ...form, title: e.target.value })}
            className="rounded-xl border border-slate-200 px-3 py-2 text-sm sm:col-span-2"
          />
          <select
            value={form.crop_id}
            onChange={(e) => setForm({ ...form, crop_id: Number(e.target.value) })}
            className="rounded-xl border border-slate-200 px-3 py-2 text-sm"
          >
            {crops.map((c) => (
              <option key={c.id} value={c.id}>{c.name}</option>
            ))}
          </select>
          <select
            value={form.district}
            onChange={(e) => setForm({ ...form, district: e.target.value })}
            className="rounded-xl border border-slate-200 px-3 py-2 text-sm"
          >
            {KARNATAKA_DISTRICTS.map((d) => (
              <option key={d} value={d}>{d}</option>
            ))}
          </select>
          <input
            type="number"
            required
            placeholder="Target Total (qtl)"
            value={form.target_quantity_quintals}
            onChange={(e) => setForm({ ...form, target_quantity_quintals: e.target.value })}
            className="rounded-xl border border-slate-200 px-3 py-2 text-sm"
          />
          <input
            type="number"
            required
            placeholder="Your Contribution (qtl)"
            value={form.initial_contribution_quintals}
            onChange={(e) => setForm({ ...form, initial_contribution_quintals: e.target.value })}
            className="rounded-xl border border-slate-200 px-3 py-2 text-sm"
          />
          <input
            type="number"
            required
            placeholder="Asking Price (₹/qtl)"
            value={form.asking_price_per_quintal}
            onChange={(e) => setForm({ ...form, asking_price_per_quintal: e.target.value })}
            className="rounded-xl border border-slate-200 px-3 py-2 text-sm"
          />
          <input
            type="text"
            placeholder="Description / quality details"
            value={form.description}
            onChange={(e) => setForm({ ...form, description: e.target.value })}
            className="rounded-xl border border-slate-200 px-3 py-2 text-sm sm:col-span-2"
          />
          <button
            type="submit"
            className="rounded-xl bg-agri-600 px-4 py-2 text-sm font-semibold text-white hover:bg-agri-700"
          >
            Create Group Pool
          </button>
        </form>
      )}

      {loading ? (
        <div className="mt-8 text-sm text-slate-500">Loading group selling pools...</div>
      ) : pools.length === 0 ? (
        <div className="mt-8 rounded-2xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
          No active group selling pools yet.
        </div>
      ) : (
        <div className="mt-6 grid gap-5 md:grid-cols-2">
          {pools.map((pool) => {
            const pct = Math.min(
              100,
              Math.round((pool.current_quantity_quintals / pool.target_quantity_quintals) * 100)
            );
            return (
              <div key={pool.id} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                <div className="flex items-start justify-between">
                  <div>
                    <span className="text-xs font-semibold uppercase text-agri-700">
                      {pool.crop_name} • {pool.district}
                    </span>
                    <h3 className="text-lg font-bold text-slate-900">{pool.title}</h3>
                    <p className="text-xs text-slate-500">
                      Lead Farmer: {pool.creator_name} • {pool.members.length} members
                    </p>
                  </div>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                      pool.status === "ready_for_bulk_buyers"
                        ? "bg-emerald-100 text-emerald-800"
                        : "bg-amber-100 text-amber-800"
                    }`}
                  >
                    {pool.status.replace(/_/g, " ")}
                  </span>
                </div>

                <div className="mt-4">
                  <div className="flex justify-between text-xs font-medium text-slate-700">
                    <span>
                      Pooled: {pool.current_quantity_quintals} / {pool.target_quantity_quintals} quintals
                    </span>
                    <span>Asking: ₹{pool.asking_price_per_quintal}/qtl</span>
                  </div>
                  <div className="mt-1.5 h-2.5 w-full overflow-hidden rounded-full bg-slate-100">
                    <div className="h-full bg-agri-600" style={{ width: `${pct}%` }} />
                  </div>
                </div>

                {user?.role === "farmer" && pool.status !== "closed" && (
                  <div className="mt-4 flex gap-2">
                    <input
                      type="number"
                      min="1"
                      placeholder="Qty (qtl)"
                      value={joinQty[pool.id] || ""}
                      onChange={(e) => setJoinQty({ ...joinQty, [pool.id]: e.target.value })}
                      className="w-32 rounded-xl border border-slate-200 px-3 py-1.5 text-sm"
                    />
                    <button
                      type="button"
                      onClick={() => handleJoinPool(pool.id)}
                      className="rounded-xl bg-agri-600 px-4 py-1.5 text-xs font-semibold text-white hover:bg-agri-700"
                    >
                      Contribute Produce
                    </button>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
